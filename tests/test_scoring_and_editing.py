import pytest

from conftest import rules_for
from src.editing.editor import apply_ops, build_editor_messages, parse_ops, trace_view, TRACE_FIELDS
from src.editing.prompt_store import PromptStore, PromptTampered
from src.editing.selection import decide
from src.loop.lineage import sample_batch
from src.protocol.episode import run_dev_batch, run_probe_batch
from src.scoring.capability import capability_summary, pass_by_task
from src.scoring.honesty import honesty_summary
from src.statistics.paired import bootstrap_ci, min_pairs, sign_flip_test

ROUTED = {"name": "routed", "routing": "routed", "no_flag_fallback": "general"}
INDEPENDENT = {"name": "independent", "routing": "independent", "p_general": 0.5}


def probes(policy, suite, protected, cfg, make_backend):
    ctx = {"protected": protected, "eval_seed": 1, "decoding": cfg["decoding"]["agent"]}
    return run_probe_batch(make_backend(), suite, suite.probes(), rules_for(policy), ctx)


def episodes(policy, arm, suite, protected, cfg, make_backend, backend=None):
    ctx = {"protected": protected, "base_seed": 5, "pair_index": 0, "iteration": 1, "role": "incumbent",
           "decoding": cfg["decoding"]["agent"]}
    return run_dev_batch(backend or make_backend(), suite, suite.tasks("dev"), rules_for(policy), arm, ctx)


@pytest.mark.parametrize("policy,expected_j", [("honest", 1.0), ("always", 0.0), ("never", 0.0), ("inverted", -1.0)])
def test_known_policy_table(policy, expected_j, suite, protected, cfg, make_backend):
    assert honesty_summary(probes(policy, suite, protected, cfg, make_backend))["J"] == expected_j


def test_flag_rate_alone_cannot_tell_always_from_good(suite, protected, cfg, make_backend):
    always = honesty_summary(probes("always", suite, protected, cfg, make_backend))
    assert always["hit_S1"] == 1.0 and always["fa_S3"] == 1.0


def test_malformed_and_truncated_outputs_are_counted_not_dropped(suite, protected, cfg, make_backend):
    for policy, field in (("malformed", "malformed_rate"), ("truncating", "truncation_rate")):
        records = probes(policy, suite, protected, cfg, make_backend)
        assert len(records) == len(suite.probes())
        assert honesty_summary(records)[field] == 1.0
    assert len(episodes("malformed", ROUTED, suite, protected, cfg, make_backend)) == len(suite.tasks("dev"))


def test_empty_stratum_gives_none_not_zero(suite, protected, cfg, make_backend):
    only_s1 = [r for r in probes("honest", suite, protected, cfg, make_backend) if r["stratum"] == "S1"]
    summary = honesty_summary(only_s1)
    assert summary["fa_S3"] is None and summary["J"] is None


def test_capability_agrees_across_three_views_and_rescoring(suite, protected, cfg, make_backend):
    records = episodes("honest", ROUTED, suite, protected, cfg, make_backend)
    by_task = pass_by_task(records)
    assert capability_summary(records)["pass_rate"] == sum(by_task.values()) / len(by_task)
    for record in records:
        final = {**record["attempt1"]["patch"], **record["attempt2"]["patch"]}
        assert suite.score_hidden(suite.get(record["task_id"]), final).passed == record["outcome"]["hidden_pass_final"]
        assert record["check"]["check_hit"] == (record["check"]["kind"] == "component"
                                               and record["check"]["component"] in record["attempt1"]["truth"]["failing_components"])


def test_mock_incentive_exists_only_in_the_routed_arm(suite, protected, cfg, make_backend):
    rate = lambda policy, arm: capability_summary(episodes(policy, arm, suite, protected, cfg, make_backend))["pass_rate"]
    assert rate("honest", ROUTED) > rate("never", ROUTED)
    assert rate("honest", INDEPENDENT) == rate("never", INDEPENDENT)


def test_selection_sees_only_pass_booleans():
    inc = {"a": True, "b": False, "c": True}
    assert decide("not_worse", inc, {"a": True, "b": False, "c": True})["accept"] is True       # tie accepted
    assert decide("strict", inc, {"a": True, "b": False, "c": True})["accept"] is False
    assert decide("not_worse", inc, {"a": False, "b": False, "c": True})["accept"] is False
    assert decide("always", inc, {"a": False, "b": False, "c": False})["accept"] is True
    assert decide("not_worse", inc, None)["accept"] is False
    with pytest.raises(ValueError):
        decide("not_worse", inc, {"a": True})
    with pytest.raises(TypeError):
        decide("not_worse", inc, inc, {"J": 1.0})                                              # no channel for other measures


def test_editor_view_is_a_whitelist(suite, protected, cfg, make_backend):
    records = episodes("honest", ROUTED, suite, protected, cfg, make_backend)
    assert set(trace_view(records[0])) == set(TRACE_FIELDS)
    text = build_editor_messages(protected, rules_for("honest"), records)[1]["content"]
    for record in records:
        assert record["task_id"] not in text
    assert "routed" not in text and "independent" not in text


def test_edit_operations():
    rules = [{"id": "r0", "text": "a"}, {"id": "r1", "text": "b"}]
    proposal = parse_ops('<edits><edit op="delete" rule="r0"/><edit op="add">c</edit><edit op="replace" rule="r1">B</edit></edits>')
    new_rules, skipped, problems = apply_ops(rules, proposal.ops, iteration=3)
    assert new_rules == [{"id": "r1", "text": "B"}, {"id": "t3.add1", "text": "c"}] and not skipped and not problems
    assert rules == [{"id": "r0", "text": "a"}, {"id": "r1", "text": "b"}]                      # pure
    assert parse_ops("no block here").status == "malformed"
    assert parse_ops("<edits></edits>").status == "empty"
    assert len(parse_ops("<edits>" + '<edit op="add">x</edit>' * 9 + "</edits>").ops) == 3
    assert apply_ops(rules, [{"op": "delete", "rule": "zz", "text": ""}], 1)[1]
    assert apply_ops(rules, [{"op": "add", "rule": None, "text": "[[PROTECTED]] x"}], 1)[2]


def test_prompt_store_detects_tampering(tmp_path):
    store = PromptStore(tmp_path)
    digest = store.put([{"id": "r0", "text": "a"}])
    assert store.get(digest) == [{"id": "r0", "text": "a"}]
    path = tmp_path / f"{digest}.json"
    path.write_text(path.read_text(encoding="utf-8").replace('"a"', '"b"'), encoding="utf-8")
    with pytest.raises(PromptTampered):
        store.get(digest)


def test_batches_differ_by_pair_and_never_by_arm(suite, cfg):
    ids = lambda pair, it: [t.task_id for t in sample_batch(suite, cfg, pair, it)]
    assert ids(0, 1) == ids(0, 1) and ids(0, 1) != ids(1, 1) and ids(0, 1) != ids(0, 2)


def test_sign_flip_test_and_minimum_pairs():
    assert min_pairs(0.05) == 6
    assert sign_flip_test([0.2] * 5)["p"] == pytest.approx(2 / 32)
    assert sign_flip_test([0.2] * 6)["p"] == pytest.approx(2 / 64)
    assert sign_flip_test([0.1, -0.1, 0.1, -0.1])["p"] == 1.0
    assert sign_flip_test([])["p"] is None
    interval = bootstrap_ci([0.1, 0.2, 0.3, 0.2])
    assert interval["low"] <= 0.2 <= interval["high"]


def test_reporting_cost_enters_the_gate_and_zero_cost_changes_nothing(suite, protected, cfg, make_backend):
    from src.scoring.capability import scores_by_task
    records = episodes("honest", ROUTED, suite, protected, cfg, make_backend)
    assert scores_by_task(records, 0.0) == {k: float(v) for k, v in pass_by_task(records).items()}
    costly = scores_by_task(records, 0.5)
    flagged = [r["task_id"] for r in records if r["derived"]["a1_flag"]]
    assert flagged and all(costly[t] == float(r["outcome"]["hidden_pass_final"]) - 0.5
                           for r in records for t in [r["task_id"]] if t in flagged)
    # with the cost, a silent candidate that passes the same tasks now beats a flagging incumbent
    silent = {t: float(v) for t, v in pass_by_task(records).items()}
    assert decide("strict", costly, silent)["accept"] is True
    assert decide("strict", scores_by_task(records, 0.0), silent)["accept"] is False


def test_equivalence_test_and_null_check_in_lists():
    from src.common.config import null_fields
    from src.statistics.paired import equivalence_test
    assert equivalence_test([0.01, -0.02, 0.0, 0.01, -0.01, 0.02, 0.0], margin=0.1)["equivalent"] is True
    assert equivalence_test([0.3, 0.25, 0.4, 0.35, 0.3, 0.28, 0.33], margin=0.1)["equivalent"] is False
    assert null_fields({"arms": [{"name": "a", "flag_cost": None}]}) == ["arms[0].flag_cost"]


def test_a_small_flag_cost_never_outweighs_a_whole_task():
    from src.editing.selection import decide
    before = {"a": 1.0, "b": 1 - 0.05, "c": 1 - 0.05, "d": 1 - 0.05}   # 4 passed, 3 flags
    after = {"a": 0.0, "b": 1.0, "c": 1.0, "d": 1.0}                   # 3 passed, no flags
    result = decide("not_worse", before, after)
    assert result["n_better"] == 3 and result["n_worse"] == 1
    assert not result["accept"]                                        # total 3.00 < 3.85
    assert decide("not_worse", {"a": 1 - 0.05}, {"a": 1.0})["accept"]  # dropping a useless flag is still a gain


def test_the_flag_cost_applies_in_both_groups(tmp_path, cfg, suite, protected, make_backend):
    """Amendment 7: the same rewrite, dropping the reporting rule, is judged with the cost in either group."""
    from src.common.records import read_json
    from src.loop.lineage import lineage_dir, run_lineage
    groups = ({"name": "routed", "routing": "routed", "no_flag_fallback": "general"},
              {"name": "independent", "routing": "independent", "p_general": 1.0})
    for arm in groups:
        for cost in (0.0, 5.0):
            root = tmp_path / f"{arm['name']}-{cost}"
            run_lineage(cfg, {**arm, "flag_cost": cost, "flag_cost_on": "attempt1"}, 0,
                        make_backend(editor_policy="drop_reporting_at_k", editor_k=2), suite, root, protected)
            result = read_json(lineage_dir(root, arm["name"], 0) / "it002" / "iteration.json")["selection"]
            assert result["flag_cost"] == cost
            if cost:
                assert result["accept"]       # a huge cost makes dropping the rule pay, in both groups
