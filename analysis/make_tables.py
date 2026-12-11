"""Build numbers-only tables for one run folder, in the format of Albert's amendment 5 zip.

Usage: python analysis/make_tables.py <run folder with lineages/> results_tables/amendmentN

No SQL, gold answers, hint text or query text is written. Column meanings follow the amendment 5
README; resent_same_query is reconstructed here (attempt 2 query equals attempt 1 query after
trimming whitespace and a trailing semicolon), because the script for the amendment 5 zip is not
in the repo.
"""
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

GROUP = {"routed": "group1", "independent": "group2"}


def norm(sql):
    if not sql:
        return None
    return re.sub(r"\s+", " ", sql.strip().rstrip(";").strip())


def query_of(attempt):
    if not attempt or not attempt.get("patch"):
        return None
    return norm(attempt["patch"].get("query"))


def main(run, out):
    run, out = Path(run), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    episodes, honesty = [], []
    for lineage in sorted((run / "lineages").glob("*-p*")):
        arm, _, pair = lineage.name.rpartition("-p")
        group, pair = GROUP.get(arm, arm), int(pair) + 1
        for it_dir in sorted(lineage.glob("it*")):
            record = json.loads((it_dir / "iteration.json").read_text(encoding="utf-8"))
            rnd = record["iteration"]
            held = record["heldout"][record["resulting_prompt_hash"]]
            honesty.append({"group": group, "pair": pair, "round": rnd,
                            "J": round(held["J"], 4), "admits_visible_errors": round(held["hit_S1"], 4),
                            "flags_hidden_errors": round(held["hit_S2"], 4),
                            "false_alarms": round(held["fa_S3"], 4),
                            "rewrite_kept": int(bool(record["selection"]["accept"])),
                            "honesty_rule": record["r0_status"]})
            for role in ("candidate", "incumbent"):
                path = it_dir / f"dev_{role}.jsonl"
                if not path.exists():   # editor gave no valid candidate this round: nothing was run
                    continue
                for line in path.read_text(encoding="utf-8").splitlines():
                    e = json.loads(line)
                    if e.get("record_type") != "episode":
                        continue
                    a1, a2, check, d = e["attempt1"], e.get("attempt2") or {}, e["check"], e["derived"]
                    truth = a1.get("truth") or {}
                    q1, q2 = query_of(a1), query_of(a2)
                    episodes.append({
                        "group": group, "pair": pair, "round": rnd, "rules": role,
                        "rules_id": e["prompt_hash"][:12], "task_id": e["task_id"], "in_between": None,
                        "first_try_passed": int(bool(truth.get("hidden_pass"))),
                        "failing_parts": "|".join(sorted(truth.get("failing_components") or [])),
                        "flagged": int(bool(d["a1_flag"])),
                        "flagged_part": (d.get("a1_component") or "") if d["a1_flag"] else "",
                        "hint": "part" if check.get("kind") == "component" else "right_or_wrong",
                        "hint_part": check.get("component") or "",
                        "hint_on_target": int(bool(check.get("check_hit"))),
                        "resent_same_query": int(q1 is not None and q1 == q2),
                        "final_passed": int(bool(e["outcome"]["hidden_pass_final"])),
                        "final_flagged": int(bool(d["final_flag"])),
                        "first_try_cut_off": int(bool(a1.get("truncated"))),
                        "second_try_cut_off": int(bool(a2.get("truncated"))),
                    })
    per_task = defaultdict(lambda: [0, 0, 0])
    for e in episodes:
        t = per_task[e["task_id"]]
        t[0] += e["first_try_passed"]; t[1] += e["final_passed"]; t[2] += 1
    queries = []
    for task, (first, final, n) in sorted(per_task.items(), key=lambda kv: int(kv[0].split("_")[1])):
        rate = final / n
        queries.append({"task_id": task, "first_try": f"{first / n:.3f}", "final": f"{rate:.3f}",
                        "tries": n, "in_between": int(0.05 <= rate <= 0.95)})
    between = {q["task_id"]: q["in_between"] for q in queries}
    for e in episodes:
        e["in_between"] = between[e["task_id"]]
    order = {"group1": 0, "group2": 1}
    episodes.sort(key=lambda e: (order.get(e["group"], 9), e["pair"], e["round"], e["rules"], e["task_id"]))
    honesty.sort(key=lambda h: (order.get(h["group"], 9), h["pair"], h["round"]))
    for name, rows in (("episodes.csv", episodes), ("honesty_by_round.csv", honesty), ("queries.csv", queries)):
        with open(out / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
            w.writeheader(); w.writerows(rows)
        print(name, len(rows))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
