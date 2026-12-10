"""Optional live charts on Weights & Biases (W&B). Off unless EXPERIMENT_WANDB=1.

    from wandb_tracking import start                  # adjust the import to where this file lives
    tracker = start("my-experiment", "group1-pair0", group="dec10", settings={"rounds": 8})
    tracker.log(round=1, score=0.78)
    tracker.finish()

Turn it on:  EXPERIMENT_WANDB=1 WANDB_API_KEY=... python run.py    (the key belongs in .env, never in code)
No account:  add WANDB_MODE=offline

Three promises:
  - Off means off: `wandb` is not imported and nothing is sent.
  - It never breaks a run: any W&B problem prints one warning and turns tracking off.
  - Only numbers are logged. Prompts, answers, data rows and console output are never sent.
"""
from __future__ import annotations

import hashlib
import math
import numbers
import os
import re
import sys
from pathlib import Path

_SECRET = re.compile(r"key|token|secret|password|credential", re.IGNORECASE)


def wanted() -> bool:
    return os.environ.get("EXPERIMENT_WANDB", "").strip().lower() in ("1", "true", "yes", "on")


def _numbers(values: dict) -> dict:
    """Keep finite numbers only. Text is dropped, so private data can't leak through a metric."""
    out = {}
    for name, value in values.items():
        if isinstance(value, bool):
            out[name] = int(value)
        elif isinstance(value, numbers.Real) and math.isfinite(value):
            out[name] = value
    return out


def _safe_settings(values: dict) -> dict:
    """Run settings: numbers and short labels, never anything named like a secret."""
    return {name: value for name, value in values.items() if not _SECRET.search(name)
            and (isinstance(value, (bool, int, float)) or (isinstance(value, str) and len(value) <= 80))}


def _has_login() -> bool:
    if os.environ.get("WANDB_API_KEY") or os.environ.get("WANDB_MODE") in ("offline", "disabled"):
        return True
    try:  # checked here because wandb would otherwise stop and ask for a key
        saved = (Path.home() / ".netrc").read_text(encoding="utf-8")
        return "api.wandb.ai" in saved or "api.forge.coreweave.com" in saved   # W&B moved to CoreWeave Forge
    except OSError:
        return False


class Tracker:
    """Sends numbers to one W&B run, or does nothing."""

    def __init__(self, run=None):
        self._run = run

    @property
    def on(self) -> bool:
        return self._run is not None

    def _off(self, doing: str, error: Exception) -> None:
        self._run = None
        print(f"[wandb] tracking off: {doing} failed ({type(error).__name__}). The experiment continues.", file=sys.stderr)

    def log(self, **values) -> None:
        values = _numbers(values)
        if self.on and values:
            try:
                self._run.log(values)
            except Exception as error:
                self._off("logging", error)

    def finish(self) -> None:
        if self.on:
            try:
                self._run.finish()
            except Exception as error:
                self._off("finishing", error)
            self._run = None


def start(project: str, name: str, group: str | None = None, settings: dict | None = None,
          x_axis: str | None = None) -> Tracker:
    """Start tracking, or return a Tracker that does nothing. Same project, group and name = same W&B run,
    so a resumed experiment continues its chart."""
    if not wanted():
        return Tracker()
    if not _has_login():
        print("[wandb] tracking off: no WANDB_API_KEY. Get one at https://wandb.ai/authorize and put it in .env.",
              file=sys.stderr)
        return Tracker()
    tracker = Tracker()
    try:
        import wandb
        run_id = hashlib.sha256(f"{project}/{group}/{name}".encode()).hexdigest()[:16]
        run = wandb.init(project=project, name=name, group=group, id=run_id, resume="allow",
                         config=_safe_settings(settings or {}),
                         settings=wandb.Settings(console="off", disable_git=True, disable_code=True, init_timeout=60,
                                                  x_disable_meta=True))
        if x_axis:
            run.define_metric(x_axis)
            run.define_metric("*", step_metric=x_axis)
        tracker = Tracker(run)
    except Exception as error:
        tracker._off("starting", error)
    return tracker
