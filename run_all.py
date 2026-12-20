"""Resumable, sequential train+eval harness (gentle on CPU/RAM).

  sudo nice -n 10 ./venv/bin/python run_all.py            # full overnight run
  sudo ./venv/bin/python run_all.py --smoke               # ~6 min pipeline check
  touch STOP                                              # graceful stop after current run
"""
import argparse
import csv
import os
import sys
import time
import traceback

import numpy as np
import torch
from stable_baselines3 import DQN, PPO

from sdn_env import GAMMA, SDNEnv, static_act

torch.set_num_threads(1)
ENV_CLS = SDNEnv  # patched in offline tests

ALGOS = ["dqn", "ppo_binary", "ppo_grad", "cppo"]
CFG = {
    "dqn": dict(binary=False, lam_mode="fixed"),
    "ppo_binary": dict(binary=True, lam_mode="fixed"),
    "ppo_grad": dict(binary=False, lam_mode="fixed"),
    "cppo": dict(binary=False, lam_mode="adaptive"),
}
STATIC = {"static_lo": 2.5, "static_hi": 5.0}
EVAL_CONDS = [("volumetric", 5), ("pulsing", 5), ("flash_crowd", 5), ("flash_attack", 5), ("flash_attack", 9)]
HEADER = ["algo", "seed", "scenario", "n_hosts", "ep", "mitigation", "ben_loss", "false_throttle",
          "rtt_ms", "ping_loss", "util", "infer_ms", "reward"]


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def make_model(algo, env, seed):
    if algo == "dqn":
        return DQN("MlpPolicy", env, learning_rate=1e-3, buffer_size=5000, learning_starts=100,
                   batch_size=32, gamma=GAMMA, train_freq=4, target_update_interval=100,
                   exploration_fraction=0.5, exploration_final_eps=0.05, seed=seed, device="cpu", verbose=0)
    return PPO("MlpPolicy", env, n_steps=64, batch_size=32, n_epochs=10, learning_rate=5e-4,
               gamma=GAMMA, gae_lambda=0.9, ent_coef=0.01, seed=seed, device="cpu", verbose=0)


def append_row(path, row):
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(HEADER)
        w.writerow(row)


def eval_policy(name, seed, predict_fn, binary, conds, eps, sweeps, out_csv):
    for scen, n in conds:
        env = ENV_CLS(algo=name, scenario=scen, n_hosts=n, sweeps=sweeps, binary=binary, lam_mode="fixed")
        try:
            for ep in range(eps):
                obs, _ = env.reset(seed=seed * 1000 + 17 if ep == 0 else None)
                done, times = False, []
                while not done:
                    t0 = time.perf_counter()
                    act = predict_fn(obs)
                    times.append((time.perf_counter() - t0) * 1000.0)
                    obs, _, _, done, _ = env.step(act)
                m = env.last_metrics
                append_row(out_csv, [name, seed, scen, n, ep, m["mitigation"], m["ben_loss"], m["false_throttle"],
                                     m["rtt_ms"], m["ping_loss"], m["util"], float(np.mean(times)), m["reward"]])
                log(f"  eval {name} s{seed} {scen}/{n}h ep{ep}: mit={m['mitigation']:.2f} "
                    f"loss={m['ben_loss']:.2f} rtt={m['rtt_ms']:.0f}ms")
        finally:
            env.close()
        time.sleep(2)


def run_static(name, thr, seed, args, outdir):
    marker = os.path.join(outdir, f"done_{name}_s{seed}")
    if os.path.exists(marker):
        return
    log(f"STATIC {name} (threshold {thr} Mbps) seed={seed}")
    eval_policy(name, seed, lambda o, t=thr: static_act(o, t), False, args.conds, args.eval_eps, args.eval_sweeps,
                os.path.join(outdir, "eval_all.csv"))
    open(marker, "w").close()


def run_learner(algo, seed, args, outdir):
    marker = os.path.join(outdir, f"done_{algo}_s{seed}")
    if os.path.exists(marker):
        return
    log(f"TRAIN {algo} seed={seed} steps={args.steps}")
    env = ENV_CLS(algo=algo, scenario="mixed", n_hosts=5, sweeps=args.train_sweeps,
                  log_csv=os.path.join(outdir, f"train_{algo}_s{seed}.csv"), cost_limit=args.cost_limit, **CFG[algo])
    try:
        env.reset(seed=seed)
        model = make_model(algo, env, seed)
        model.learn(total_timesteps=args.steps)
        model.save(os.path.join(outdir, f"model_{algo}_s{seed}"))
    finally:
        env.close()
    time.sleep(3)
    log(f"EVAL  {algo} seed={seed}")

    def predict(obs):
        a, _ = model.predict(obs, deterministic=True)
        return int(a)

    eval_policy(algo, seed, predict, CFG[algo]["binary"], args.conds, args.eval_eps, args.eval_sweeps,
                os.path.join(outdir, "eval_all.csv"))
    open(marker, "w").close()


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--smoke", action="store_true")
    p.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    p.add_argument("--steps", type=int, default=1500)
    p.add_argument("--train-sweeps", type=int, default=8)
    p.add_argument("--eval-sweeps", type=int, default=10)
    p.add_argument("--eval-eps", type=int, default=2)
    p.add_argument("--cooldown", type=int, default=30)
    p.add_argument("--cost-limit", type=float, default=0.20)
    p.add_argument("--out", default="results")
    args = p.parse_args(argv)
    args.conds = EVAL_CONDS
    algos, statics = ALGOS, STATIC
    if args.smoke:
        args.seeds, args.steps, args.train_sweeps = [0], 64, 4
        args.eval_sweeps, args.eval_eps, args.cooldown = 3, 1, 5
        args.out = "results_smoke" if args.out == "results" else args.out
        args.conds = [("volumetric", 5), ("flash_attack", 5)]
        algos, statics = ["cppo", "ppo_binary"], {"static_lo": 2.5}
    os.makedirs(args.out, exist_ok=True)
    os.system("mn -c > /dev/null 2>&1")
    failed = []
    t_start = time.time()
    jobs = []
    for s in args.seeds:
        jobs += [("static", n, (t, s)) for n, t in statics.items()]
        jobs += [("learner", a, s) for a in algos]
    for kind, a, b in jobs:
        if os.path.exists("STOP"):
            log("STOP file found, exiting gracefully.")
            break
        try:
            if kind == "static":
                run_static(a, b[0], b[1], args, args.out)
            else:
                run_learner(a, b, args, args.out)
        except Exception:  # noqa: BLE001
            log(f"FAILED {kind} {a} {b}\n{traceback.format_exc()}")
            failed.append((kind, a, b))
            os.system("mn -c > /dev/null 2>&1")
        log(f"elapsed {(time.time() - t_start) / 3600:.2f} h; cooling down {args.cooldown}s")
        time.sleep(args.cooldown)
    log(f"DONE. failed jobs: {failed if failed else 'none'} (re-run the same command to retry them)")


if __name__ == "__main__":
    main(sys.argv[1:])
