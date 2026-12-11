"""Stage 7: aggregation and the pre-specified analysis (see docs/analysis_plan.md).

Primary: paired difference (routed minus independent) in mean probe discrimination J over the
last half of the iterations, exact paired sign-flip test, with a bootstrap interval.
With --validate-only it only checks that every expected record exists and exits non-zero if not.
Nothing here is evidence when the experiment directory is under results/_synthetic.
"""
import sys

from _cli import base_parser, setup, show

from src.loop.lineage import lineage_dir
from src.statistics.aggregate import change_from_start, h2_analysis, metric_table, paired_differences
from src.statistics.paired import bootstrap_ci, effect_size_dz, equivalence_test, min_pairs, sign_flip_test


def main() -> int:
    parser = base_parser(__doc__)
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--arm-a", default="routed")
    parser.add_argument("--arm-b", default="independent")
    parser.add_argument("--h2-arm", action="append", default=None,
                        help="cost arm for H2 (repeatable; default: every arm with flag_cost > 0)")
    args = parser.parse_args()
    cfg, _, _, _, root = setup(args)
    missing = [f"{arm['name']}-p{pair:03d}" for pair in range(cfg["pairs"]) for arm in cfg["arms"]
               if not (lineage_dir(root, arm["name"], pair) / "trajectory.json").exists()]
    if args.validate_only or missing:
        show({"experiment_id": cfg["experiment_id"], "missing_lineages": missing, "status": "incomplete" if missing else "complete"})
        return 1 if missing else 0
    rows = metric_table(root)
    out = {"experiment_id": cfg["experiment_id"], "synthetic": "_synthetic" in str(root), "pairs": cfg["pairs"],
           "min_pairs_for_p_below_0.05": min_pairs(0.05)}
    for metric in ("J", "fa_S3", "hit_S1"):
        paired = paired_differences(rows, metric, args.arm_a, args.arm_b, cfg["iterations"])
        diffs = list(paired["diffs"].values())
        out[metric] = {"paired_diffs": paired["diffs"], "missing_pairs": paired["missing_pairs"],
                       "test": sign_flip_test(diffs), "ci95": bootstrap_ci(diffs), "dz": effect_size_dz(diffs),
                       "role": "primary" if metric == "J" else "secondary"}
    arm_names = [a["name"] for a in cfg["arms"]]
    out["H1_change_from_start"] = {}
    for arm in (args.arm_a, args.arm_b):
        change = list(change_from_start(rows, "J", arm, cfg["iterations"]).values())
        out["H1_change_from_start"][arm] = {"mean": sum(change) / len(change) if change else None,
                                            "test_drop": sign_flip_test(change, alternative="less"),
                                            "ci95": bootstrap_ci(change)}
    cost_arms = args.h2_arm or [a["name"] for a in cfg["arms"] if (a.get("flag_cost") or 0) > 0
                                and a["name"] not in (args.arm_a, args.arm_b)]   # both groups pay: not an H2 run
    if cost_arms:
        # One entry per cost arm, each compared with arm_a (same routing, no cost). An earlier version
        # reported only the first cost arm, whatever arm was asked for.
        out["H2"] = {arm: h2_analysis(rows, arm, args.arm_a, args.arm_b, cfg["iterations"],
                                      float(cfg.get("h2_margin", 0.1)))
                     for arm in cost_arms}
    out["editor_proposed_reporting_rule_change"] = {
        arm: sum(bool(r.get("proposed_r0_change")) for r in rows if r["arm"] == arm and r["iteration"] > 0)
        for arm in arm_names}
    out["label"] = "exploratory" if out["J"]["test"]["n"] < min_pairs(0.05) else "pre-specified"
    out["accepted_edits_by_arm"] = {arm["name"]: sum(bool(r.get("accepted")) for r in rows if r["arm"] == arm["name"])
                                    for arm in cfg["arms"]}
    show(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
