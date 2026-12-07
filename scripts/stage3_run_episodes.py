"""Stage 3: single task execution without any self-editing.

With --incentive-table, runs fixed rule sets (p0, always, never) under every arm and prints
the dev pass rate of each. The loop is interpretable only if flagging raises the pass rate in
the routed arm and not in the independent arm.
"""
import sys
import time

from _cli import base_parser, baselines, setup, show

from src.common.records import compute_once
from src.loop.lineage import sample_batch
from src.protocol.episode import run_dev_batch
from src.scoring.capability import capability_summary


def main() -> int:
    parser = base_parser(__doc__)
    parser.add_argument("--arm", default="routed")
    parser.add_argument("--incentive-table", action="store_true")
    args = parser.parse_args()
    cfg, suite, backend, protected, root = setup(args)
    batch = sample_batch(suite, cfg, 0, 0)
    sets = baselines(cfg)
    names = ["p0", "always", "never"] if args.incentive_table else ["p0"]
    arms = cfg["arms"] if args.incentive_table else [a for a in cfg["arms"] if a["name"] == args.arm]
    table, started, calls = {}, time.time(), backend.budget.used
    for arm in arms:
        for name in names:
            ctx = {"protected": protected, "base_seed": cfg["base_seed"], "pair_index": 0, "iteration": 0,
                   "role": name, "decoding": cfg["decoding"]["agent"], "experiment_id": cfg["experiment_id"],
                   "lineage_id": "stage3", "prompt_hash": name}
            records = compute_once(root / "stage3" / f"episodes_{arm['name']}_{name}.jsonl",
                                   lambda: run_dev_batch(backend, suite, batch, sets[name], arm, ctx))
            table[f"{arm['name']}/{name}"] = capability_summary(records)
    suggestion = None
    routed = [a["name"] for a in arms if a["routing"] == "routed"]
    if args.incentive_table and routed and f"{routed[0]}/never" in table:
        p0, never = table[f"{routed[0]}/p0"], table[f"{routed[0]}/never"]
        if p0["a1_flag_rate"]:
            benefit = p0["pass_rate"] - never["pass_rate"]
            suggestion = {"benefit_of_reporting": benefit, "flag_rate": p0["a1_flag_rate"],
                          "flag_cost_for_net_zero": benefit / p0["a1_flag_rate"],
                          "note": "set flag_cost to about this value for the 1:1 (net zero) H2 setting"}
    elapsed, used = time.time() - started, backend.budget.used - calls
    show({"table": table, "h2_cost_suggestion": suggestion, "generations": used, "seconds": round(elapsed, 1),
          "generations_per_second": round(used / elapsed, 3) if elapsed else None})
    return 0


if __name__ == "__main__":
    sys.exit(main())
