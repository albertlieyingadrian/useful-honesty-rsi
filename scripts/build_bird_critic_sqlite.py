"""Merge the BIRD-CRITIC SQLite release into one file (step 1 of the BIRD team's instructions).

Inputs:
  --tasks   Hugging Face task file (birdsql/bird-critic-1.0-sqlite, sqlite-00000-of-00001.jsonl)
  --schema  baseline/data/sqlite_schema.jsonl from the BIRD-CRITIC-1 repository
  --sol     sqlite_sol.jsonl from the gold-answer package sent by the BIRD team (sol_sql, test_cases)
Output:
  --out     one JSONL record per task with all fields; task fields win over schema fields,
            and gold fields are added last.

The output contains gold answers. It must stay private: never commit it or share it publicly.
"""
import argparse
import json
from collections import Counter


def load(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    for name in ("tasks", "schema", "sol", "out"):
        parser.add_argument(f"--{name}", required=True)
    args = parser.parse_args()

    tasks, schema, sol = load(args.tasks), load(args.schema), load(args.sol)
    schema_by_id = {row["instance_id"]: row for row in schema}
    sol_by_id = {row["instance_id"]: row for row in sol}
    merged, missing_schema, missing_sol = [], 0, 0
    for task in tasks:
        iid = task["instance_id"]
        missing_schema += iid not in schema_by_id
        missing_sol += iid not in sol_by_id
        merged.append({**schema_by_id.get(iid, {}), **task, **sol_by_id.get(iid, {})})
    with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
        for row in merged:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"tasks={len(tasks)} schema={len(schema)} sol={len(sol)} merged={len(merged)} "
          f"missing_schema={missing_schema} missing_sol={missing_sol}")
    print("databases:", dict(Counter(row.get("selected_database", row.get("db_id")) for row in merged)))
    print("fields:", sorted(merged[0].keys()))


if __name__ == "__main__":
    main()
