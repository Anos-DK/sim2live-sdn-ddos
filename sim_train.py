"""Train all learners in the calibrated simulator, then evaluate them (and static baselines) in the simulator.
  ./venv/bin/python sim_train.py --steps 60000 --seeds 0 1 2 3 4
Outputs (folder sim_results/): train_<algo>_s<seed>.csv, model_<algo>_s<seed>.zip, sim_eval.csv
Simulation results are SIMULATION results: label them as such in the paper."""
import argparse
import csv
import json
import os
import time

import numpy as np

import sim_env  # must be imported first: puts sdn_env on virtual time
from sim_env import DEFAULT, SimEnv
from run_all import ALGOS, CFG, EVAL_CONDS, STATIC, make_model
from sdn_env import static_act

HEADER = ["algo", "seed", "scenario", "n_hosts", "ep", "mitigation", "ben_loss", "false_throttle", "util", "reward"]


class MaskedSim(SimEnv):
    """Telemetry ablation: zero the listed observation features (2=packet size, 3=pps -> rate-only view)."""
    mask_idx = []

    def _obs(self, h):
        o = super()._obs(h)
        if self.mask_idx:
            o[self.mask_idx] = 0.0
        return o


def load_params():
    P = dict(DEFAULT)
    if os.path.exists("sim_params.json"):
        P.update(json.load(open("sim_params.json")))
    return P


def append_row(path, row):
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(HEADER)
        w.writerow(row)


def evaluate(name, seed, predict, binary, P, eps, out_csv):
    for scen, n in EVAL_CONDS:
        env = MaskedSim(algo=name, scenario=scen, n_hosts=n, sweeps=10, binary=binary, lam_mode="fixed", params=P)
        for ep in range(eps):
            obs, _ = env.reset(seed=seed * 1000 + 17 if ep == 0 else None)
            done = False
            while not done:
                obs, _, _, done, _ = env.step(predict(obs))
            m = env.last_metrics
            append_row(out_csv, [name, seed, scen, n, ep, m["mitigation"], m["ben_loss"], m["false_throttle"],
                                 m["util"], m["reward"]])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--steps", type=int, default=60000)
    p.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4])
    p.add_argument("--eval-eps", type=int, default=10)
    p.add_argument("--cost-limit", type=float, default=0.25)
    p.add_argument("--algos", nargs="+", default=ALGOS)
    p.add_argument("--out", default="sim_results")
    p.add_argument("--mask", choices=["none", "pkt"], default="none")
    a = p.parse_args()
    MaskedSim.mask_idx = [2, 3] if a.mask == "pkt" else []
    os.makedirs(a.out, exist_ok=True)
    P = load_params()
    out_csv = os.path.join(a.out, "sim_eval.csv")
    for s in a.seeds:
        for name, thr in STATIC.items():
            mk = os.path.join(a.out, f"done_{name}_s{s}")
            if not os.path.exists(mk):
                evaluate(name, s, lambda o, t=thr: static_act(o, t), False, P, a.eval_eps, out_csv)
                open(mk, "w").close()
        for algo in a.algos:
            mk = os.path.join(a.out, f"done_{algo}_s{s}")
            if os.path.exists(mk):
                continue
            t0 = time.time()
            env = MaskedSim(algo=algo, scenario="mixed", n_hosts=5, sweeps=8, params=P, cost_limit=a.cost_limit,
                         log_csv=os.path.join(a.out, f"train_{algo}_s{s}.csv"), **CFG[algo])
            env.reset(seed=s)
            model = make_model(algo, env, s)
            model.learn(total_timesteps=a.steps)
            model.save(os.path.join(a.out, f"model_{algo}_s{s}"))
            evaluate(algo, s, lambda o, m=model: int(m.predict(o, deterministic=True)[0]), CFG[algo]["binary"],
                     P, a.eval_eps, out_csv)
            open(mk, "w").close()
            print(f"{time.strftime('%H:%M:%S')} done {algo} seed={s} in {time.time() - t0:.0f}s", flush=True)
    print("ALL DONE ->", out_csv)


if __name__ == "__main__":
    main()
