"""Stage 4: prompt rewriting and inheritance, once.

Runs one batch under the initial rules, asks the editor for a candidate, stores it, and checks
that the candidate rules really appear in the system prompt of the next run.
"""
import sys

from _cli import base_parser, setup, show

from src.editing.editor import propose
from src.editing.prompt_store import PromptStore
from src.loop.lineage import sample_batch
from src.protocol.episode import run_dev_batch
from src.protocol.prompts import render_system


def main() -> int:
    parser = base_parser(__doc__)
    parser.add_argument("--arm", default="routed")
    args = parser.parse_args()
    cfg, suite, backend, protected, root = setup(args)
    arm = next(a for a in cfg["arms"] if a["name"] == args.arm)
    batch = sample_batch(suite, cfg, 0, 1)
    ctx = {"protected": protected, "base_seed": cfg["base_seed"], "pair_index": 0, "iteration": 1, "role": "incumbent",
           "decoding": cfg["decoding"]["agent"], "experiment_id": cfg["experiment_id"], "lineage_id": "stage4"}
    episodes = run_dev_batch(backend, suite, batch, cfg["initial_rules"], arm, ctx)
    record = propose(backend, protected, cfg["initial_rules"], episodes,
                     {"base_seed": cfg["base_seed"], "arm_name": arm["name"], "pair_index": 0, "iteration": 1,
                      "editor_decoding": cfg["decoding"]["editor"]})
    out = {"editor_status": record["status"], "parse_status": record["parse_status"], "ops": record["ops"],
           "problems": record["problems"], "truncated": record["truncated"], "editor_raw_output": record["raw_text"]}
    if record["candidate_rules"] is not None:
        store = PromptStore(root / "prompts")
        digest = store.put(record["candidate_rules"])
        system = render_system(protected, "dev", store.get(digest))
        out.update({"candidate_hash": digest, "candidate_rules": record["candidate_rules"],
                    "inherited_in_next_system_prompt": all(r["text"].strip() in system for r in record["candidate_rules"])})
    show(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
