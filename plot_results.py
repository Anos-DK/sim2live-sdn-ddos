"""Figures + tables from results/ (mean +/- std over seeds). Usage: python plot_results.py [results_dir]"""
import glob
import os
import sys
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
RES = sys.argv[1] if len(sys.argv) > 1 else "results"
plt.rcParams.update({"font.size": 10, "figure.dpi": 300})

ORDER = ["static_lo", "static_hi", "dqn", "ppo_binary", "ppo_grad", "cppo"]
LABEL = {"static_lo": "Static (2.5 Mbps)", "static_hi": "Static (5 Mbps)", "dqn": "DQN (graduated)",
         "ppo_binary": "PPO (binary)", "ppo_grad": "PPO (graduated, fixed $\\lambda$)",
         "cppo": "C-PPO (adaptive $\\lambda$)"}
COLOR = {"static_lo": "#95a5a6", "static_hi": "#34495e", "dqn": "#e67e22", "ppo_binary": "#2980b9",
         "ppo_grad": "#8e44ad", "cppo": "#27ae60"}
CONDS = [("volumetric", 5, "Volumetric"), ("pulsing", 5, "Pulsing"), ("flash_crowd", 5, "Flash crowd"),
         ("flash_attack", 5, "Flash + attack"), ("flash_attack", 9, "Flash + attack\n(9 hosts)")]
MARK = ["o", "s", "^", "D", "P"]

ev = pd.read_csv(os.path.join(RES, "eval_all.csv"))
per_seed = ev.groupby(["algo", "seed", "scenario", "n_hosts"], as_index=False).mean(numeric_only=True)
algos = [a for a in ORDER if a in per_seed["algo"].values]


def stat(algo, scen, n, col):
    v = per_seed[(per_seed.algo == algo) & (per_seed.scenario == scen) & (per_seed.n_hosts == n)][col].dropna()
    if len(v) == 0:
        return np.nan, np.nan
    return float(v.mean()), float(v.std(ddof=1)) if len(v) > 1 else 0.0


# ---- Fig 1: learning curves (mean +/- std over seeds, 3-episode moving average)
learners = [a for a in ["dqn", "ppo_binary", "ppo_grad", "cppo"] if glob.glob(os.path.join(RES, f"train_{a}_s*.csv"))]
if learners:
    fig, axes = plt.subplots(1, 3, figsize=(14, 4))
    for a in learners:
        runs = [pd.read_csv(f) for f in sorted(glob.glob(os.path.join(RES, f"train_{a}_s*.csv")))]
        L = min(len(r) for r in runs)
        for ax, col in zip(axes, ["reward", "ben_loss", "lambda"]):
            if col == "lambda" and a != "cppo":
                continue
            arr = np.array([r[col].rolling(3, min_periods=1).mean().values[:L] for r in runs])
            x = np.arange(1, L + 1)
            ax.plot(x, arr.mean(0), color=COLOR[a], lw=2, label=LABEL[a])
            if len(runs) > 1:
                ax.fill_between(x, arr.mean(0) - arr.std(0), arr.mean(0) + arr.std(0), color=COLOR[a], alpha=0.15)
    axes[0].set_title("Training reward")
    axes[1].set_title("Benign goodput loss during training")
    axes[1].axhline(0.25, color="red", ls="--", lw=1, label="Constraint limit")
    axes[2].set_title("Dual variable $\\lambda$ (C-PPO)")
    for ax in axes:
        ax.set_xlabel("Episode"); ax.grid(alpha=0.3)
    axes[0].legend(fontsize=7); axes[1].legend(fontsize=7)
    plt.tight_layout(); plt.savefig(os.path.join(RES, "fig1_learning_curves.png")); plt.close()

# ---- Fig 2: per-condition comparison with error bars
fig, axes = plt.subplots(1, 3, figsize=(15, 4.2))
metrics = [("mitigation", "Attack mitigation (higher better)"), ("ben_loss", "Benign goodput loss (lower better)"),
           ("rtt_ms", "Benign RTT, ms (lower better)")]
w = 0.8 / max(len(algos), 1)
x = np.arange(len(CONDS))
for ax, (col, title) in zip(axes, metrics):
    for i, a in enumerate(algos):
        mu = [stat(a, s, n, col)[0] for s, n, _ in CONDS]
        sd = [stat(a, s, n, col)[1] for s, n, _ in CONDS]
        ax.bar(x + (i - (len(algos) - 1) / 2) * w, mu, w, yerr=sd, capsize=2, color=COLOR[a], label=LABEL[a])
    ax.set_xticks(x); ax.set_xticklabels([c[2] for c in CONDS], fontsize=8)
    ax.set_title(title); ax.grid(axis="y", alpha=0.3)
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=len(algos), fontsize=8, frameon=False)
plt.tight_layout(rect=(0, 0.07, 1, 1)); plt.savefig(os.path.join(RES, "fig2_scenario_comparison.png")); plt.close()

# ---- Fig 3: security-QoS trade-off (attack scenarios only), marker = condition
fig, ax = plt.subplots(figsize=(6.4, 4.8))
for a in algos:
    for j, (s, n, nm) in enumerate(CONDS):
        if s == "flash_crowd":
            continue
        mx, sx = stat(a, s, n, "ben_loss"); my, sy = stat(a, s, n, "mitigation")
        if np.isnan(mx) or np.isnan(my):
            continue
        ax.errorbar(mx, my, xerr=sx, yerr=sy, fmt=MARK[j], color=COLOR[a], alpha=0.85, ms=7, elinewidth=0.8)
hand = [plt.Line2D([], [], marker="o", ls="", color=COLOR[a], label=LABEL[a]) for a in algos]
hand += [plt.Line2D([], [], marker=MARK[j], ls="", color="k", label=CONDS[j][2].replace("\n", " "))
         for j in range(len(CONDS)) if CONDS[j][0] != "flash_crowd"]
ax.legend(handles=hand, fontsize=6.5, loc="best")
ax.set_xlabel("Benign goodput loss (lower = better QoS)"); ax.set_ylabel("Attack mitigation (higher = better)")
ax.set_title("Security-QoS trade-off (ideal: top-left)"); ax.grid(alpha=0.3)
plt.tight_layout(); plt.savefig(os.path.join(RES, "fig3_qos_tradeoff.png")); plt.close()

# ---- Table: mean +/- std per algo x condition
rows = []
for a in algos:
    for s, n, nm in CONDS:
        r = {"method": LABEL[a].replace("$\\lambda$", "lambda"), "condition": nm.replace("\n", " ")}
        for col in ["mitigation", "ben_loss", "false_throttle", "rtt_ms", "ping_loss"]:
            m, sd = stat(a, s, n, col)
            r[col] = "n/a" if np.isnan(m) else f"{m:.3f} ± {sd:.3f}" if col != "rtt_ms" else f"{m:.1f} ± {sd:.1f}"
        rows.append(r)
tab = pd.DataFrame(rows)
tab.to_csv(os.path.join(RES, "results_table.csv"), index=False)
with open(os.path.join(RES, "results_table.md"), "w") as f:
    f.write(tab.to_markdown(index=False) if hasattr(tab, "to_markdown") else tab.to_string(index=False))
n_seeds = per_seed[per_seed.algo.isin(["dqn", "ppo_binary", "ppo_grad", "cppo"])].groupby("algo")["seed"].nunique()
print("seeds per learner:", n_seeds.to_dict())
print(tab.to_string(index=False))
print(f"saved figures/tables in {RES}/")
