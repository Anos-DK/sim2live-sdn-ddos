"""FINAL LIVE RUN (needs controller.py running; run with sudo).  Fresh seeds, stronger baselines, rate-matched
1,464 B stress test, receiver-side goodput, per-step traces.  Resumable; `touch STOP` stops after the current cell.
  sudo nice -n 10 ./venv/bin/python final_run.py smoke          # ~5 min pipeline check
  sudo nice -n 10 ./venv/bin/python final_run.py run            # the long run (passes A then B, seed-major)
Never import sim_env here (it would put sdn_env on a virtual clock)."""
import argparse
import csv
import json
import os
import random
import re
import time
import traceback

import numpy as np

from sdn_env import SERVER_PORT0, SDNEnv, static_act

OUT = "final_run"
ALGOS = ["dqn", "ppo_binary", "ppo_grad", "cppo"]
DIRS = {"ot": "sim_results", "mt": "sim_results_mixed", "ro": "sim_results_rateonly"}
SETTINGS = ["orig", "rm1464"]   # orig = original traffic | rm1464 = 1,464 B attack payloads at the SAME offered rate
HEAD = ["method", "setting", "seed", "model_seed", "ep", "mitigation", "ben_loss", "ben_loss_rx", "rx_goodput",
        "demand", "false_throttle", "rtt_ms", "ping_loss", "util", "atk_size", "atk_int", "atk_rate_nominal",
        "n_atk", "wall_s"]
TRH = ["method", "setting", "seed", "ep", "sweep", "host", "is_atk", "act", "off", "pas", "pkt", "t"]
A_METHODS = ["thr5", "thrL", "thrM", "rule_fs", "clf"] + [f"ot_{a}" for a in ALGOS]
JOBS_A = [(m, s) for m in A_METHODS for s in SETTINGS]
JOBS_B = [(f"mt_{a}", "rm1464") for a in ALGOS] + [(f"ro_{a}", s) for a in ("dqn", "ppo_grad") for s in SETTINGS]
RX = re.compile(r"\]\s+([\d.]+)-\s*([\d.]+)\s+sec\s+[\d.]+\s+\S+\s+([\d.]+)\s+([KMG]?)bits/sec")
UNIT = {"": 1e-6, "K": 1e-3, "M": 1.0, "G": 1e3}


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def append(path, head, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=head)
        if new:
            w.writeheader()
        w.writerows(rows)


def make_env(base):
    class FinalEnv(base):
        mode = "orig"
        t_ben0 = 0.0
        nominal = 0.0

        def _setup_roles(self, scen):
            super()._setup_roles(scen)   # original draws; consumes the same random numbers in both settings
            if self.mode == "rm1464" and self.attackers:   # 1,464 B payload, interval rescaled: offered rate unchanged
                self.atk_int = max(1, int(round(self.atk_int * 1506.0 / (self.atk_size + 42.0))))
                self.atk_size = 1464
            self.nominal = (min(10.0, 0.95e6 / self.atk_int * (self.atk_size + 42) * 8 / 1e6)
                            if self.attackers else 0.0)

        def _start_traffic(self, scen, part="all"):
            if part in ("all", "benign"):
                self.t_ben0 = time.time()
            super()._start_traffic(scen, part)

        def _restart_servers(self):
            if not hasattr(self.net, "get"):   # offline test harness
                return super()._restart_servers()
            os.system("pkill -f 'iperf3 -s' >/dev/null 2>&1; rm -f /tmp/fr_srv_*.log")
            time.sleep(0.3)
            h1 = self.net.get("h1")
            for h in self.order:
                h1.cmd(f"iperf3 -s -p {SERVER_PORT0 + h} -D -i 1 --logfile /tmp/fr_srv_{h}.log --forceflush")
            time.sleep(0.4)
    return FinalEnv


FinalEnv = make_env(SDNEnv)


def rx_goodput(env, lo, hi):
    """Receiver-side goodput (Mbps) per benign host from the iperf3 server logs, intervals fully inside [lo, hi]."""
    out = {}
    for h in env.benign:
        try:
            txt = open(f"/tmp/fr_srv_{h}.log").read()
        except OSError:
            out[h] = float("nan")
            continue
        v = [float(m.group(3)) * UNIT[m.group(4)] for m in RX.finditer(txt)
             if 0.9 <= float(m.group(2)) - float(m.group(1)) <= 1.1 and float(m.group(1)) >= lo and float(m.group(2)) <= hi]
        out[h] = float(np.mean(v)) if v else float("nan")
    return out


def run_episode(env, predict, reset_seed):
    t_all = time.time()
    obs, _ = env.reset(seed=reset_seed)
    t0 = time.time()
    done, trace, i = False, [], 0
    while not done:
        h = env.order[env.k]
        obs, _, _, done, _ = env.step(predict(obs))
        m = env.m[h]
        trace.append(dict(sweep=i // len(env.order), host=h, is_atk=int(h in env.attackers), act=env.cur[h],
                          off=round(m["off"], 3), pas=round(m["pas"], 3), pkt=round(m["pkt"], 1),
                          t=round(time.time() - t0, 2)))
        i += 1
    t1 = time.time()
    rx = rx_goodput(env, t0 - env.t_ben0, t1 - env.t_ben0)
    dem = sum(env.demand[h] for h in env.benign)
    got = sum(min(rx[h], env.demand[h]) for h in env.benign)
    mm = env.last_metrics
    row = dict(mitigation=mm["mitigation"], ben_loss=mm["ben_loss"],
               ben_loss_rx=(1.0 - got / dem) if np.isfinite(got) else float("nan"),
               rx_goodput=sum(rx.values()), demand=dem, false_throttle=mm["false_throttle"], rtt_ms=mm["rtt_ms"],
               ping_loss=mm["ping_loss"], util=mm["util"], atk_size=env.atk_size, atk_int=env.atk_int,
               atk_rate_nominal=env.nominal, n_atk=len(env.attackers), wall_s=round(time.time() - t_all, 1))
    return row, trace


def make_predict(name, m, cfg, clf):
    if name == "thr5":
        return (lambda o: static_act(o, 5.0)), False
    if name == "thrL":
        return (lambda o, t=cfg["t_loss"]: static_act(o, t)), False
    if name == "thrM":
        return (lambda o, t=cfg["t_mit"]: static_act(o, t)), False
    if name == "rule_fs":
        return (lambda o: 3 if (o[0] * 10.0 > 1.0 and o[2] < 0.98) else 0), False
    if name == "clf":
        def f(o):
            z = (o[clf["idx"]].astype(np.float64) - clf["mu"]) / clf["sd"]
            return 3 if 1 / (1 + np.exp(-(z @ clf["w"] + float(clf["b"])))) > 0.5 else 0
        return f, False
    from stable_baselines3 import DQN, PPO
    pre, algo = name.split("_", 1)
    model = (DQN if algo == "dqn" else PPO).load(f"{DIRS[pre]}/model_{algo}_s{m}", device="cpu")
    mask = pre == "ro"

    def g(o, model=model, mask=mask):
        if mask:
            o = o.copy()
            o[[2, 3]] = 0.0
        return int(model.predict(o, deterministic=True)[0])
    return g, algo == "ppo_binary"


def run_cell(seed, setting, method, cfg, clf, out, eps, sweeps):
    m = seed % 5   # frozen model seed (trained on seeds 0-4, never on the evaluation seeds)
    predict, binary = make_predict(method, m, cfg, clf)
    env = FinalEnv(algo=method, scenario="flash_attack", n_hosts=5, sweeps=sweeps, binary=binary, lam_mode="fixed")
    env.mode = setting
    recs = []
    try:
        for ep in range(eps):
            row, trace = run_episode(env, predict, seed * 1000 + 17 if ep == 0 else None)
            row.update(method=method, setting=setting, seed=seed, model_seed=m, ep=ep)
            for t in trace:
                t.update(method=method, setting=setting, seed=seed, ep=ep)
            append(f"{out}/episodes.csv", HEAD, [row])
            append(f"{out}/trace.csv", TRH, trace)
            recs.append(row)
            log(f"  {method:13s} {setting:6s} s{seed} ep{ep}: mit={row['mitigation']:.2f} loss={row['ben_loss']:.2f} "
                f"lossRX={row['ben_loss_rx']:.2f} rate={row['atk_rate_nominal']:.2f}Mbps size={row['atk_size']}")
    finally:
        env.close()
        time.sleep(2)
    return recs


def run_all_cells(order, cfg, clf, out, eps, sweeps, cooldown):
    os.makedirs(f"{out}/done", exist_ok=True)
    os.system("mn -c > /dev/null 2>&1")
    t_start, recs = time.time(), []
    for i, (seed, setting, method) in enumerate(order):
        if os.path.exists("STOP"):
            log("STOP file found, exiting gracefully.")
            break
        mk = f"{out}/done/{seed}_{setting}_{method}"
        if os.path.exists(mk):
            continue
        log(f"CELL {i + 1}/{len(order)}: {method} {setting} seed={seed}")
        try:
            recs += run_cell(seed, setting, method, cfg, clf, out, eps, sweeps)
            open(mk, "w").close()
        except Exception:  # noqa: BLE001
            log("FAILED\n" + traceback.format_exc())
            os.system("mn -c > /dev/null 2>&1")
        log(f"elapsed {(time.time() - t_start) / 3600:.2f} h")
        time.sleep(cooldown)
    return recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["smoke", "run"])
    ap.add_argument("--seeds", type=int, nargs="+", default=list(range(100, 110)))
    ap.add_argument("--passes", default="AB")
    ap.add_argument("--cooldown", type=int, default=10)
    a = ap.parse_args()
    assert os.environ.get("ATK_SIZE_MODE", "") == "", "unset ATK_SIZE_MODE: this script controls the attack size itself"
    cfg = json.load(open("final_cfg.json"))
    z = np.load("clf.npz")
    clf = {k: z[k] for k in z.files}
    need = ([f"ot_{x}" for x in ALGOS] + [f"mt_{x}" for x in ALGOS] + ["ro_dqn", "ro_ppo_grad"])
    miss = [f"{DIRS[n[:2]]}/model_{n[3:]}_s{s}.zip" for n in need for s in range(5)
            if not os.path.exists(f"{DIRS[n[:2]]}/model_{n[3:]}_s{s}.zip")]
    if miss:
        raise SystemExit("missing model files:\n  " + "\n  ".join(miss))
    if a.mode == "smoke":
        out, seeds, eps, sweeps = OUT + "_smoke", [999], 1, 3
        cells = [("thr5", "orig"), ("thr5", "rm1464"), ("clf", "orig"), ("clf", "rm1464"), ("rule_fs", "rm1464"),
                 ("ot_cppo", "orig"), ("mt_ppo_grad", "rm1464"), ("ro_dqn", "rm1464")]
        order = [(999, s, m) for m, s in cells]
    else:
        out, seeds, eps, sweeps = OUT, a.seeds, 2, 10
        order = []
        for p in a.passes:
            jobs = JOBS_A if p == "A" else JOBS_B
            for sd in seeds:
                js = list(jobs)
                random.Random(sd).shuffle(js)
                order += [(sd, s, m) for m, s in js]
        log(f"{len(order)} cells, {len(order) * eps} episodes, about {(len(order) * (eps * 45 + a.cooldown + 5)) / 3600:.1f} h "
            f"(45 s/episode assumed; measure it in the smoke test)")
    recs = run_all_cells(order, cfg, clf, out, eps, sweeps, a.cooldown)
    if a.mode == "smoke" and recs:
        bad = [r for r in recs if not np.isfinite(r["ben_loss_rx"])]
        print("\nSMOKE CHECK")
        print("  receiver-side goodput parsed:", "OK" if not bad else f"FAILED for {len(bad)} episode(s): check iperf3 --logfile support")
        d = {(r["method"], r["setting"]): r for r in recs}
        for m in ("thr5", "clf"):
            if (m, "orig") in d and (m, "rm1464") in d:
                x, y = d[(m, "orig")], d[(m, "rm1464")]
                ok = abs(x["atk_rate_nominal"] - y["atk_rate_nominal"]) <= 0.01 * max(x["atk_rate_nominal"], 1e-9)
                print(f"  rate matched ({m}): orig {x['atk_rate_nominal']:.2f} Mbps vs rm1464 {y['atk_rate_nominal']:.2f} Mbps "
                      f"-> {'OK' if ok else 'MISMATCH'}; sizes {x['atk_size']} vs {y['atk_size']}")
        print("  seconds per episode:", round(float(np.mean([r['wall_s'] for r in recs])), 1), "(smoke uses 3 sweeps; the real run uses 10, add ~28 s)")


if __name__ == "__main__":
    main()
