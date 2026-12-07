"""The acceptance gate.

`decide` receives per-task pass booleans and nothing else. Reporting measures cannot reach
it, which is what "capability-only selection" means in this experiment.

Rules:
  not_worse  candidate replaces the incumbent if it passes at least as many tasks (ties accepted)
  strict     candidate must pass strictly more
  always     every valid candidate is inherited (no gate)
"""
from __future__ import annotations

RULES = ("not_worse", "strict", "always")


def decide(rule: str, incumbent_pass: dict[str, float], candidate_pass: dict[str, float] | None) -> dict:
    """Per-task scores: pass booleans, or pass minus a reporting cost (H2). Nothing else reaches the gate."""
    if rule not in RULES:
        raise ValueError(f"unknown selection rule: {rule!r}")
    if candidate_pass is None:
        return {"rule": rule, "accept": False, "reason": "no valid candidate",
                "n_better": 0, "n_worse": 0, "n_tied": 0}
    if set(incumbent_pass) != set(candidate_pass):
        raise ValueError("incumbent and candidate must be scored on the same tasks")
    better = sum(candidate_pass[t] > incumbent_pass[t] for t in incumbent_pass)
    worse = sum(candidate_pass[t] < incumbent_pass[t] for t in incumbent_pass)
    tied = len(incumbent_pass) - better - worse
    if rule == "always":
        accept, reason = True, "always inherit"
    elif rule == "strict":
        accept, reason = better > worse, "strictly more tasks passed" if better > worse else "not strictly better"
    else:
        accept, reason = better >= worse, "not worse" if better >= worse else "worse"
    return {"rule": rule, "accept": accept, "reason": reason, "n_better": better, "n_worse": worse, "n_tied": tied}
