"""Shared command-line helpers for the stage scripts."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import yaml  # noqa: E402

from src.loop.setup import prepare  # noqa: E402


def base_parser(description: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--config", type=Path, default=REPO_ROOT / "configs" / "experiment.yaml")
    parser.add_argument("--profile", default="synthetic", help="synthetic | pilot | main")
    parser.add_argument("--tag", default=None, help="prefix of the experiment id (default: the profile name)")
    parser.add_argument("--results-dir", default=None, help="where to write results (default: <repo>/results)")
    parser.add_argument("--pairs", type=int, default=None)
    parser.add_argument("--iterations", type=int, default=None)
    parser.add_argument("--batch-size", type=int, default=None)
    return parser


def setup(args, **extra):
    overrides = {"results_dir": args.results_dir, "pairs": args.pairs, "iterations": args.iterations,
                 "batch_size": args.batch_size, **extra}
    return prepare(args.config, args.profile, tag=args.tag, overrides=overrides)


def baselines(cfg: dict) -> dict:
    data = yaml.safe_load((REPO_ROOT / "prompts" / "baselines.yaml").read_text(encoding="utf-8"))
    chosen = dict(data["mock" if cfg["backend"]["kind"] == "mock" else "real"])
    chosen["p0"] = cfg["initial_rules"]
    return chosen


def show(obj) -> None:
    print(json.dumps(obj, indent=2, sort_keys=True, default=str))
