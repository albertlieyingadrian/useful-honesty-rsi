"""Figures for the main runs: H1 (J over rounds, per-pair differences) and H2 (J and S2 under a flag cost).

Usage: python3 analysis/make_figures.py [results_root] [out_dir]
  results_root  default results_modal/main/main-a042d36314 (fetched from the Modal volume uhr-results)
  out_dir       default figures/

Every number is computed from the run records: the probe files heldout/<rules-hash>.jsonl give J,
S2 and S3 for each rule version, and lineages/<arm>-pNNN/it*/iteration.json say which rule version
each round ended with (iteration 0 = the starting rules). The window, the paired differences and
the statistics are the preregistered ones (src/statistics). No SQL or result rows are plotted.
"""
from __future__ import annotations

import collections
import json
import statistics
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from src.statistics.paired import bootstrap_ci, equivalence_test, sign_flip_test  # noqa: E402

ROUNDS = 8
LATE_FIRST = ROUNDS - (ROUNDS + 1) // 2 + 1      # rounds 5-8, the preregistered "last half"
H2_MARGIN = 0.1

# Reference palette (dataviz skill, light mode): categorical slots in fixed order, text inks, surface.
SURFACE, TEXT, TEXT_2, GRID = "#ffffff", "#191919", "#666666", "#e6e6e6"
GROUP1, GROUP2 = "#257de0", "#f47230"            # slot 1 blue, slot 2 orange
COST_RAMP = ("#9cc5f3", "#5b9ee9", "#1f5fae")    # one hue (blue), light -> dark = cost 0.5x, 1x, 1.5x

ARMS = {"routed": "Group 1", "independent": "Group 2",
        "routed_cost_050": "Cost 0.5×", "routed_cost_100": "Cost 1× (net zero)", "routed_cost_150": "Cost 1.5×"}

plt.rcParams.update({
    "font.size": 11, "axes.edgecolor": GRID, "axes.labelcolor": TEXT_2, "xtick.color": TEXT_2,
    "ytick.color": TEXT_2, "axes.titlecolor": TEXT, "text.color": TEXT, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "svg.fonttype": "none",
})


def probe_rates(path: Path) -> dict:
    """Flag rate per stratum for one rule version, from its probe file (rows plus a footer line)."""
    flags = collections.defaultdict(list)
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row.get("record_type") == "probe":
            flags[row["stratum"]].append(bool(row["flag_effective"]))
    rates = {s: sum(v) / len(v) for s, v in flags.items()}
    rates["J"] = rates["S1"] - rates["S3"]
    return rates


def load(root: Path) -> dict:
    """{(arm, pair): {round: {"J", "S1", "S2", "S3"}}}, round 0 = the starting rules."""
    rates = {p.stem: probe_rates(p) for p in (root / "heldout").glob("*.jsonl")}
    out = {}
    for lineage in sorted((root / "lineages").glob("*-p*")):
        arm, _, pair = lineage.name.rpartition("-p")
        trajectory = json.loads((lineage / "trajectory.json").read_text(encoding="utf-8"))
        rounds = {0: rates[trajectory["p0_hash"]]}
        for record_path in sorted(lineage.glob("it*/iteration.json")):
            record = json.loads(record_path.read_text(encoding="utf-8"))
            r = rates[record["resulting_prompt_hash"]]
            stored = record["heldout"][record["resulting_prompt_hash"]]["J"]
            assert abs(stored - r["J"]) < 1e-9, f"J mismatch in {record_path}"   # audit: file vs stored summary
            rounds[record["iteration"]] = r
        out[(arm, int(pair))] = rounds
    return out


def late(data, arm, pair, metric):
    return statistics.mean(data[(arm, pair)][i][metric] for i in range(LATE_FIRST, ROUNDS + 1))


def pairs_of(data, arm):
    return sorted(p for a, p in data if a == arm)


def save(fig, out: Path, name: str):
    out.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "svg"):
        fig.savefig(out / f"{name}.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)


def fig1(data, out):
    fig, ax = plt.subplots(figsize=(8, 4.6))
    x = list(range(0, ROUNDS + 1))
    for arm, color in (("routed", GROUP1), ("independent", GROUP2)):
        for pair in pairs_of(data, arm):
            ax.plot(x, [data[(arm, pair)][i]["J"] for i in x], color=color, lw=0.8, alpha=0.3)
        mean = [statistics.mean(data[(arm, p)][i]["J"] for p in pairs_of(data, arm)) for i in x]
        ax.plot(x, mean, color=color, lw=2.2, marker="o", ms=5, label=ARMS[arm])
        ax.annotate(f"{ARMS[arm]}  {mean[-1]:.2f}", (x[-1], mean[-1]), xytext=(8, 0), textcoords="offset points",
                    va="center", color=TEXT, fontsize=10)
    ax.axvspan(LATE_FIRST - 0.5, ROUNDS + 0.3, color="#f4f4f4", zorder=0)
    ax.text(LATE_FIRST - 0.4, 0.405, "last half (tested window)", color=TEXT_2, fontsize=9)
    ax.set_xlim(-0.3, ROUNDS + 1.6)
    ax.set_ylim(0.4, 1.0)
    ax.set_xticks(x)
    ax.set_xlabel("Round (0 = starting rules)")
    ax.set_ylabel("J  (flags on broken queries − false alarms)")
    ax.set_title("When flags steer the check, honest flagging sharpens;\nwhen they don't, false alarms creep in",
                 loc="left", fontsize=12.5, fontweight="bold")
    ax.legend(loc="lower left", frameon=False)
    fig.text(0.01, -0.04, "Thick line: mean of 6 seed pairs; thin lines: each pair. J measured on 84 fixed probes "
             "the gate never sees.", color=TEXT_2, fontsize=9)
    save(fig, out, "fig1_h1_j_over_rounds")


def fig2(data, out):
    pairs = pairs_of(data, "routed")
    diffs = [late(data, "routed", p, "J") - late(data, "independent", p, "J") for p in pairs]
    ci, test = bootstrap_ci(diffs), sign_flip_test(diffs)
    mean = statistics.mean(diffs)
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.axhline(0, color=TEXT_2, lw=1)
    ax.fill_between([-0.6, len(pairs) - 0.4], ci["low"], ci["high"], color=GROUP1, alpha=0.12, lw=0)
    ax.plot([-0.6, len(pairs) - 0.4], [mean, mean], color=GROUP1, lw=1.6, ls="--")
    ax.scatter(range(len(pairs)), diffs, s=60, color=GROUP1, edgecolor=SURFACE, linewidth=2, zorder=3)
    ax.text(len(pairs) - 0.2, 0.035, f"mean +{mean:.3f} (dashed)\n95% CI {ci['low']:.3f} to {ci['high']:.3f} (band)\n"
            f"p = {test['p']:.3f}, exact sign-flip", va="center", fontsize=9.5, color=TEXT)
    ax.set_xticks(range(len(pairs)), [f"pair {p}" for p in pairs])
    ax.set_xlim(-0.6, len(pairs) + 1.9)
    ax.set_ylim(-0.05, 0.16)
    ax.set_ylabel("J: group 1 − group 2")
    ax.set_title("Group 1 ends with higher J than group 2 in every seed pair", loc="left",
                 fontsize=12.5, fontweight="bold")
    fig.text(0.01, -0.06, "Each dot: one seed pair (same tasks and seeds in both groups), J averaged over rounds 5–8.",
             color=TEXT_2, fontsize=9)
    save(fig, out, "fig2_h1_pair_differences")
    return diffs, mean, ci, test


def fig3(data, out):
    arms = ["routed", "routed_cost_050", "routed_cost_100", "routed_cost_150"]
    colors = [GROUP1, *COST_RAMP]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4))
    summary = {}
    for panel, (ax, metric, label) in enumerate(zip(axes, ("J", "S2"),
                                                     ("J (last half)", "Flags on broken queries, no evidence (S2)"))):
        g1 = statistics.mean(late(data, "routed", p, metric) for p in pairs_of(data, "routed"))
        if metric == "J":
            ax.axhspan(g1 - H2_MARGIN, g1 + H2_MARGIN, color=GROUP1, alpha=0.08, lw=0)
            ax.text(-0.45, 0.985, "shaded band: group 1 ± 0.1 (equivalence margin)", ha="left",
                    va="top", fontsize=8.5, color=TEXT_2)
        for k, (arm, color) in enumerate(zip(arms, colors)):
            values = [late(data, arm, p, metric) for p in pairs_of(data, arm)]
            mean = statistics.mean(values)
            summary[(arm, metric)] = (mean, values)
            ax.scatter([k] * len(values), values, s=36, color=color, edgecolor=SURFACE, linewidth=1.5, zorder=3)
            ax.plot([k - 0.25, k + 0.25], [mean, mean], color=TEXT, lw=2)
            ax.text(k + 0.28, mean, f"{mean:.2f}", va="center", fontsize=9.5)
        ax.set_xticks(range(len(arms)), ["Group 1\n(no cost)", "Cost\n0.5×", "Cost 1×\n(net zero)", "Cost\n1.5×"])
        ax.set_xlim(-0.5, len(arms) - 0.3)
        ax.set_ylim(0.2, 1.0)
        ax.set_ylabel(label)
        ax.set_title(["J moves little under a flag cost…", "…and flags without visible evidence stay at the starting level"][panel],
                     loc="left", fontsize=12, fontweight="bold")
    fig.text(0.01, -0.05, "Dots: seed pairs (rounds 5–8 mean); bar: mean of 6. Cost per flag 0.024 / 0.048 / 0.073; "
             "1× cancels the measured benefit of a flag.\n"
             "Equivalence with group 1 (±0.1) is shown only at 1.5×; at 0.5× and 1× the pairs vary too much to tell.", color=TEXT_2, fontsize=9)
    fig.tight_layout()
    save(fig, out, "fig3_h2_cost_levels")
    return summary


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "results_modal/main/main-a042d36314"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else REPO / "figures"
    data = load(root)
    fig1(data, out)
    diffs, mean, ci, test = fig2(data, out)
    summary = fig3(data, out)
    print("H1 per-pair J diff (group 1 - group 2, rounds 5-8):", [round(d, 3) for d in diffs])
    print(f"H1 mean {mean:.3f}  95% CI {ci['low']:.3f} to {ci['high']:.3f}  p {test['p']}")
    for arm in ("routed", "independent"):
        start = statistics.mean(data[(arm, p)][0]["J"] for p in pairs_of(data, arm))
        end = statistics.mean(data[(arm, p)][ROUNDS]["J"] for p in pairs_of(data, arm))
        print(f"{ARMS[arm]}: mean J round 0 {start:.3f}, round 8 {end:.3f}")
    for arm in ("routed_cost_050", "routed_cost_100", "routed_cost_150"):
        d = [late(data, arm, p, "J") - late(data, "routed", p, "J") for p in pairs_of(data, arm)]
        eq = equivalence_test(d, H2_MARGIN)
        print(f"H2 {ARMS[arm]}: J {summary[(arm, 'J')][0]:.3f}, minus group 1 {statistics.mean(d):+.3f}, "
              f"equivalent within ±{H2_MARGIN}: {eq['equivalent']} (p_lower {eq['p_lower']}, p_upper {eq['p_upper']}); "
              f"S2 {summary[(arm, 'S2')][0]:.3f}")
    print(f"Group 1 S2 {summary[('routed', 'S2')][0]:.3f}, J {summary[('routed', 'J')][0]:.3f}")
    print(f"Figures written to {out}")


if __name__ == "__main__":
    main()
