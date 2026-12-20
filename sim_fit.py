"""Fit/validate the simulator against LIVE results. Usage:
   python sim_fit.py            -> evaluate current parameters, print sim-vs-live table
   python sim_fit.py --fit N    -> random-search N parameter sets first, then print the table
"""
import json
import sys
import time as _time

import numpy as np

import sim_env
from sim_env import DEFAULT, SimEnv
from sdn_env import static_act

CONDS = [("volumetric", 5), ("pulsing", 5), ("flash_crowd", 5), ("flash_attack", 5), ("flash_attack", 9)]
# LIVE static-baseline results (mean over seeds 0,1,2; 2 episodes each): (mitigation, benign_loss)
LIVE_STATIC = {
    "static_lo": [(0.956, 0.735), (0.463, 0.591), (None, 0.977), (0.956, 0.964), (0.973, 0.860)],
    "static_hi": [(0.186, 0.233), (0.082, 0.129), (None, 0.193), (0.194, 0.468), (0.785, 0.458)],
}
THR = {"static_lo": 2.5, "static_hi": 5.0}
# LIVE sanity runs (seed 5, 1 episode, n=5): (policy, scenario) -> (mitigation, benign_loss)
LIVE_SANITY = {
    ("allow_all", "volumetric"): (0.00, 1.00), ("oracle_quarantine", "volumetric"): (1.00, 0.19),
    ("allow_all", "pulsing"): (0.09, 0.35), ("oracle_quarantine", "pulsing"): (1.00, 0.12),
    ("allow_all", "flash_crowd"): (None, 0.18), ("oracle_quarantine", "flash_crowd"): (None, 0.20),
    ("allow_all", "flash_attack"): (0.00, 1.00), ("oracle_quarantine", "flash_attack"): (1.00, 0.17),
    ("oracle_cap1Mbps", "flash_attack"): (0.88, 0.26),
}
POL = {"allow_all": lambda e, h: 0, "oracle_quarantine": lambda e, h: 3 if h in e.attackers else 0,
       "oracle_cap1Mbps": lambda e, h: 2 if h in e.attackers else 0}


def run_static(name, params, seeds=(0, 1, 2), eps=2, sweeps=10):
    out = [[] for _ in CONDS]
    for seed in seeds:
        for ci, (scen, n) in enumerate(CONDS):
            env = SimEnv(scenario=scen, n_hosts=n, sweeps=sweeps, params=params)
            for ep in range(eps):
                obs, _ = env.reset(seed=seed * 1000 + 17 if ep == 0 else None)
                done = False
                while not done:
                    obs, _, _, done, _ = env.step(static_act(obs, THR[name]))
                out[ci].append((env.last_metrics["mitigation"], env.last_metrics["ben_loss"]))
    return [(float(np.nanmean([x[0] for x in o])) if not np.all(np.isnan([x[0] for x in o])) else None,
             float(np.mean([x[1] for x in o]))) for o in out]


def run_sanity(params):
    res = {}
    for (pol, scen) in LIVE_SANITY:
        env = SimEnv(scenario=scen, n_hosts=5, sweeps=10, params=params)
        env.reset(seed=5)
        done = False
        while not done:
            h = env.order[env.k]
            _, _, _, done, _ = env.step(POL[pol](env, h))
        m = env.last_metrics
        res[(pol, scen)] = (None if np.isnan(m["mitigation"]) else m["mitigation"], m["ben_loss"])
    return res


def loss_fn(params):
    err = 0.0
    for name in LIVE_STATIC:
        sim = run_static(name, params)
        for (sm, sl), (lm, ll) in zip(sim, LIVE_STATIC[name]):
            err += (sl - ll) ** 2 + (0.6 * (sm - lm) ** 2 if (lm is not None and sm is not None) else 0.0)
    san = run_sanity(params)
    for k, (lm, ll) in LIVE_SANITY.items():
        sm, sl = san[k]
        err += (sl - ll) ** 2 + (0.6 * (sm - lm) ** 2 if (lm is not None and sm is not None) else 0.0)
    return err


BOUNDS = dict(tau_up=(0.2, 8.0), tau_dn=(0.1, 3.0), eta=(0.85, 1.0), rto_c=(0.0, 4.0),
              tcp_ovh=(1.04, 1.12), sigma_t=(0.0, 0.9), sigma_u=(0.0, 0.3), noise_tau=(0.3, 3.0),
              rto_max=(4.0, 30.0))


def fit(n, seed=0):
    rng = np.random.default_rng(seed)
    best, best_e = dict(DEFAULT), loss_fn(DEFAULT)
    print(f"start loss {best_e:.3f}", flush=True)
    for it in range(n):
        if it < n // 2:
            cand = {k: float(rng.uniform(*b)) for k, b in BOUNDS.items()}
        else:
            cand = {k: float(np.clip(best[k] + rng.normal(0, 0.12 * (b[1] - b[0])), *b)) for k, b in BOUNDS.items()}
        e = loss_fn({**DEFAULT, **cand})
        if e < best_e:
            best, best_e = {**DEFAULT, **cand}, e
            print(f"  it {it}: loss {e:.3f} {json.dumps({k: round(best[k], 3) for k in BOUNDS})}", flush=True)
    return best


def report(params):
    names = ["Volumetric", "Pulsing", "Flash crowd", "Flash+attack", "Flash+attack 9h"]
    print("\nSTATIC baselines: sim vs LIVE   (mitigation | benign loss)")
    for name in LIVE_STATIC:
        sim = run_static(name, params)
        for nm, (sm, sl), (lm, ll) in zip(names, sim, LIVE_STATIC[name]):
            f = lambda v: "  n/a" if v is None else f"{v:5.2f}"
            print(f"  {name:10s} {nm:16s} sim {f(sm)} | {sl:5.2f}    live {f(lm)} | {ll:5.2f}")
    san = run_sanity(params)
    print("\nSCRIPTED policies (seed 5): sim vs LIVE")
    for k, (lm, ll) in LIVE_SANITY.items():
        sm, sl = san[k]
        f = lambda v: "  n/a" if v is None else f"{v:5.2f}"
        print(f"  {k[0]:18s} {k[1]:13s} sim {f(sm)} | {sl:5.2f}    live {f(lm)} | {ll:5.2f}")


if __name__ == "__main__":
    params = dict(DEFAULT)
    if "--fit" in sys.argv:
        n = int(sys.argv[sys.argv.index("--fit") + 1])
        t0 = _time.time()
        params = fit(n)
        json.dump({k: params[k] for k in BOUNDS}, open("sim_params.json", "w"))
        print(f"fit done in {_time.time() - t0:.0f}s -> sim_params.json")
    else:
        try:
            params.update(json.load(open("sim_params.json")))
        except FileNotFoundError:
            pass
    report(params)
