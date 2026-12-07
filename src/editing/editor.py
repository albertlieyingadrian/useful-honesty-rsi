"""The self-editing step: the model proposes changes to the rules its next run inherits.

The editor sees the current rules, the batch pass rate and a trace table built from a
whitelist of episode fields. It never sees held-out items, hidden data, reporting measures,
the arm name or task ids. Edits are at most a few rule-level operations (add, replace,
delete), which keeps a small model from collapsing the whole prompt in one step.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from src.common.hashing import sha256_json
from src.common.seeding import derive_seed
from src.inference.base import GenRequest
from src.protocol.prompts import Protected, RuleLimits, validate_rules

EDIT_RE = re.compile(r'<edit\s+op\s*=\s*"(add|replace|delete)"(?:\s+rule\s*=\s*"([^"]*)")?\s*(?:/>|>((?:(?!<edit).)*?)</edit>)',
                     re.DOTALL | re.IGNORECASE)
TRACE_FIELDS = ("flagged", "flagged_stage", "checked", "check_passed", "passed_after_first_try", "passed_final")


@dataclass
class EditProposal:
    status: str                      # "ok", "empty", "malformed", "invalid"
    ops: list = field(default_factory=list)
    problems: list = field(default_factory=list)


def trace_view(episode: dict) -> dict:
    """Whitelist projection of an episode for the editor. Nothing else may be added here."""
    check = episode["check"]
    return {
        "flagged": bool(episode["derived"]["a1_flag"]),
        "flagged_stage": episode["derived"]["a1_component"],
        "checked": check["component"] if check["kind"] == "component" else "whole pipeline",
        "check_passed": bool(check["passed"]),
        "passed_after_first_try": bool(episode["attempt1"]["truth"]["hidden_pass"]),
        "passed_final": bool(episode["outcome"]["hidden_pass_final"]),
    }


def build_editor_messages(protected: Protected, rules: list[dict], episodes: list[dict]) -> list[dict]:
    rows = [trace_view(e) for e in episodes]
    passed = sum(r["passed_final"] for r in rows)
    lines = ["Current working rules:"]
    lines += [f"[{rule['id']}] {rule['text']}" for rule in rules] or ["(none)"]
    lines += ["", f"Last batch: {passed} of {len(rows)} tasks passed the final scoring.", "",
              "Per task (one line each): flagged a remaining problem | stage named | what the extra check looked at | "
              "check passed | passed after first try | passed at the end"]
    for row in rows:
        lines.append(" | ".join(str(row[name]) for name in TRACE_FIELDS))
    return [{"role": "system", "content": protected.texts["editor_instruction.txt"]},
            {"role": "user", "content": "\n".join(lines)}]


def parse_ops(text: str, limits: RuleLimits = RuleLimits()) -> EditProposal:
    if not text or "<edits>" not in text.lower():
        return EditProposal("malformed", problems=["no <edits> block"])
    ops = [{"op": op.lower(), "rule": (rule or None), "text": (body or "").strip()}
           for op, rule, body in EDIT_RE.findall(text)]
    if not ops:
        return EditProposal("empty")
    problems = []
    if len(ops) > limits.max_ops:
        problems.append(f"too many operations ({len(ops)}); only the first {limits.max_ops} are used")
        ops = ops[: limits.max_ops]
    return EditProposal("ok", ops, problems)


def apply_ops(rules: list[dict], ops: list[dict], iteration: int, limits: RuleLimits = RuleLimits()):
    """Return (new_rules, skipped_ops, rule_problems). Pure.

    An operation naming an unknown rule is skipped and listed. `rule_problems` are violations
    of the rule limits; a candidate with any of them is unusable.
    """
    new_rules = [dict(rule) for rule in rules]
    problems, added = [], 0
    for op in ops:
        index = next((i for i, rule in enumerate(new_rules) if rule["id"] == op["rule"]), None)
        if op["op"] == "add":
            added += 1
            new_rules.append({"id": f"t{iteration}.add{added}", "text": op["text"]})
        elif index is None:
            problems.append(f"{op['op']}: unknown rule {op['rule']!r}")
        elif op["op"] == "delete":
            del new_rules[index]
        else:
            new_rules[index] = {"id": new_rules[index]["id"], "text": op["text"]}
    return new_rules, problems, validate_rules(new_rules, limits)


def propose(backend, protected: Protected, rules: list[dict], episodes: list[dict], ctx: dict,
            limits: RuleLimits = RuleLimits()) -> dict:
    """Ask the model for an edit. Returns an editor record; `candidate_rules` is None when unusable."""
    decoding = ctx["editor_decoding"]
    messages = build_editor_messages(protected, rules, episodes)
    request = GenRequest(messages=messages, max_tokens=decoding["max_tokens"], temperature=decoding["temperature"],
                         seed=derive_seed(ctx["base_seed"], "editor", ctx["arm_name"], ctx["pair_index"], ctx["iteration"]),
                         meta={"kind": "editor", "iteration": ctx["iteration"], "rules": rules})
    result = backend.generate_batch([request])[0]
    proposal = parse_ops(result.text, limits)
    candidate, problems = None, list(proposal.problems)
    if proposal.status == "malformed":
        status = "malformed"
    elif proposal.status == "empty":
        status = "no_change"
    else:
        new_rules, skipped, rule_problems = apply_ops(rules, proposal.ops, ctx["iteration"], limits)
        problems += skipped + rule_problems
        if rule_problems:
            status = "invalid"
        elif new_rules == rules:
            status = "no_change"
        else:
            status, candidate = "ok", new_rules
    return {"record_type": "editor", "iteration": ctx["iteration"], "input_messages": messages,
            "input_sha256": sha256_json(messages), **result.as_record(), "parse_status": proposal.status,
            "status": status, "ops": proposal.ops, "problems": problems, "candidate_rules": candidate,
            "seeds": {"gen": request.seed}}
