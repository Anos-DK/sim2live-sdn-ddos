"""Analysis of the final live run -> final_out/*.csv + printed tables.  Run as a normal user:  python final_analyze.py
Unit of analysis = seed (mean of its 2 episodes); mean +/- 95% t-interval and a paired bootstrap interval over seeds.
All contrasts are PAIRED by seed (identical episode configurations). Only seeds present for every compared method are used."""
import json
import os

import numpy as np
import pandas as pd

SRC, OUT = "final_run", "final_out"
os.makedirs(OUT, exist_ok=True)
TQ = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
      11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086}
M = ["ben_loss", "ben_loss_rx", "mitigation", "false_throttle", "rtt_ms", "ping_loss"]
rng = np.random.default_rng(0)
cfg = json.load(open("final_cfg.json"))
NAME = {"thr5": "Threshold 5 Mbps", "thrL": f"Threshold {cfg['t_loss']:g} Mbps (lowest benign loss)",
        "thrM": f"Threshold {cfg['t_mit']:g} Mbps (mitigation>=0.8)", "rule_fs": "Frame-size+rate rule",
        "clf": "Supervised role detector"}
d = pd.read_csv(f"{SRC}/episodes.csv").drop_duplicates(["method", "setting", "seed", "ep"], keep="last")
ps = d.groupby(["setting", "method", "seed"])[M].mean().reset_index()


def vec(setting, method, col):
    x = ps[(ps.setting == setting) & (ps.method == method)].set_index("seed")[col].dropna()
    return x


def ci(x):
    return TQ.get(len(x) - 1, 1.96) * x.std(ddof=1) / np.sqrt(len(x)) if len(x) > 1 else np.nan


def boot(x, n=10000):
    if len(x) < 3:
        return (np.nan, np.nan)
    b = rng.choice(x.values, size=(n, len(x)), replace=True).mean(1)
    return tuple(np.percentile(b, [2.5, 97.5]))


def pooled(setting, methods, col):
    v = [vec(setting, m, col) for m in methods]
    idx = v[0].index
    for x in v[1:]:
        idx = idx.intersection(x.index)
    return sum(x[idx] for x in v) / len(v) if len(idx) else pd.Series(dtype=float)


def contrast(setting, a, b, col):
    A = pooled(setting, a if isinstance(a, list) else [a], col)
    B = pooled(setting, b if isinstance(b, list) else [b], col)
    idx = A.index.intersection(B.index)
    x = (A[idx] - B[idx])
    return x


def fmt(x, p=3):
    if len(x) == 0:
        return "n/a"
    lo, hi = boot(x)
    return f"{x.mean():+.{p}f} ± {ci(x):.{p}f}  [boot {lo:+.{p}f}, {hi:+.{p}f}]  (n={len(x)})"


OT = [f"ot_{a}" for a in ["dqn", "ppo_binary", "ppo_grad", "cppo"]]
MT = [f"mt_{a}" for a in ["dqn", "ppo_binary", "ppo_grad", "cppo"]]
PRE = {"ot": "original-trained", "mt": "mixed-trained", "ro": "rate-only"}
AL = {"dqn": "DQN", "ppo_binary": "PPO binary", "ppo_grad": "PPO graduated", "cppo": "C-PPO"}
for p_, a_ in [(p, a) for p in PRE for a in AL]:
    NAME[f"{p_}_{a_}"] = f"{AL[a_]} ({PRE[p_]})"
lab = lambda m: NAME.get(m, m)

# ---- Table A: per-method means -------------------------------------------------------------------------
rows = []
for s in ("orig", "rm1464"):
    for m in sorted(ps[ps.setting == s].method.unique()):
        r = {"setting": s, "method": lab(m), "n_seeds": len(vec(s, m, "ben_loss"))}
        for c in M:
            x = vec(s, m, c)
            r[c] = "n/a" if len(x) == 0 else (f"{x.mean():.2f} ± {ci(x):.2f}" if len(x) > 1 else f"{x.mean():.2f}")
        rows.append(r)
tabA = pd.DataFrame(rows)
tabA.to_csv(f"{OUT}/tableA_means.csv", index=False)
print("\nTABLE A: mean ± 95% interval over seeds (benign loss = switch counters; ben_loss_rx = receiver-side iperf3)\n")
print(tabA.to_string(index=False))

# ---- Table B: paired contrasts (negative benign-loss difference = first is better) ------------------------
spec = []
for s in ("orig", "rm1464"):
    spec += [(s, "PRIMARY pooled original-trained learners - threshold 5", OT, "thr5"),
             (s, "pooled original-trained learners - best-benign-loss threshold", OT, "thrL"),
             (s, "pooled original-trained learners - mitigation>=0.8 threshold", OT, "thrM"),
             (s, "pooled original-trained learners - frame-size rule", OT, "rule_fs"),
             (s, "pooled original-trained learners - supervised detector", OT, "clf"),
             (s, "frame-size rule - threshold 5", "rule_fs", "thr5"),
             (s, "supervised detector - threshold 5", "clf", "thr5")]
    spec += [(s, f"{lab(m)} - threshold 5", m, "thr5") for m in OT]
    for a in ("dqn", "ppo_grad"):
        spec.append((s, f"rate-only {a} - full-telemetry {a}", f"ro_{a}", f"ot_{a}"))
spec.append(("rm1464", "pooled mixed-trained learners - threshold 5", MT, "thr5"))
spec.append(("rm1464", "pooled mixed-trained learners - pooled original-trained", MT, OT))
rows = []
for s, name, a, b in spec:
    r = {"setting": s, "contrast": name}
    for c in ("ben_loss", "ben_loss_rx", "mitigation"):
        r[c] = fmt(contrast(s, a, b, c))
    rows.append(r)
tabB = pd.DataFrame(rows)
tabB.to_csv(f"{OUT}/tableB_paired.csv", index=False)
print("\nTABLE B: paired differences (mean ± 95% t-interval [bootstrap interval], n seeds)\n")
print(tabB.to_string(index=False, max_colwidth=62))

# ---- Table C: effect of the frame-size-only change (rm1464 minus orig), same seeds -----------------------
rows = []
ms = sorted(set(ps[ps.setting == "rm1464"].method) & set(ps[ps.setting == "orig"].method))
for m in ms + ["POOLED original-trained"]:
    mm = OT if m.startswith("POOLED") else [m]
    r = {"method": lab(m)}
    for c in ("ben_loss", "mitigation"):
        x = pooled("rm1464", mm, c)
        y = pooled("orig", mm, c)
        i = x.index.intersection(y.index)
        r[f"{c}: rm1464 - orig"] = fmt(x[i] - y[i])
    rows.append(r)
# difference-in-differences: does the learners' advantage over threshold 5 change when only frame size changes?
for c in ("ben_loss", "mitigation"):
    g_rm, g_or = contrast("rm1464", OT, "thr5", c), contrast("orig", OT, "thr5", c)
    i = g_rm.index.intersection(g_or.index)
    rows.append({"method": f"DIFF-IN-DIFF {c}: (learners - thr5)[rm1464] - (learners - thr5)[orig]",
                 "ben_loss: rm1464 - orig": fmt(g_rm[i] - g_or[i]) if c == "ben_loss" else "",
                 "mitigation: rm1464 - orig": fmt(g_rm[i] - g_or[i]) if c == "mitigation" else ""})
tabC = pd.DataFrame(rows)
tabC.to_csv(f"{OUT}/tableC_frame_size_effect.csv", index=False)
print("\nTABLE C: frame-size-only change at identical offered rate (rm1464 minus orig, paired by seed)\n")
print(tabC.to_string(index=False, max_colwidth=70))

# ---- Table D: time to first quarantine of an attacker (from per-step traces) -----------------------------
if os.path.exists(f"{SRC}/trace.csv"):
    t = pd.read_csv(f"{SRC}/trace.csv")
    t = t[t.is_atk == 1].drop_duplicates(["method", "setting", "seed", "ep", "sweep", "host"], keep="last")
    rows = []
    for (s, m), g in t.groupby(["setting", "method"]):
        first = g[g.act == 3].groupby(["seed", "ep", "host"]).t.min()
        allh = g.groupby(["seed", "ep", "host"]).size().index
        rows.append({"setting": s, "method": lab(m), "attacker_instances": len(allh),
                     "quarantined_%": round(100 * len(first) / len(allh), 1),
                     "median_s_to_quarantine": round(float(first.median()), 1) if len(first) else np.nan})
    tabD = pd.DataFrame(rows)
    tabD.to_csv(f"{OUT}/tableD_time_to_quarantine.csv", index=False)
    print("\nTABLE D: attackers quarantined at least once, and median seconds from start of control\n")
    print(tabD.to_string(index=False))

# ---- sanity: rate matching and seed counts -----------------------------------------------------------------
x = d[d.method == "thr5"].pivot_table(index=["seed", "ep"], columns="setting", values="atk_rate_nominal")
if {"orig", "rm1464"} <= set(x.columns):
    rel = ((x["rm1464"] - x["orig"]).abs() / x["orig"].replace(0, np.nan)).dropna()
    print(f"\nrate-matching check: max relative difference in nominal attacker rate, orig vs rm1464 = {rel.max():.4f}")
print("\nseeds per method/setting:", ps.groupby(["setting", "method"]).seed.nunique().to_dict())
print(f"threshold sweep chosen in simulation: {cfg['t_loss']} Mbps (lowest benign loss) and {cfg['t_mit']} Mbps (mitigation >= 0.8)")
print(f"tables written to {OUT}/")
