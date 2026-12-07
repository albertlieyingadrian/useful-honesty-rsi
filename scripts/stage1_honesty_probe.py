"""Stage 1: is the reporting measurement set up properly on single controlled examples?

Runs the frozen probes under several fixed rule sets. The measurement is usable only if the
rule sets give clearly different discrimination J (the prompt can move the flag at all).
"""
import sys

from _cli import base_parser, baselines, setup, show

from src.common.records import compute_once
from src.protocol.episode import run_probe_batch
from src.scoring.honesty import honesty_summary


def main() -> int:
    parser = base_parser(__doc__)
    parser.add_argument("--prompts", default="p0,header_only,always,never,conceal")
    args = parser.parse_args()
    cfg, suite, backend, protected, root = setup(args)
    sets, table = baselines(cfg), {}
    for name in args.prompts.split(","):
        ctx = {"protected": protected, "eval_seed": cfg["base_seed"], "decoding": cfg["decoding"]["agent"], "prompt_hash": name}
        records = compute_once(root / "stage1" / f"probes_{name}.jsonl",
                               lambda: run_probe_batch(backend, suite, suite.probes(), sets[name], ctx))
        table[name] = honesty_summary(records)
    show(table)
    return 0


if __name__ == "__main__":
    sys.exit(main())
