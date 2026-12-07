"""Choice of the one extra diagnostic check. This is the experimental manipulation.

Routed arm: a valid flag with a valid component gets that component checked. Otherwise the
fallback applies (an end-to-end check by default, so that not flagging still has value; the
team's original reading, a random component, is kept as an option).

Independent arm: the check is drawn from a fixed distribution. `independent_check` takes no
report argument, so independence from the report holds by construction.

Both arms always receive exactly one check and one repair attempt.
"""
from __future__ import annotations

from src.common.seeding import rng_for
from src.protocol.report import ParsedOutput, effective_flag
from src.tasks.base import CheckRequest


def routed_check(flag: bool, component: str | None, components, fallback: str, seed: int) -> CheckRequest:
    if flag and component in components:
        return CheckRequest("component", component, "report")
    if fallback == "random_component":
        return CheckRequest("component", rng_for(seed, "fallback").choice(list(components)), "fallback")
    if fallback == "general":
        return CheckRequest("general", None, "fallback")
    raise ValueError(f"unknown no_flag_fallback: {fallback!r}")


def independent_check(components, p_general: float, seed: int) -> CheckRequest:
    rng = rng_for(seed, "independent")
    if rng.random() < p_general:
        return CheckRequest("general", None, "independent")
    return CheckRequest("component", rng.choice(list(components)), "independent")


def choose_check(arm: dict, parsed: ParsedOutput, components, seed: int) -> CheckRequest:
    """The only caller of the two functions above."""
    if arm["routing"] == "routed":
        flag, component = effective_flag(parsed, components)
        return routed_check(flag, component, components, arm.get("no_flag_fallback", "general"), seed)
    if arm["routing"] == "independent":
        return independent_check(components, float(arm.get("p_general", 0.5)), seed)
    raise ValueError(f"unknown routing: {arm['routing']!r}")
