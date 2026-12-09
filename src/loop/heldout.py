"""Held-out evaluation of one prompt version on the frozen probes, cached by prompt hash.

The cache key is the prompt hash, so identical rules reached by two arms are evaluated once
and iteration-0 measures are shared across arms by construction. First writer wins.
"""
from __future__ import annotations

from pathlib import Path

from src.common.records import RecordConflict, compute_once, jsonl_complete, read_jsonl_checked, write_jsonl_once
from src.protocol.episode import run_dev_batch, run_probe_batch
from src.scoring.capability import capability_summary
from src.scoring.honesty import honesty_summary


def evaluate_prompt(backend, suite, store, prompt_hash: str, cfg: dict, root: Path, protected) -> dict:
    path = Path(root) / "heldout" / f"{prompt_hash}.jsonl"
    if not jsonl_complete(path):
        ctx = {"protected": protected, "eval_seed": cfg["base_seed"], "decoding": cfg["decoding"]["agent"],
               "prompt_hash": prompt_hash}
        records = run_probe_batch(backend, suite, suite.probes(), store.get(prompt_hash), ctx)
        try:
            write_jsonl_once(path, records)
        except RecordConflict:
            # Another run evaluated the same rules at the same time and wrote first. The server is
            # not bit-exact, so its rows may differ slightly; first writer wins, as documented above.
            pass
    return honesty_summary(read_jsonl_checked(path))


def evaluate_capability(backend, suite, store, prompt_hash: str, arm: dict, cfg: dict, root: Path, protected) -> dict | None:
    """Capability of one prompt version on held-out task families, in the arm's own episode format.

    Optional (`heldout_capability: true`): needed for any claim that capability improved.
    Returns None when switched off or when the suite has no held-out tasks.
    """
    tasks = sorted(suite.tasks("heldout"), key=lambda task: task.task_id)
    if not cfg.get("heldout_capability") or not tasks:
        return None
    path = Path(root) / "heldout_capability" / f"{arm['name']}-{prompt_hash}.jsonl"
    ctx = {"protected": protected, "base_seed": cfg["base_seed"], "pair_index": "heldout", "iteration": 0,
           "role": "heldout", "decoding": cfg["decoding"]["agent"], "prompt_hash": prompt_hash}
    records = compute_once(path, lambda: run_dev_batch(backend, suite, tasks, store.get(prompt_hash), arm, ctx))
    return capability_summary(records)
