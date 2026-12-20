"""Scripted-policy sanity check on the REAL testbed (no learning). ~10 min.
Shows what benign loss / mitigation are ACHIEVABLE, so the constraint limit can be set sensibly."""
import csv
import time

from sdn_env import SDNEnv

POL = {
    "allow_all": lambda e, h: 0,
    "oracle_quarantine": lambda e, h: 3 if h in e.attackers else 0,
    "oracle_cap1Mbps": lambda e, h: 2 if h in e.attackers else 0,
}
RUNS = [(s, p) for s in ["volumetric", "pulsing", "flash_crowd", "flash_attack"]
        for p in ["allow_all", "oracle_quarantine"]] + [("flash_attack", "oracle_cap1Mbps")]


def run(scen, pol, seed=5, sweeps=10):
    env = SDNEnv(scenario=scen, n_hosts=5, sweeps=sweeps)
    try:
        env.reset(seed=seed)
        done = False
        while not done:
            h = env.order[env.k]
            _, _, _, done, _ = env.step(POL[pol](env, h))
        return env.last_metrics
    finally:
        env.close()


if __name__ == "__main__":
    rows = []
    print(f"{'scenario':13s} {'policy':18s} {'mitig':>6s} {'ben_loss':>8s} {'rtt_ms':>7s} {'ping_loss':>9s} {'util':>5s} {'sec':>5s}", flush=True)
    for scen, pol in RUNS:
        t0 = time.time()
        m = run(scen, pol)
        print(f"{scen:13s} {pol:18s} {m['mitigation']:6.2f} {m['ben_loss']:8.2f} {m['rtt_ms']:7.1f} "
              f"{m['ping_loss']:9.1f} {m['util']:5.2f} {time.time() - t0:5.0f}", flush=True)
        rows.append([scen, pol, m["mitigation"], m["ben_loss"], m["rtt_ms"], m["ping_loss"], m["util"]])
        time.sleep(2)
    with open("sanity.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "policy", "mitigation", "ben_loss", "rtt_ms", "ping_loss", "util"])
        w.writerows(rows)
