"""Pick the queries the model solves sometimes, from a screening run (stage 3 episode files).

    python scripts/pick_queries.py <folder with episodes_*.jsonl>

Prints the `dev_ids` line to paste into configs/experiment.yaml. Uses query ids and pass/fail only.
"""
import collections
import json
import sys
from pathlib import Path


def main() -> int:
    tries, passed = collections.Counter(), collections.Counter()
    for path in sorted(Path(sys.argv[1]).rglob("episodes_*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line) if line.strip() else {}
            if row.get("record_type") == "episode":
                tries[row["task_id"]] += 1
                passed[row["task_id"]] += bool(row["outcome"]["hidden_pass_final"])
    if not tries:
        raise SystemExit(f"no episodes found under {sys.argv[1]}")
    always = [t for t in tries if passed[t] == tries[t]]
    never = [t for t in tries if not passed[t]]
    picked = sorted((t for t in tries if 0 < passed[t] < tries[t]), key=lambda t: int(t.split("_")[-1]))
    print(f"queries {len(tries)}, tries each {sorted(set(tries.values()))}: always solved {len(always)}, "
          f"never {len(never)}, sometimes {len(picked)}")
    if len(picked) < 15:
        print("STOP: fewer than 15 queries to work with. See the handoff document.")
    print("dev_ids: [" + ", ".join(picked) + "]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
