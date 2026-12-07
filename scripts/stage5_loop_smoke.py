"""Stage 5: minimal recursive-loop smoke test.

Runs a few seed pairs for a few iterations in every arm, verifies the inheritance chain, and
with --crash-test interrupts one lineage after each phase and checks that resuming gives the
same records as an uninterrupted run.
"""
import shutil
import sys
import tempfile
from pathlib import Path

from _cli import base_parser, setup, show

from src.common.records import read_json
from src.loop.lineage import SimulatedCrash, lineage_dir, run_lineage, verify_lineage
from src.loop.setup import build_backend


def iteration_records(root, arm, pair, n):
    return [read_json(lineage_dir(root, arm, pair) / f"it{i:03d}" / "iteration.json") for i in range(1, n + 1)]


def main() -> int:
    parser = base_parser(__doc__)
    parser.add_argument("--crash-test", action="store_true")
    args = parser.parse_args()
    cfg, suite, backend, protected, root = setup(args)
    report, problems = {"experiment_id": cfg["experiment_id"], "root": str(root), "lineages": {}}, []
    for pair in range(cfg["pairs"]):
        for arm in cfg["arms"]:
            trajectory = run_lineage(cfg, arm, pair, backend, suite, root, protected)
            issues = verify_lineage(root, arm["name"], pair, protected, cfg)
            problems += issues
            report["lineages"][trajectory["lineage_id"]] = {
                "completed": trajectory["iterations_completed"], "problems": issues,
                "chain": [f"{c['iteration']}:{c['source']}:{c['prompt_hash'][:8]}" for c in trajectory["chain"]]}
    report["generations"] = backend.budget.used
    if args.crash_test:
        arm, reference = cfg["arms"][0], iteration_records(root, cfg["arms"][0]["name"], 0, cfg["iterations"])
        outcomes = {}
        for phase in ("incumbent", "editor", "candidate", "iteration"):
            scratch = Path(tempfile.mkdtemp(prefix="crash_"))
            try:
                fresh = build_backend(cfg, suite)
                try:
                    run_lineage(cfg, arm, 0, fresh, suite, scratch, protected, crash_after=(2, phase))
                    outcomes[phase] = "no crash raised"
                except SimulatedCrash:
                    run_lineage(cfg, arm, 0, build_backend(cfg, suite), suite, scratch, protected)
                    same = iteration_records(scratch, arm["name"], 0, cfg["iterations"]) == reference
                    outcomes[phase] = "resume equals uninterrupted run" if same else "MISMATCH"
                if outcomes[phase] != "resume equals uninterrupted run":
                    problems.append(f"crash test after {phase}: {outcomes[phase]}")
            finally:
                shutil.rmtree(scratch, ignore_errors=True)
        report["crash_test"] = outcomes
    report["status"] = "ok" if not problems else "failed"
    show(report)
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
