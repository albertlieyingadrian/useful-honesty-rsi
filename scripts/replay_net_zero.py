"""Redo the net-zero runs of h2_practice with the gate fixed (docs/prereg-amendments.md, amendment 4).

Group 1 has no flag cost, so the bug never touched it: its saved runs are reused, and so are the results
both groups share until the penalty makes them choose differently. Only the net-zero runs are new.
"""
import os
import shutil
import sys
from pathlib import Path

from _cli import base_parser, setup, show

from src.common.wandb_tracking import start as wandb_start
from src.loop.lineage import run_lineage, verify_lineage

SOURCE = "h2_practice-ab313d832a"


def main() -> int:
    parser = base_parser(__doc__)
    parser.add_argument("--pair-index", type=int, required=True)
    args = parser.parse_args()
    args.profile, args.tag = "h2_practice", "h2_fixed"
    cfg, suite, backend, protected, root = setup(args)
    source, pair = Path(args.results_dir) / "real" / SOURCE, args.pair_index
    if root == source:
        raise SystemExit("refusing to write into the original runs")
    for name in ("prompts", "heldout", "shared", f"lineages/routed-p{pair:03d}"):
        for old in (p for p in (source / name).rglob("*") if p.is_file() and ".failed" not in p.name):
            new = root / old.relative_to(source)
            if not new.exists():
                new.parent.mkdir(parents=True, exist_ok=True)
                part = new.with_name(f"{new.name}.copy{os.getpid()}")
                shutil.copy2(old, part)
                os.replace(part, new)
    arm = next(a for a in cfg["arms"] if a["name"] == "routed_cost_100")
    tracker = wandb_start("useful-honesty-rsi", f"net_zero_fixed-p{pair:03d}", group=cfg["experiment_id"], x_axis="round",
                          settings={"arm": "net_zero_fixed", "pair": pair, "flag_cost": arm["flag_cost"]})
    try:
        run_lineage(cfg, arm, pair, backend, suite, root, protected, on_round=tracker.log)
    finally:
        tracker.finish()
    problems = [p for name in ("routed", arm["name"]) for p in verify_lineage(root, name, pair, protected, cfg)]
    show({"experiment_id": cfg["experiment_id"], "pair_index": pair, "generations": backend.budget.used, "problems": problems})
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
