"""
Final analysis for the report.

Input: either
  * the CSV exported from the admin page (Export CSV), or
  * the local backup folder(s), if Supabase was unavailable:
        python analysis.py --local ../experiment/backup
    (reads every backup/station*/<session_uid>.json; duplicates are merged)

  python analysis.py trials_export.csv
  python analysis.py trials_export.csv --exclude-flagged
  python analysis.py trials_export.csv --exclude S1-07 S2-11

Output (results/ folder): summary.txt, participants.csv,
  fig_woa_means.png, fig_woa_paired.png, fig_diff_hist.png, fig_trust.png
"""
import argparse
import glob
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

AI, ALG = "#2a78d6", "#eb6834"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")


def load_local(folder):
    rows, sessions = [], {}
    for path in glob.glob(os.path.join(folder, "station*", "*.json")):
        with open(path) as f:
            rec = json.load(f)
        s = rec["session"]
        sessions[s["session_uid"]] = s
        rows.extend(rec["trials"])
    df = pd.DataFrame(rows).drop_duplicates(["session_uid", "trial_n"])
    sdf = pd.DataFrame(sessions.values())[["session_uid", "trust_ai", "trust_alg"]]
    df = df.merge(sdf, on="session_uid", how="left")
    df["flagged"] = 0
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", nargs="?")
    ap.add_argument("--local")
    ap.add_argument("--exclude-flagged", action="store_true")
    ap.add_argument("--exclude", nargs="*", default=[])
    a = ap.parse_args()
    if not a.csv and not a.local:
        ap.error("give an exported CSV or --local <backup folder>")

    df = load_local(a.local) if a.local else pd.read_csv(a.csv)
    os.makedirs(OUT, exist_ok=True)
    n_trials_total = len(df)
    dropped = int(df["woa"].isna().sum())

    if a.exclude_flagged and "flagged" in df:
        df = df[df["flagged"] != 1]
    if a.exclude:
        df = df[~df["participant"].isin(a.exclude)]

    # one mean WoA per participant per label (the unit of analysis)
    per = (df.dropna(subset=["woa"])
             .groupby(["session_uid", "participant", "version", "label"])["woa"].mean()
             .unstack("label").reset_index())
    trust = df.groupby("session_uid")[["trust_ai", "trust_alg"]].first().reset_index()
    per = per.merge(trust, on="session_uid", how="left").dropna(subset=["AI", "algorithm"])
    per["diff"] = per["AI"] - per["algorithm"]
    per.to_csv(os.path.join(OUT, "participants.csv"), index=False)

    n = len(per)
    d = per["diff"].to_numpy()
    sw = stats.shapiro(d) if n >= 3 else None
    tt = stats.ttest_rel(per["AI"], per["algorithm"])
    ci = tt.confidence_interval()
    dz = d.mean() / d.std(ddof=1)
    wx = stats.wilcoxon(per["AI"], per["algorithm"], zero_method="wilcox", correction=True, method="approx")
    z = float(getattr(wx, "zstatistic", np.nan))
    tr = stats.ttest_rel(per["trust_ai"], per["trust_alg"]) if per["trust_ai"].notna().all() else None
    rho = stats.spearmanr(per["trust_ai"] - per["trust_alg"], d) if tr is not None else None
    normal = sw is not None and sw.pvalue >= .05

    lines = [
        "AI vs algorithm advice: results",
        "=" * 40,
        f"Participants analysed: {n}  (version A: {(per.version=='A').sum()}, B: {(per.version=='B').sum()})",
        f"Trials: {n_trials_total}; dropped (initial = advice): {dropped}",
        "",
        "Weight of Advice (per-participant means)",
        f"  AI system : M = {per.AI.mean():.3f}, SD = {per.AI.std(ddof=1):.3f}, Mdn = {per.AI.median():.3f}",
        f"  Algorithm : M = {per.algorithm.mean():.3f}, SD = {per.algorithm.std(ddof=1):.3f}, Mdn = {per.algorithm.median():.3f}",
        f"  Difference: M = {d.mean():.3f}, SD = {d.std(ddof=1):.3f}, 95% CI [{ci.low:.3f}, {ci.high:.3f}]",
        "",
        f"Normality of differences (Shapiro-Wilk): W = {sw.statistic:.3f}, p = {sw.pvalue:.3f}" if sw else "Shapiro-Wilk: n too small",
        f"  -> report the {'paired t-test' if normal else 'Wilcoxon signed-rank test'} as the main test",
        "",
        f"Paired t-test : t({n-1}) = {tt.statistic:.2f}, p = {tt.pvalue:.4f}, Cohen's d_z = {dz:.2f}",
        f"Wilcoxon      : W = {wx.statistic:.1f}, z = {z:.2f}, p = {wx.pvalue:.4f}",
    ]
    if tr is not None:
        lines += ["",
                  f"Trust (1-7): AI M = {per.trust_ai.mean():.2f} (SD {per.trust_ai.std(ddof=1):.2f}), "
                  f"algorithm M = {per.trust_alg.mean():.2f} (SD {per.trust_alg.std(ddof=1):.2f})",
                  f"  paired t({n-1}) = {tr.statistic:.2f}, p = {tr.pvalue:.4f}",
                  f"  stated vs revealed trust (Spearman rho between trust difference and WoA difference) = {rho.statistic:.2f}, p = {rho.pvalue:.3f}"]
    if a.exclude or a.exclude_flagged:
        lines += ["", f"Exclusions applied: flagged={a.exclude_flagged}, ids={a.exclude}"]
    summary = "\n".join(lines)
    open(os.path.join(OUT, "summary.txt"), "w").write(summary + "\n")
    print(summary)

    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})

    # Fig 1: means with SD error bars (required by the brief)
    fig, ax = plt.subplots(figsize=(5, 4.2))
    means = [per.AI.mean(), per.algorithm.mean()]
    sds = [per.AI.std(ddof=1), per.algorithm.std(ddof=1)]
    ax.bar(["AI system", "Algorithm"], means, yerr=sds, capsize=8, color=[AI, ALG], width=0.55)
    for i, (m, s) in enumerate(zip(means, sds)):
        ax.text(i, m + s + 0.02, f"{m:.2f}", ha="center", fontweight="bold")
    ax.set_ylim(0, 1.05); ax.set_ylabel("Weight of Advice (mean ± SD)")
    ax.set_title(f"WoA by advice source (n = {n})")
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_woa_means.png"), dpi=200); plt.close(fig)

    # Fig 2: paired lines
    fig, ax = plt.subplots(figsize=(5, 4.2))
    for _, r in per.iterrows():
        ax.plot([0, 1], [r.AI, r.algorithm], color=ALG if r.algorithm > r.AI else AI, alpha=.5, lw=1.2)
    ax.scatter([0] * n, per.AI, color=AI, zorder=3, s=22)
    ax.scatter([1] * n, per.algorithm, color=ALG, zorder=3, s=22)
    ax.set_xticks([0, 1], ["AI system", "Algorithm"]); ax.set_xlim(-.3, 1.3); ax.set_ylim(0, 1.02)
    ax.set_ylabel("Weight of Advice"); ax.set_title("Each participant")
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_woa_paired.png"), dpi=200); plt.close(fig)

    # Fig 3: distribution of differences
    fig, ax = plt.subplots(figsize=(5, 3.6))
    ax.hist(d, bins=np.linspace(-1, 1, 17), color="#52514e", edgecolor="white")
    ax.axvline(0, color="black", ls="--", lw=1)
    ax.set_xlabel("WoA(AI) − WoA(algorithm)"); ax.set_ylabel("Participants")
    ax.set_title("Paired differences")
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_diff_hist.png"), dpi=200); plt.close(fig)

    # Fig 4: trust ratings with SD error bars
    if tr is not None:
        fig, ax = plt.subplots(figsize=(5, 4.2))
        tm = [per.trust_ai.mean(), per.trust_alg.mean()]
        ts = [per.trust_ai.std(ddof=1), per.trust_alg.std(ddof=1)]
        ax.bar(["AI system", "Algorithm"], tm, yerr=ts, capsize=8, color=[AI, ALG], width=0.55)
        ax.set_ylim(1, 7.4); ax.set_ylabel("Trust rating, 1–7 (mean ± SD)")
        ax.set_title("Self-reported trust")
        fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_trust.png"), dpi=200); plt.close(fig)

    print(f"\nFigures and tables written to {OUT}")


if __name__ == "__main__":
    main()
