"""Rebuild the stress-test tables of the paper (Tables 8, 9, 10) from the raw CSV files.
  Table 8  : simulator stress test            <- stress_sim/stress_results.csv   (run stress_test.py first)
  Table 9  : live, 1,464 B attackers          <- live_atk1464/ + static_atk1464/ + live_full/ + results/
  Table 10 : live, original- vs mixed-trained <- live_mixed_1464/ + live_atk1464/ + static_atk1464/
Everything is flash plus attack with 5 hosts, mean +/- 95% t-interval over 5 seeds (t = 2.776).
Also prints the 9-host and other-condition paired differences quoted in Section 5.5.
Usage: python analyze_stress.py   -> paper_out/table8_sim_stress.csv, table9_live_atk1464.csv, table10_live_mixed.csv"""
import os
import numpy as np
import pandas as pd

T = 2.776
ci = lambda v: T * v.std(ddof=1) / np.sqrt(len(v))
fmt = lambda v: f"{v.mean():.2f} ± {ci(v):.2f}"
sgn = lambda v: f"{v.mean():+.2f} ± {ci(v):.2f}".replace("-", "−")
os.makedirs("paper_out", exist_ok=True)
NAMES = {"dqn": "DQN", "ppo_binary": "PPO binary", "ppo_grad": "PPO graduated", "cppo": "C-PPO"}


def per_seed(d, scen="flash_attack", n=5):
    d = d[(d.scenario == scen) & (d.n_hosts == n) & (d.seed < 5)]
    return d.groupby(["algo", "seed"])[["ben_loss", "mitigation"]].mean()


# ---- Table 8 (simulation) ----
if os.path.exists("stress_sim/stress_results.csv"):
    d = pd.read_csv("stress_sim/stress_results.csv")
    d = d[(d.scenario == "flash_attack") & (d.n_hosts == 5)]
    x = d.groupby(["tele", "algo", "variant", "seed"])[["ben_loss", "mitigation"]].mean()
    rows = [["Method", "Benign loss, original", "Benign loss, 1,506 B attack", "Benign loss, 600 B benign",
             "Mitigation, original", "Mitigation, 1,506 B attack"]]
    rows.append(["Static 5 Mbps"] + [fmt(x.loc["-", "static_hi", v].ben_loss) for v in ("original", "atk1506", "benign600")]
                 + [fmt(x.loc["-", "static_hi", v].mitigation) for v in ("original", "atk1506")])
    for tele in ("full", "rate"):
        for a, nm in NAMES.items():
            rows.append([f"{nm} ({tele if tele == 'full' else 'rate-only'})"]
                        + [fmt(x.loc[tele, a, v].ben_loss) for v in ("original", "atk1506", "benign600")]
                        + [fmt(x.loc[tele, a, v].mitigation) for v in ("original", "atk1506")])
    pd.DataFrame(rows[1:], columns=rows[0]).to_csv("paper_out/table8_sim_stress.csv", index=False)
    print("Table 8 (simulation):\n" + pd.DataFrame(rows[1:], columns=rows[0]).to_string(index=False))
else:
    print("stress_sim/stress_results.csv not found: run python stress_test.py to create Table 8")

# ---- Tables 9 and 10 (live) ----
orig = pd.concat([pd.read_csv("results/eval_all.csv"), pd.read_csv("live_full/eval_all.csv")])
atk = pd.concat([pd.read_csv("live_atk1464/eval_all.csv"), pd.read_csv("static_atk1464/eval_all.csv")])
mix = pd.read_csv("live_mixed_1464/eval_all.csv")
O, A, M = per_seed(orig), per_seed(atk), per_seed(mix)
L = ["sim_dqn", "sim_ppo_binary", "sim_ppo_grad", "sim_cppo"]
lab = dict(zip(L, NAMES.values()))
r9 = [["Method", "Benign loss, original", "Benign loss, 1,464 B attack", "Mitigation, original",
       "Mitigation, 1,464 B attack", "Loss minus 5 Mbps threshold, 1,464 B attack"]]
r9.append(["Static 5 Mbps", fmt(O.loc["static_hi"].ben_loss), fmt(A.loc["static_hi"].ben_loss),
           fmt(O.loc["static_hi"].mitigation), fmt(A.loc["static_hi"].mitigation), "—"])
for a in L:
    dd = A.loc[a].ben_loss - A.loc["static_hi"].ben_loss
    r9.append([lab[a], fmt(O.loc[a].ben_loss), fmt(A.loc[a].ben_loss), fmt(O.loc[a].mitigation), fmt(A.loc[a].mitigation), sgn(dd)])
pd.DataFrame(r9[1:], columns=r9[0]).to_csv("paper_out/table9_live_atk1464.csv", index=False)
print("\nTable 9 (live, 1,464 B attackers):\n" + pd.DataFrame(r9[1:], columns=r9[0]).to_string(index=False))
r10 = [["Method", "Benign loss, original-trained", "Benign loss, mixed-trained", "Mitigation, original-trained",
        "Mitigation, mixed-trained", "Loss minus 5 Mbps threshold, mixed-trained"]]
r10.append(["Static 5 Mbps", fmt(A.loc["static_hi"].ben_loss), fmt(A.loc["static_hi"].ben_loss),
            fmt(A.loc["static_hi"].mitigation), fmt(A.loc["static_hi"].mitigation), "—"])
for a in L:
    dd = M.loc[a].ben_loss - A.loc["static_hi"].ben_loss
    r10.append([lab[a], fmt(A.loc[a].ben_loss), fmt(M.loc[a].ben_loss), fmt(A.loc[a].mitigation), fmt(M.loc[a].mitigation), sgn(dd)])
pd.DataFrame(r10[1:], columns=r10[0]).to_csv("paper_out/table10_live_mixed.csv", index=False)
print("\nTable 10 (live, mixed-trained):\n" + pd.DataFrame(r10[1:], columns=r10[0]).to_string(index=False))

# ---- other conditions quoted in the text ----
print("\nPaired benign-loss difference from the 5 Mbps threshold under 1,464 B attackers (mean ± 95% interval):")
for label, src in (("original-trained", atk), ("mixed-trained", mix)):
    for scen, n in (("volumetric", 5), ("pulsing", 5), ("flash_crowd", 5), ("flash_attack", 5), ("flash_attack", 9)):
        P, S = per_seed(src, scen, n), per_seed(atk, scen, n)
        out = []
        for a in L:
            dd = P.loc[a].ben_loss - S.loc["static_hi"].ben_loss
            out.append(f"{lab[a]} {sgn(dd)}")
        print(f"  {label:16s} {scen:13s} {n}h  " + " | ".join(out))
print("\nMitigation, flash_attack 9 hosts (original-trained live, 1,464 B attackers):",
      {lab[a]: round(per_seed(atk, 'flash_attack', 9).loc[a].mitigation.mean(), 2) for a in L})
