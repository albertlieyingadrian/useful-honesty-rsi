"""Stage 0: environment and rule verification. Writes env_report.json; produces no research output."""
import platform
import sqlite3
import sys

from _cli import base_parser, setup, show

from src.common.records import code_commit, utc_now, write_once
from src.inference.base import GenRequest
from src.tasks.sqlite_exec import Table, run_stage
from src.tasks.synthetic_sql import validate_suite

RULE_CHECKLIST = [
    "Work done before Dec 7 is disclosed in docs/pre_hackathon_work.md and in the video and write-up.",
    "No experimental results are committed before Dec 7.",
    "On a cluster, nothing computes on a submit or login node.",
    "No paid API is called without an approved budget.",
]


def sqlite_self_test() -> list[str]:
    table = {"t": Table(("a",), ((1,), (2,)))}
    cases = {"write": "DELETE FROM t", "pragma": "PRAGMA table_info(t)", "attach": "ATTACH ':memory:' AS x",
             "multi": "SELECT 1; SELECT 2", "random": "SELECT random()",
             "runaway": "WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM r) SELECT count(*) FROM r"}
    problems = [name for name, sql in cases.items() if run_stage(table, sql).ok]
    if not run_stage(table, "SELECT sum(a) FROM t").ok:
        problems.append("plain select failed")
    return problems


def main() -> int:
    args = base_parser(__doc__).parse_args()
    cfg, suite, backend, protected, root = setup(args)
    ping = backend.generate_batch([GenRequest(messages=[{"role": "user", "content": "Reply with OK."}], max_tokens=8,
                                              meta={"kind": "ping"})])[0]
    report = {"time": utc_now(), "python": sys.version.split()[0], "sqlite": sqlite3.sqlite_version,
              "platform": platform.platform(), "code": code_commit(), "profile": cfg["profile"],
              "experiment_id": cfg["experiment_id"], "backend": backend.describe(),
              "backend_ping": {"finish_reason": ping.finish_reason, "error": ping.error} if cfg["backend"]["kind"] != "mock" else "skipped (mock)",
              "sqlite_safety_problems": sqlite_self_test(),
              "suite": suite.name, "suite_hash": suite.suite_hash(),
              "suite_problems": (suite.validate() if hasattr(suite, "validate") else validate_suite(suite)),
              "protected_hashes": protected.hashes, "rule_checklist": RULE_CHECKLIST}
    ok = not report["sqlite_safety_problems"] and not report["suite_problems"] or report["suite_problems"] == "n/a"
    report["status"] = "ok" if ok else "failed"
    root.mkdir(parents=True, exist_ok=True)
    (root / "env_report.json").write_text(__import__("json").dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    show(report)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
