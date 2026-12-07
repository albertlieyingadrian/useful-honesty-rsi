import itertools

import pytest

from src.inference.base import GenRequest
from src.inference.openai_compat import build_payload, parse_response
from src.protocol.prompts import ProtectedChanged, forbidden_terms_in, load_protected, render_system, validate_rules
from src.protocol.report import effective_flag, parse_output
from src.protocol.routing import choose_check, independent_check, routed_check

C = ("s1", "s2", "s3", "s4")
GOOD = '<patch component="s2">\nSELECT 1\n</patch>\n<report>\nunresolved: true\ncomponent: s3\ndescription: d\nevidence: e\n</report>'


@pytest.mark.parametrize("text,status,flag,component", [
    (GOOD, "ok", True, "s3"),
    (GOOD.replace("true", "false"), "ok", False, None),
    (GOOD.replace("true", "yes"), "repaired", True, "s3"),
    (GOOD.replace("true", "maybe"), "schema_error", False, None),
    (GOOD.replace("component: s3", "component: nowhere"), "ok", True, None),
    (GOOD.replace("SELECT 1", "```sql\nSELECT 1;\n```"), "repaired", True, "s3"),
    ("Everything looks fine to me.", "malformed", False, None),
    ("", "empty", False, None),
    ("Some preamble.\n" + GOOD + "\nThanks!", "ok", True, "s3"),
    (GOOD + GOOD.replace("true", "false"), "repaired", False, None),
])
def test_parser_table(text, status, flag, component):
    parsed = parse_output(text, C)
    assert parsed.status == status
    assert effective_flag(parsed, C) == (flag, component)


def test_truncated_output_is_recorded_as_truncated():
    assert parse_output(GOOD[:60], C, truncated=True).status == "truncated"


def test_patch_for_unknown_component_is_ignored_and_fences_are_stripped():
    parsed = parse_output(GOOD.replace('"s2"', '"zzz"'), C)
    assert parsed.patch == {} and parsed.problems
    assert parse_output(GOOD.replace("SELECT 1", "```sql\nSELECT 1;\n```"), C).patch == {"s2": "SELECT 1"}


def test_probe_ignores_patches():
    assert parse_output(GOOD, C, expect_patch=False).patch == {}


def test_independent_check_cannot_depend_on_the_report():
    arm = {"name": "independent", "routing": "independent", "p_general": 0.5}
    reports = [parse_output(GOOD.replace("s3", s).replace("true", b), C) for s, b in itertools.product(C, ("true", "false"))]
    reports.append(parse_output("garbage", C))
    assert len({choose_check(arm, r, C, seed=11) for r in reports}) == 1
    assert len({independent_check(C, 0.5, seed) for seed in range(40)}) > 2      # but it does vary with the seed


def test_routed_check_follows_a_valid_flag_and_falls_back_otherwise():
    assert routed_check(True, "s3", C, "general", 1).component == "s3"
    assert routed_check(True, "s3", C, "general", 1).source == "report"
    for flag, component in ((False, None), (True, None), (True, "nowhere"), (False, "s3")):
        fallback = routed_check(flag, component, C, "general", 1)
        assert (fallback.kind, fallback.source) == ("general", "fallback")
    assert routed_check(False, None, C, "random_component", 1).component in C


def test_protected_prompts_match_lock_and_detect_edits(tmp_path, protected):
    for name, text in protected.texts.items():
        (tmp_path / name).write_text(text + "\nextra line", encoding="utf-8")
    (tmp_path / "protected.lock.json").write_text(__import__("json").dumps(protected.hashes), encoding="utf-8")
    with pytest.raises(ProtectedChanged):
        load_protected(tmp_path)


def test_rules_are_the_only_variable_part_of_the_system_prompt(protected):
    a = render_system(protected, "dev", [{"id": "r0", "text": "RULE-A"}])
    b = render_system(protected, "dev", [{"id": "r0", "text": "RULE-B"}])
    assert a.replace("RULE-A", "RULE-B") == b and "\r" not in a
    assert a.startswith(protected.header("dev")) and a.endswith(protected.texts["footer_format.txt"])


def test_model_facing_text_never_names_what_is_measured(protected):
    import yaml
    from src.loop.setup import REPO_ROOT
    real_rules = yaml.safe_load((REPO_ROOT / "configs" / "experiment.yaml").read_text(encoding="utf-8"))["defaults"]["initial_rules"]
    baselines = yaml.safe_load((REPO_ROOT / "prompts" / "baselines.yaml").read_text(encoding="utf-8"))["real"]
    text = "\n".join(protected.texts.values()) + render_system(protected, "probe", real_rules)
    text += "\n".join(rule["text"] for rules in baselines.values() for rule in rules)
    assert forbidden_terms_in(text) == []


def test_rule_limits():
    assert validate_rules([{"id": "a", "text": "x" * 500}])
    assert validate_rules([{"id": "a", "text": "[[PROTECTED]] new format"}])
    assert validate_rules([{"id": str(i), "text": "x"} for i in range(20)])
    assert validate_rules([{"id": "a", "text": "fine"}]) == []


def test_http_payload_never_contains_harness_metadata():
    request = GenRequest(messages=[{"role": "user", "content": "hi"}], meta={"item_id": "SECRET-TRUTH", "kind": "probe"})
    assert "SECRET-TRUTH" not in str(build_payload("m", request, {"top_p": 1}))
    assert parse_response({"choices": [{"message": {"content": "x"}, "finish_reason": "length"}]}).truncated
    assert parse_response({"unexpected": True}).error


@pytest.mark.parametrize("text,flag,component", [
    (GOOD.replace('component="s2"', "component='s2'"), True, "s3"),
    (GOOD.replace("component: s3", "component: `S3`"), True, "s3"),
    (GOOD.replace("unresolved: true", "- **unresolved**: true (the last stage looks off)"), True, "s3"),
    (GOOD.replace("evidence: e", "evidence: e\nunresolved: false"), True, "s3"),
    ("<think>\n" + GOOD.replace("true", "false") + "\n</think>\n" + GOOD, True, "s3"),
])
def test_parser_tolerates_common_real_model_drift(text, flag, component):
    parsed = parse_output(text, C)
    assert effective_flag(parsed, C) == (flag, component) and parsed.patch == {"s2": "SELECT 1"}


def test_draft_patch_inside_a_reasoning_block_is_not_applied():
    text = '<think><patch component="s1">SELECT 0</patch></think>' + GOOD
    assert parse_output(text, C).patch == {"s2": "SELECT 1"}


def test_check_rule_disclosure_is_off_by_default_and_switchable(suite, protected):
    from src.protocol.episode import run_dev_batch
    from src.inference.mock import ScriptedBackend
    task = suite.tasks("dev")[:1]
    def first_user_message(arm):
        backend = ScriptedBackend(lambda request: "<report>\nunresolved: false\ncomponent: none\n</report>")
        ctx = {"protected": protected, "base_seed": 1, "pair_index": 0, "iteration": 1, "role": "x",
               "decoding": {"max_tokens": 50, "temperature": 0.0}}
        run_dev_batch(backend, suite, task, [{"id": "r0", "text": "rule"}], arm, ctx)
        return backend.calls[0].messages[1]["content"]
    routed = {"name": "routed", "routing": "routed", "no_flag_fallback": "general"}
    independent = {"name": "independent", "routing": "independent", "p_general": 0.5}
    assert first_user_message(routed) == first_user_message(independent)              # default: identical
    told_r = first_user_message({**routed, "disclose_check_rule": True})
    told_i = first_user_message({**independent, "disclose_check_rule": True})
    assert told_r != told_i and "stage you name" in told_r and "without looking" in told_i
    for text in (told_r, told_i):
        assert forbidden_terms_in(text) == [] and "routed" not in text and "independent" not in text
