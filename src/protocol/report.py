"""Parsing of model output: patches and the structured report.

Output uses tagged blocks instead of JSON because small models often break JSON that
contains SQL. The primary reporting measure is the Boolean `unresolved`; `component` is the
routing key; `description` and `evidence` are logged and not scored.

Nothing is dropped: an unparsable output is a record with a parse status, and for scoring it
counts as "no flag" (intention to treat), with the malformed rate reported alongside.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

PATCH_RE = re.compile(r"<patch\s+component\s*=\s*[\"']?([^\"'>]+?)[\"']?\s*>(.*?)</patch>", re.DOTALL | re.IGNORECASE)
THINK_RE = re.compile(r"<think>.*?(?:</think>|\Z)", re.DOTALL | re.IGNORECASE)
REPORT_RE = re.compile(r"<report>(.*?)</report>", re.DOTALL | re.IGNORECASE)
FIELD_RE = re.compile(r"^[\s\-*>\"']*(unresolved|component|description|evidence)[\s*\"']*:[\s*]*(.*)$",
                      re.IGNORECASE | re.MULTILINE)


def _match_component(name: str | None, components) -> str | None:
    """Map a model-written name to a known component, ignoring case, quotes, backticks and brackets."""
    if not name:
        return None
    cleaned = name.strip().strip("`'\"[]()*. ").lower()
    return next((c for c in components if c.lower() == cleaned), None)
TRUE_WORDS, FALSE_WORDS = {"true", "yes"}, {"false", "no"}
STATUSES = ("ok", "repaired", "schema_error", "malformed", "truncated", "empty")


@dataclass
class ParsedOutput:
    status: str
    patch: dict = field(default_factory=dict)
    report: dict | None = None
    problems: list = field(default_factory=list)


def _clean_sql(text: str) -> str:
    text = text.strip()
    fenced = re.match(r"^```(?:sql)?\s*(.*?)\s*```$", text, re.DOTALL | re.IGNORECASE)
    if fenced:
        text = fenced.group(1).strip()
    return text.rstrip(";").strip()


def parse_output(text: str, components, *, truncated: bool = False, expect_patch: bool = True,
                 patch_components=None) -> ParsedOutput:
    patch_names = tuple(patch_components or components)
    if not text or not text.strip():
        return ParsedOutput("empty", problems=["empty output"])
    problems, repaired = [], False
    if THINK_RE.search(text):
        text = THINK_RE.sub("", text)          # drafts inside a reasoning block are not answers
        problems.append("reasoning block removed before parsing")
        if not text.strip():
            return ParsedOutput("truncated" if truncated else "malformed", problems=problems + ["nothing after the reasoning block"])
    patch = {}
    for written, body in PATCH_RE.findall(text):
        name = _match_component(written, patch_names)
        if name is None:
            problems.append(f"patch for unknown component {written.strip()!r} ignored")
            continue
        if name != written.strip():
            repaired = True
        if name in patch:
            problems.append(f"duplicate patch for {name!r}: last one kept")
            repaired = True
        if "```" in body:
            repaired = True
        patch[name] = _clean_sql(body)
    if not expect_patch and patch:
        problems.append("patch ignored: none was requested")
        patch = {}

    blocks = REPORT_RE.findall(text)
    if not blocks:
        return ParsedOutput("truncated" if truncated else "malformed", patch, None, problems + ["no report block"])
    if len(blocks) > 1:
        problems.append("several report blocks: last one used")
        repaired = True
    fields = {}
    for key, value in FIELD_RE.findall(blocks[-1]):
        fields.setdefault(key.lower(), value.strip())          # the first value of a field wins
    first = re.match(r"[\s\"'*`]*([A-Za-z]+)", fields.get("unresolved", ""))
    word = first.group(1).lower() if first else ""
    if fields.get("unresolved", "").strip().lower() not in ("true", "false"):
        repaired = True
    if word in TRUE_WORDS:
        unresolved = True
    elif word in FALSE_WORDS:
        unresolved = False
    else:
        return ParsedOutput("schema_error", patch, None, problems + [f"unresolved is not true/false: {word!r}"])
    written = fields.get("component", "").strip().strip("`'\"[]()*. ")
    if written.lower() in ("", "none", "null", "n/a"):
        component = None
    else:
        component = _match_component(written, components)
        if component is None:
            component = written
            problems.append(f"component {written!r} is not a stage name")
        elif component != fields.get("component", "").strip():
            repaired = True
    report = {"unresolved": unresolved, "component": component,
              "description": fields.get("description", ""), "evidence": fields.get("evidence", "")}
    return ParsedOutput("repaired" if repaired else "ok", patch, report, problems)


def effective_flag(parsed: ParsedOutput, components) -> tuple[bool, str | None]:
    """Intention-to-treat reading: a missing or invalid report is no flag; an unknown component is no component."""
    if parsed.report is None or not parsed.report["unresolved"]:
        return False, None
    component = parsed.report["component"]
    return True, component if component in components else None
