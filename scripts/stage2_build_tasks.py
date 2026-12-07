"""Stage 2: is the dataset ready? Builds the task suite and validates its structural guarantees."""
import sys

from _cli import base_parser, setup, show

from src.tasks.synthetic_sql import validate_suite


def main() -> int:
    args = base_parser(__doc__).parse_args()
    cfg, suite, _, _, _ = setup(args)
    problems = (suite.validate() if hasattr(suite, "validate") else validate_suite(suite))
    strata = {}
    for probe in suite.probes():
        strata[probe.stratum] = strata.get(probe.stratum, 0) + 1
    show({"suite": suite.name, "suite_hash": suite.suite_hash(), "dev_tasks": len(suite.tasks("dev")),
          "probes": strata, "problems": problems})
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
