"""Simulator-only preparation for the final live run. No sudo, no controller, no Mininet. ~1-5 min.
Writes  final_cfg.json  (two fixed thresholds chosen in simulation)  and  clf.npz  (supervised role detector).
NEVER import this module from the live process: sim_env puts sdn_env on a virtual clock."""
import json

import numpy as np

import sim_env  # noqa: F401  (must be imported before SimEnv is used)
from sdn_env import static_act
from sim_env import DEFAULT, SimEnv

P = dict(DEFAULT)
P.update(json.load(open("sim_params.json")))
GRID = [2.5, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]
CAND = [3.0, 4.0, 6.0, 7.0, 8.0]      # the two extra live thresholds are chosen here (5 Mbps is already a baseline)
SEL_SEEDS = list(range(300, 310))     # disjoint from the live evaluation seeds 100-109
IDX = [0, 2, 3, 6, 7]                 # action-independent telemetry: offered, frame size, pps, share, previous offered


def rule_fs(o):
    """Shortcut rule: quarantine high-rate hosts whose mean frame is smaller than a full-size TCP frame."""
    return 3 if (o[0] * 10.0 > 1.0 and o[2] < 0.98) else 0


def evaluate(policy):
    env = SimEnv(algo="x", scenario="flash_attack", n_hosts=5, sweeps=10, params=P)
    mit, bl = [], []
    for s in SEL_SEEDS:
        for ep in range(2):
            obs, _ = env.reset(seed=s * 1000 + 17 if ep == 0 else None)
            done = False
            while not done:
                obs, _, _, done, _ = env.step(policy(obs))
            mit.append(env.last_metrics["mitigation"])
            bl.append(env.last_metrics["ben_loss"])
    return float(np.mean(mit)), float(np.mean(bl))


def collect(n_ep, seed0):
    env = SimEnv(algo="x", scenario="mixed", n_hosts=5, sweeps=8, params=P)
    rng = np.random.default_rng(seed0)
    X, Y = [], []
    for ep in range(n_ep):
        obs, _ = env.reset(seed=seed0 + ep)
        done = False
        while not done:
            h = env.order[env.k]
            X.append(obs[IDX])
            Y.append(1.0 if h in env.attackers else 0.0)
            obs, _, _, done, _ = env.step(int(rng.integers(4)))
    return np.array(X, dtype=np.float64), np.array(Y)


if __name__ == "__main__":
    print("== fixed thresholds in simulation (flash+attack, 5 hosts, original traffic) ==")
    res = {}
    for t in GRID:
        res[t] = evaluate(lambda o, t=t: static_act(o, t))
        print(f"  threshold {t:3.1f} Mbps: mitigation {res[t][0]:.2f}  benign loss {res[t][1]:.2f}", flush=True)
    t_loss = min(CAND, key=lambda t: res[t][1])
    feas = [t for t in CAND if res[t][0] >= 0.80]
    t_mit = min(feas, key=lambda t: res[t][1]) if feas else max(CAND, key=lambda t: res[t][0])
    print(f"-> thrL = {t_loss} Mbps (lowest benign loss), thrM = {t_mit} Mbps (lowest loss with mitigation >= 0.80)")
    m, l = evaluate(rule_fs)
    print(f"   frame-size rule in simulation: mitigation {m:.2f}  benign loss {l:.2f}")

    print("== supervised role detector (logistic regression, numpy) ==")
    X, Y = collect(300, 5000)
    Xt, Yt = collect(100, 9000)
    mu, sd = X.mean(0), X.std(0) + 1e-6
    Z = (X - mu) / sd
    w, b = np.zeros(Z.shape[1]), 0.0
    for _ in range(4000):
        p = 1 / (1 + np.exp(-(Z @ w + b)))
        w -= 0.5 * (Z.T @ (p - Y) / len(Y) + 1e-3 * w)
        b -= 0.5 * np.mean(p - Y)
    pred_t = 1 / (1 + np.exp(-(((Xt - mu) / sd) @ w + b))) > 0.5
    print(f"  train n={len(Y)}, held-out n={len(Yt)}: accuracy {np.mean(pred_t == (Yt > 0.5)):.3f}, "
          f"attacker recall {np.mean(pred_t[Yt > 0.5]):.3f}, benign false-alarm {np.mean(pred_t[Yt < 0.5]):.3f}")
    np.savez("clf.npz", mu=mu, sd=sd, w=w, b=b, idx=np.array(IDX))

    def clf(o):
        z = (o[IDX].astype(np.float64) - mu) / sd
        return 3 if 1 / (1 + np.exp(-(z @ w + b))) > 0.5 else 0
    m, l = evaluate(clf)
    print(f"   detector as a policy in simulation: mitigation {m:.2f}  benign loss {l:.2f}")
    json.dump({"t_loss": t_loss, "t_mit": t_mit, "sweep": {str(k): v for k, v in res.items()}},
              open("final_cfg.json", "w"), indent=1)
    print("wrote final_cfg.json and clf.npz")
