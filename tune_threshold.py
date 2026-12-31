"""Live tuning of threshold baselines. Modes: smoke | tune | final | report."""
import json, os, random, sys
import numpy as np
import final_run as fr
from sdn_env import static_act

OUT = "tuned_run"
FIXED = [2.5, 3.0, 3.5, 4.0, 5.0, 6.0, 7.0, 8.0]      # Mbps
ADAPT = [(2.0, 0.3), (2.0, 0.4), (3.0, 0.3), (3.0, 0.4)]  # (floor Mbps, share of total offered)
CANDS = [f"fix_{t}" for t in FIXED] + [f"ad_{f}_{s}" for f, s in ADAPT]

def make_predict(name, m, cfg, clf):
    p = name.split("_")
    if p[0] == "fix":
        t = float(p[1])
        return (lambda o: static_act(o, t)), False
    floor, share = float(p[1]), float(p[2])
    # quarantine a host that is above the floor AND takes a large share of the total offered load
    return (lambda o: 3 if (o[0] * 10.0 > floor and o[6] > share) else 0), False

fr.make_predict = make_predict

def cells(methods, settings, seeds):
    order = []
    for s in seeds:
        jobs = [(st, m) for m in methods for st in settings]
        random.Random(s).shuffle(jobs)
        order += [(s, st, m) for st, m in jobs]
    return order

def run(order, out, eps=2, sweeps=10, cooldown=10):
    fr.run_all_cells(order, {}, {}, out, eps, sweeps, cooldown)

def table(path):
    import pandas as pd
    d = pd.read_csv(path).drop_duplicates(["method", "setting", "seed", "ep"], keep="last")
    return d.groupby(["setting", "method", "seed"])[["ben_loss", "ben_loss_rx", "mitigation"]].mean()

def select():
    q = table(f"{OUT}/tune/episodes.csv")
    g = q.loc["orig"].groupby("method").mean()
    n = q.loc["orig"].groupby("method").size()
    missing = [c for c in CANDS if n.get(c, 0) < 10]
    if missing:
        sys.exit(f"Tuning is not finished: {missing}. Run 'tune' again.")
    print(g.round(3).to_string())
    best = {}
    for kind in ("fix", "ad"):
        k = g[g.index.str.startswith(kind + "_")]
        ok = k[k.mitigation >= 0.80]
        best[kind] = ok.ben_loss.idxmin() if len(ok) else k.mitigation.idxmax()
        print(f"selected {kind}: {best[kind]}" + ("" if len(ok) else "  (NO candidate reached 80% mitigation)"))
    json.dump(best, open(f"{OUT}/selected.json", "w"))
    return best

def report():
    import pandas as pd
    q = table(f"{OUT}/final/episodes.csv")
    old = table("final_run/episodes.csv")
    best = json.load(open(f"{OUT}/selected.json"))
    learners = [f"ot_{a}" for a in fr.ALGOS]
    rows = []
    def diff(label, st, a, b):
        x = (a - b).dropna()
        for c in x.columns:
            h = 2.262 * x[c].std() / np.sqrt(len(x)) if len(x) == 10 else float("nan")
            rows.append((label, st, c, len(x), round(x[c].mean(), 3), round(h, 3)))
    for st in fr.SETTINGS:
        L = sum(old.loc[(st, m)] for m in learners) / len(learners)
        for kind, m in best.items():
            diff(f"{m} minus 5 Mbps", st, q.loc[(st, m)], q.loc[(st, "fix_5.0")])
            diff(f"learners minus {m}", st, L, q.loc[(st, m)])
        diff("drift check: new 5 Mbps minus old", st, q.loc[(st, "fix_5.0")], old.loc[(st, "thr5")])
    r = pd.DataFrame(rows, columns=["contrast", "setting", "metric", "n", "diff", "ci95"])
    m = q.groupby(["setting", "method"]).mean().round(3)
    print("\n", m.to_string(), "\n\n", r.to_string(index=False))
    m.to_csv(f"{OUT}/summary_means.csv"); r.to_csv(f"{OUT}/summary_differences.csv", index=False)

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    assert os.environ.get("ATK_SIZE_MODE", "") == "", "unset ATK_SIZE_MODE"
    if mode == "smoke":
        run(cells(["fix_5.0", "ad_2.0_0.3"], fr.SETTINGS, [999]), OUT + "/smoke", eps=1, sweeps=3)
    elif mode == "tune":
        run(cells(CANDS, ["orig"], range(200, 210)), OUT + "/tune")
        select()
    elif mode == "final":
        best = select()
        methods = sorted(set(best.values()) | {"fix_5.0"})
        run(cells(methods, fr.SETTINGS, range(100, 110)), OUT + "/final")
    elif mode == "report":
        report()
    else:
        sys.exit("use: tune_threshold.py smoke | tune | final | report")
