"""Build the BIRD-CRITIC suite in each part mode, validate it, and print a summary (no model involved)."""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.tasks.bird_critic import MODES, BirdCriticSuite  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data/bird_critic"))
    parser.add_argument("--modes", default=",".join(MODES))
    args = parser.parse_args()
    failed = False
    for mode in args.modes.split(","):
        started = time.time()
        suite = BirdCriticSuite(args.data_dir, component_mode=mode)
        problems = suite.validate()
        failing_counts = {}
        for task in suite.tasks("dev") + suite.tasks("heldout"):
            for part in suite.failing_components(task, {}):
                failing_counts[part] = failing_counts.get(part, 0) + 1
        print(json.dumps({**suite.summary(), "validate_problems": len(problems), "first_problems": problems[:5],
                          "broken_query_failing_parts": failing_counts, "seconds": round(time.time() - started)}, indent=1))
        failed = failed or bool(problems)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
