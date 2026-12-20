"""Unified analysis of ALL experiments -> paper_out/ (tables .csv/.md and figures .png).

Sources (missing ones are skipped):
  results/eval_all.csv                LIVE: static baselines (seeds 0-4) + live-TRAINED learners (seeds 0-2)
  live_full/eval_all.csv              LIVE: sim-TRAINED learners, full telemetry
  live_rateonly/eval_all.csv          LIVE: sim-TRAINED learners, rate-only telemetry
  sim_results/sim_eval.csv            SIMULATION, full telemetry
  sim_results_rateonly/sim_eval.csv   SIMULATION, rate-only telemetry
Method keys: static_lo/static_hi | LT_<algo> live-trained | ST_<algo> sim-trained (full) | STR_<algo> sim-trained (rate-only)
Statistics: per-seed means over episodes; mean +/- 95% t-interval over seeds; PAIRED differences by seed
(all methods see identical episode configurations for a given seed). Exploratory: no p-values, no multiplicity correction.
"""
import os
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
OUT = "paper_out"
os.makedirs(OUT, exist_ok=True)
KEY = ["algo", "seed", "scenario", "n_hosts", "ep"]
METR = ["mitigation", "ben_loss", "false_throttle", "rtt_ms", "ping_loss"]
CONDS = [("volumetric", 5, "Volumetric"), ("pulsing", 5, "Pulsing"), ("flash_crowd", 5, "Flash crowd"),
         ("flash_attack", 5, "Flash+attack"), ("flash_attack", 9, "Flash+attack, 9 hosts")]
BASE = {"dqn": "DQN (graduated)", "ppo_binary": "PPO (binary)", "ppo_grad": "PPO (graduated)",
        "cppo": "C-PPO (graduated, adaptive lambda)"}
PRE = {"LT": "live-trained", "ST": "sim-trained", "STR": "sim-trained rate-only"}
TC = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262}


def label(m):
    if m == "static_lo":
        return "Static 2.5 Mbps"
    if m == "static_hi":
        return "Static 5 Mbps"
    p, a = m.split("_", 1)
    return f"{PRE[p]} {BASE[a]}"


def read(path, rename):
    if not os.path.exists(path):
        print("missing:", path)
        return pd.DataFrame()
    d = pd.read_csv(path).drop_duplicates(KEY, keep="last")
    d["method"] = d["algo"].map(rename)
    return d.dropna(subset=["method"])


def stat_names(prefix, algos=("dqn", "ppo_binary", "ppo_grad", "cppo")):
    return {a: f"{prefix}_{a}" for a in algos}


live = pd.concat([
    read("results/eval_all.csv", {"static_lo": "static_lo", "static_hi": "static_hi", **stat_names("LT")}),
    read("live_full/eval_all.csv", {f"sim_{a}": f"ST_{a}" for a in BASE}),
    read("live_rateonly/eval_all.csv", {f"sim_{a}": f"STR_{a}" for a in BASE}),
], ignore_index=True)
sim = pd.concat([
    read("sim_results/sim_eval.csv", {**{a: f"ST_{a}" for a in BASE}, "static_lo": "static_lo", "static_hi": "static_hi"}),
    read("sim_results_rateonly/sim_eval.csv", {a: f"STR_{a}" for a in BASE}),
], ignore_index=True)
for c in METR:
    for d in (live, sim):
        if c not in d.columns:
            d[c] = np.nan


def per_seed(d):
    return d.groupby(["method", "seed", "scenario", "n_hosts"])[METR].mean().reset_index()


PS, PSS = per_seed(live), per_seed(sim)


def vals(ps, m, scen, n, col):
    return ps[(ps.method == m) & (ps.scenario == scen) & (ps.n_hosts == n)].set_index("seed")[col].dropna()


def ci(x):
    k = len(x)
    return TC.get(k - 1, 2.0) * x.std(ddof=1) / np.sqrt(k) if k > 1 else np.nan


def ms(ps, m, scen, n, col):
    v = vals(ps, m, scen, n, col)
    return (v.mean() if len(v) else np.nan), (ci(v) if len(v) > 1 else np.nan), len(v)


def paired(ps, a, b, scen, n, col):
    va, vb = vals(ps, a, scen, n, col), vals(ps, b, scen, n, col)
    d = (va - vb).dropna()
    return (d.mean() if len(d) else np.nan), (ci(d) if len(d) > 1 else np.nan), len(d)


def fmt(m, h, k, p=2):
    return "n/a" if np.isnan(m) else (f"{m:.{p}f} ± {h:.{p}f} (n={k})" if not np.isnan(h) else f"{m:.{p}f} (n={k})")


def save(df, name):
    df.to_csv(f"{OUT}/{name}.csv", index=False)
    with open(f"{OUT}/{name}.md", "w") as f:
        try:
            f.write(df.to_markdown(index=False))
        except Exception:  # noqa: BLE001
            f.write(df.to_string(index=False))


methods = set(PS.method)
ALGS = list(BASE)

# ---- Table 1/2: main live tables ---------------------------------------------------------------
def main_table(ms_list, name):
    rows = []
    for scen, n, nm in CONDS:
        for m in ms_list:
            if m not in methods:
                continue
            r = {"condition": nm, "method": label(m)}
            for col in ["mitigation", "ben_loss", "false_throttle", "ping_loss", "rtt_ms"]:
                r[col] = fmt(*ms(PS, m, scen, n, col), p=1 if col == "rtt_ms" else 2)
            rows.append(r)
    save(pd.DataFrame(rows), name)


main_table(["static_lo", "static_hi"] + [f"LT_{a}" for a in ALGS] + [f"ST_{a}" for a in ALGS], "table1_live_full_telemetry")
main_table(["static_hi"] + [f"ST_{a}" for a in ALGS] + [f"STR_{a}" for a in ALGS], "table2_live_rate_only")

# ---- Table 3: paired differences (pre-specified contrasts) --------------------------------------
contrasts = []
for a in ALGS:
    contrasts.append((f"ST_{a}", "static_hi", f"P1 sim-trained {a} (full) - static 5 Mbps"))
    contrasts.append((f"STR_{a}", "static_hi", f"P1r sim-trained {a} (rate-only) - static 5 Mbps"))
    contrasts.append((f"ST_{a}", f"LT_{a}", f"P4 sim-trained - live-trained, {a}"))
contrasts += [("ST_ppo_grad", "ST_ppo_binary", "P2 graduated - binary PPO (full)"),
              ("STR_ppo_grad", "STR_ppo_binary", "P2r graduated - binary PPO (rate-only)"),
              ("ST_cppo", "ST_ppo_grad", "P3 C-PPO - graduated PPO fixed (full)"),
              ("STR_cppo", "STR_ppo_grad", "P3r C-PPO - graduated PPO fixed (rate-only)")]
rows = []
for a, b, nm in contrasts:
    if a not in methods or b not in methods:
        continue
    for scen, n, cn in CONDS:
        r = {"contrast": nm, "condition": cn}
        for col in ["ben_loss", "mitigation"]:
            m, h, k = paired(PS, a, b, scen, n, col)
            r[f"d_{col}"] = fmt(m, h, k, 3)
            r[f"{col}_CI_excludes_0"] = "" if np.isnan(h) else ("YES" if abs(m) > h else "no")
        rows.append(r)
save(pd.DataFrame(rows), "table3_paired_differences")

# ---- Table 4: simulator fidelity (sim vs live, same seeds) ----------------------------------------
rows = []
for m in [f"ST_{a}" for a in ALGS] + [f"STR_{a}" for a in ALGS] + ["static_lo", "static_hi"]:
    for scen, n, cn in CONDS:
        lv, sv = vals(PS, m, scen, n, "ben_loss"), vals(PSS, m, scen, n, "ben_loss")
        common = lv.index.intersection(sv.index)
        if len(common) == 0:
            continue
        d = (lv[common] - sv[common])
        rows.append({"method": label(m), "condition": cn, "n_seeds": len(common),
                     "sim_ben_loss": round(sv[common].mean(), 3), "live_ben_loss": round(lv[common].mean(), 3),
                     "live_minus_sim": round(d.mean(), 3)})
fid = pd.DataFrame(rows)
save(fid, "table4_sim_vs_live")

# ---- Figures ----------------------------------------------------------------------------------------
COL = {"static_lo": "#95a5a6", "static_hi": "#34495e", "LT_cppo": "#c0392b", "ST_ppo_binary": "#2980b9",
       "ST_ppo_grad": "#8e44ad", "ST_dqn": "#e67e22", "ST_cppo": "#27ae60"}


def bars(col, title, fname, ylabel):
    ml = [m for m in COL if m in methods]
    fig, ax = plt.subplots(figsize=(13, 4.6))
    w = 0.8 / len(ml)
    for i, m in enumerate(ml):
        mu = [ms(PS, m, s, n, col)[0] for s, n, _ in CONDS]
        er = [ms(PS, m, s, n, col)[1] for s, n, _ in CONDS]
        ax.bar(np.arange(len(CONDS)) + (i - (len(ml) - 1) / 2) * w, mu, w, yerr=np.nan_to_num(er), capsize=2,
               color=COL[m], label=label(m))
    ax.set_xticks(range(len(CONDS)))
    ax.set_xticklabels([c[2] for c in CONDS])
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.grid(axis="y", alpha=0.3)
    ax.legend(fontsize=7.5, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.1), frameon=False)
    plt.tight_layout()
    plt.savefig(f"{OUT}/{fname}", dpi=250)
    plt.close()


bars("ben_loss", "LIVE testbed: benign goodput loss (lower is better), mean and 95% CI over seeds",
     "fig1_live_benign_loss.png", "benign goodput loss")
bars("mitigation", "LIVE testbed: attack mitigation (higher is better), mean and 95% CI over seeds",
     "fig2_live_mitigation.png", "attack mitigation")

if len(fid):
    fig, ax = plt.subplots(figsize=(5.6, 5.2))
    cmap = dict(zip([c[2] for c in CONDS], ["#2980b9", "#8e44ad", "#27ae60", "#e67e22", "#c0392b"]))
    for _, r in fid.iterrows():
        if not (r["method"].startswith("sim-trained")):
            continue
        ax.scatter(r["sim_ben_loss"], r["live_ben_loss"], color=cmap[r["condition"]],
                   marker="^" if "rate-only" in r["method"] else "o", s=38, alpha=0.8)
    ax.plot([0, 1], [0, 1], "k--", lw=1)
    ax.set_xlabel("simulated benign loss")
    ax.set_ylabel("live benign loss")
    ax.set_title("Simulator fidelity (sim-trained policies)")
    hand = [plt.Line2D([], [], marker="o", ls="", color=c, label=k.replace(", 9 hosts", " 9h")) for k, c in cmap.items()]
    hand += [plt.Line2D([], [], marker="o", ls="", color="k", label="full telemetry"),
             plt.Line2D([], [], marker="^", ls="", color="k", label="rate-only")]
    ax.legend(handles=hand, fontsize=7)
    ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(f"{OUT}/fig3_sim_vs_live.png", dpi=250)
    plt.close()

# telemetry ablation figure: live benign loss, full vs rate-only, flash+attack and pulsing
fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
for ax, (scen, n, cn) in zip(axes, [CONDS[3], CONDS[1]]):
    for j, (pre, c) in enumerate([("ST", "#27ae60"), ("STR", "#e67e22")]):
        mu = [ms(PS, f"{pre}_{a}", scen, n, "ben_loss")[0] for a in ALGS]
        er = [ms(PS, f"{pre}_{a}", scen, n, "ben_loss")[1] for a in ALGS]
        ax.bar(np.arange(len(ALGS)) + (j - 0.5) * 0.38, mu, 0.38, yerr=np.nan_to_num(er), capsize=2, color=c,
               label="full telemetry" if pre == "ST" else "rate-only")
    if "static_hi" in methods:
        ax.axhline(ms(PS, "static_hi", scen, n, "ben_loss")[0], color="#34495e", ls="--", lw=1, label="static 5 Mbps")
    ax.set_xticks(range(len(ALGS)))
    ax.set_xticklabels(["DQN", "PPO bin.", "PPO grad.", "C-PPO"])
    ax.set_title(cn + " (live)")
    ax.grid(axis="y", alpha=0.3)
axes[0].set_ylabel("benign goodput loss")
axes[0].legend(fontsize=7)
plt.tight_layout()
plt.savefig(f"{OUT}/fig4_telemetry_ablation.png", dpi=250)
plt.close()

# ---- console summary ---------------------------------------------------------------------------------
print("seeds per method (live):", PS.groupby("method")["seed"].nunique().to_dict())
print(f"files written to {OUT}/:", sorted(os.listdir(OUT)))
t3 = pd.read_csv(f"{OUT}/table3_paired_differences.csv")
key = t3[t3["contrast"].str.startswith(("P1 ", "P2 ", "P3 "))]
print("\n--- paired benign-loss differences (negative = first method better), CI excludes 0?")
print(key[["contrast", "condition", "d_ben_loss", "ben_loss_CI_excludes_0"]].to_string(index=False))
if len(fid):
    print("\n--- simulator fidelity: mean |live - sim| benign loss, by condition")
    print(fid.assign(abs_gap=fid.live_minus_sim.abs()).groupby("condition")["abs_gap"].mean().round(3).to_string())
