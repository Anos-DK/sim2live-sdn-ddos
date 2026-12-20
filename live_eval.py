"""Evaluate SIM-TRAINED models on the LIVE testbed (needs controller.py running; run with sudo).
  sudo nice -n 10 ./venv/bin/python live_eval.py --src sim_results --out live_simtrained --seeds 0 1 2
  add  --mask pkt  for models trained with sim_train.py --mask pkt (rate-only telemetry)
Rows are labelled sim_<algo> so they can never be confused with the live-trained learners."""
import argparse
import os
import time
import traceback

from stable_baselines3 import DQN, PPO

import run_all
from run_all import CFG, EVAL_CONDS, eval_policy, log
from sdn_env import SDNEnv


class MaskedLive(SDNEnv):
    mask_idx = []

    def _obs(self, h):
        o = super()._obs(h)
        if self.mask_idx:
            o[self.mask_idx] = 0.0
        return o


def main(argv=None, env_cls=None):
    p = argparse.ArgumentParser()
    p.add_argument("--src", default="sim_results")
    p.add_argument("--out", default="live_simtrained")
    p.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    p.add_argument("--algos", nargs="+", default=list(CFG))
    p.add_argument("--mask", choices=["none", "pkt"], default="none")
    p.add_argument("--eval-eps", type=int, default=2)
    p.add_argument("--cooldown", type=int, default=30)
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    MaskedLive.mask_idx = [2, 3] if a.mask == "pkt" else []
    run_all.ENV_CLS = env_cls or MaskedLive
    os.system("mn -c > /dev/null 2>&1")
    t0 = time.time()
    for s in a.seeds:
        for algo in a.algos:
            if os.path.exists("STOP"):
                log("STOP file found, exiting gracefully.")
                return
            mk = os.path.join(a.out, f"done_{algo}_s{s}")
            path = os.path.join(a.src, f"model_{algo}_s{s}")
            if os.path.exists(mk):
                continue
            if not os.path.exists(path + ".zip"):
                log(f"missing {path}.zip, skipping")
                continue
            log(f"LIVE EVAL of sim-trained {algo} seed={s} mask={a.mask}")
            model = (DQN if algo == "dqn" else PPO).load(path, device="cpu")
            try:
                eval_policy(f"sim_{algo}", s, lambda o, m=model: int(m.predict(o, deterministic=True)[0]),
                            CFG[algo]["binary"], EVAL_CONDS, a.eval_eps, 10, os.path.join(a.out, "eval_all.csv"))
                open(mk, "w").close()
            except Exception:  # noqa: BLE001
                log("FAILED\n" + traceback.format_exc())
                os.system("mn -c > /dev/null 2>&1")
            log(f"elapsed {(time.time() - t0) / 3600:.2f} h; cooling down {a.cooldown}s")
            time.sleep(a.cooldown)
    log("DONE (re-run the same command to retry anything that failed)")


if __name__ == "__main__":
    main()
