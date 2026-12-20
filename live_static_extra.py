"""Extra LIVE runs of the two static baselines on additional seeds (so they pair with the sim-trained learners).
  sudo nice -n 10 ./venv/bin/python live_static_extra.py --seeds 3 4
Appends to results/eval_all.csv (same file/format as the overnight run); resumable via done_ markers."""
import argparse
import os
import time

import run_all
from run_all import EVAL_CONDS, STATIC, log, run_static


class Args:
    conds = EVAL_CONDS
    eval_eps = 2
    eval_sweeps = 10


def main(argv=None, env_cls=None, outdir="results"):
    p = argparse.ArgumentParser()
    p.add_argument("--seeds", type=int, nargs="+", default=[3, 4])
    p.add_argument("--cooldown", type=int, default=30)
    a = p.parse_args(argv)
    if env_cls is not None:
        run_all.ENV_CLS = env_cls
    os.makedirs(outdir, exist_ok=True)
    os.system("mn -c > /dev/null 2>&1")
    for s in a.seeds:
        for name, thr in STATIC.items():
            if os.path.exists("STOP"):
                log("STOP file found, exiting gracefully.")
                return
            run_static(name, thr, s, Args, outdir)
            time.sleep(a.cooldown)
    log("DONE static extra seeds")


if __name__ == "__main__":
    main()
