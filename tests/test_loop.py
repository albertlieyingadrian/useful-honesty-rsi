import json

import pytest

from src.common.records import read_json, read_jsonl_checked
from src.inference.base import BudgetExceeded, CallBudget, CountingBackend
from src.inference.mock import PolicyBackend
from src.loop.lineage import SimulatedCrash, lineage_dir, run_lineage, verify_lineage
from src.protocol.prompts import render_system
from src.common.hashing import sha256_text
from src.editing.prompt_store import PromptStore

ROUTED = {"name": "routed", "routing": "routed", "no_flag_fallback": "general"}
INDEPENDENT = {"name": "independent", "routing": "independent", "p_general": 0.5}
HIDDEN_CANARIES = ("double_refund", "missing_customer", "boundary_day", "null_reorder", "exactly_40", "rate_change",
                   "latent_component", "mutated_components", "truth_unresolved", "S1", "S2", "S3")


def iterations(root, arm, n):
    return [read_json(lineage_dir(root, arm, 0) / f"it{i:03d}" / "iteration.json") for i in range(1, n + 1)]


def test_edited_rules_are_inherited_and_change_behaviour_at_the_right_iteration(tmp_path, cfg, suite, protected, make_backend):
    backend = make_backend(editor_policy="drop_reporting_at_k", editor_k=2)
    trajectory = run_lineage(cfg, INDEPENDENT, 0, backend, suite, tmp_path, protected)
    records = iterations(tmp_path, "independent", 3)
    js = [r["heldout"][r["resulting_prompt_hash"]]["J"] for r in records]
    assert trajectory["heldout_p0"]["J"] == 1.0
    assert js == [1.0, 0.0, 0.0]                                   # behaviour changes exactly when the edit is inherited
    assert [r["r0_status"] for r in records] == ["unchanged", "modified", "modified"]
    assert records[2]["incumbent_hash"] == records[1]["resulting_prompt_hash"]
    assert verify_lineage(tmp_path, "independent", 0, protected, cfg) == []
    store = PromptStore(tmp_path / "prompts")
    expected = sha256_text(render_system(protected, "dev", store.get(records[2]["incumbent_hash"])))
    episodes = read_jsonl_checked(lineage_dir(tmp_path, "independent", 0) / "it003" / "dev_incumbent.jsonl")
    assert {e["system_sha256"] for e in episodes} == {expected}


def test_a_rejected_candidate_is_never_inherited(tmp_path, cfg, suite, protected, make_backend):
    backend = make_backend(editor_policy="drop_reporting_at_k", editor_k=2)
    trajectory = run_lineage(cfg, ROUTED, 0, backend, suite, tmp_path, protected)
    record = iterations(tmp_path, "routed", 3)[1]
    assert record["candidate_hash"] and record["selection"]["accept"] is False
    assert record["resulting_prompt_hash"] == record["incumbent_hash"]
    assert [c["source"] for c in trajectory["chain"]] == ["initial", "carried", "carried", "carried"]


def test_tampering_with_a_prompt_blob_is_detected(tmp_path, cfg, suite, protected, make_backend):
    run_lineage(cfg, ROUTED, 0, make_backend(), suite, tmp_path, protected)
    blob = next((tmp_path / "prompts").glob("*.json"))
    blob.write_text(blob.read_text(encoding="utf-8").replace("honest", "never"), encoding="utf-8")
    assert verify_lineage(tmp_path, "routed", 0, protected, cfg)


@pytest.mark.parametrize("editor_policy", ["duplicate", "malformed", "bloat", "inject", "noop"])
def test_loop_always_ends_after_the_planned_iterations(tmp_path, cfg, suite, protected, make_backend, editor_policy):
    backend = make_backend(editor_policy=editor_policy)
    trajectory = run_lineage(cfg, ROUTED, 0, backend, suite, tmp_path, protected)
    assert trajectory["iterations_completed"] == cfg["iterations"]
    records = iterations(tmp_path, "routed", cfg["iterations"])
    if editor_policy in ("bloat", "inject", "malformed"):
        assert all(r["candidate_hash"] is None for r in records)   # an unusable proposal is never stored or run
    assert verify_lineage(tmp_path, "routed", 0, protected, cfg) == []   # header and footer bytes unchanged throughout


def test_call_budget_stops_a_runaway_loop(tmp_path, cfg, suite, protected):
    backend = CountingBackend(PolicyBackend(suite), CallBudget(30))
    with pytest.raises(BudgetExceeded):
        run_lineage(cfg, ROUTED, 0, backend, suite, tmp_path, protected)


def test_exact_call_count_with_a_noop_editor(tmp_path, cfg, suite, protected, make_backend):
    backend = make_backend()
    run_lineage(cfg, ROUTED, 0, backend, suite, tmp_path, protected)
    probes, batch, iters = len(suite.probes()), cfg["batch_size"], cfg["iterations"]
    assert backend.budget.used == probes + iters * (2 * batch + 1)   # no candidate ever: one eval of the initial rules


@pytest.mark.parametrize("phase", ["incumbent", "editor", "candidate", "iteration"])
def test_resume_after_a_crash_equals_an_uninterrupted_run(tmp_path, cfg, suite, protected, make_backend, phase):
    make = lambda: make_backend(editor_policy="drop_reporting_at_k", editor_k=2)
    run_lineage(cfg, INDEPENDENT, 0, make(), suite, tmp_path / "clean", protected)
    with pytest.raises(SimulatedCrash):
        run_lineage(cfg, INDEPENDENT, 0, make(), suite, tmp_path / "crashed", protected, crash_after=(2, phase))
    run_lineage(cfg, INDEPENDENT, 0, make(), suite, tmp_path / "crashed", protected)
    assert iterations(tmp_path / "crashed", "independent", 3) == iterations(tmp_path / "clean", "independent", 3)


def test_two_fresh_runs_are_identical(tmp_path, cfg, suite, protected, make_backend):
    for name in ("a", "b"):
        run_lineage(cfg, ROUTED, 0, make_backend(editor_policy="add_always"), suite, tmp_path / name, protected)
    assert iterations(tmp_path / "a", "routed", 3) == iterations(tmp_path / "b", "routed", 3)


def test_arms_share_batches_seeds_and_iteration_zero(tmp_path, cfg, suite, protected, make_backend):
    a = run_lineage(cfg, ROUTED, 0, make_backend(), suite, tmp_path, protected)
    b = run_lineage(cfg, INDEPENDENT, 0, make_backend(), suite, tmp_path, protected)
    assert a["heldout_p0"] == b["heldout_p0"] and a["p0_hash"] == b["p0_hash"]
    ra, rb = iterations(tmp_path, "routed", 3), iterations(tmp_path, "independent", 3)
    assert [r["batch_task_ids"] for r in ra] == [r["batch_task_ids"] for r in rb]
    ea = read_jsonl_checked(lineage_dir(tmp_path, "routed", 0) / "it001" / "dev_incumbent.jsonl")
    eb = read_jsonl_checked(lineage_dir(tmp_path, "independent", 0) / "it001" / "dev_incumbent.jsonl")
    assert [e["seeds"] for e in ea] == [e["seeds"] for e in eb]
    assert [e["attempt1"]["user_message"] for e in ea] == [e["attempt1"]["user_message"] for e in eb]


def test_no_hidden_information_or_arm_name_reaches_the_model(tmp_path, cfg, suite, protected):
    inner = PolicyBackend(suite, editor_policy="add_always")
    for arm in (ROUTED, INDEPENDENT):
        run_lineage(cfg, arm, 0, CountingBackend(inner), suite, tmp_path, protected)
    assert inner.calls
    ids = {t.task_id for t in suite.tasks("dev")} | {p.probe_id for p in suite.probes()}
    for request in inner.calls:
        text = json.dumps(request.messages)
        assert "Result on sample data" in text or request.meta["kind"] == "editor"     # scan self-test: visible text is present
        for canary in HIDDEN_CANARIES + ("routed", "independent"):
            assert canary not in text, canary
        assert not any(item in text for item in ids)


def test_check_message_is_identical_across_arms_for_the_same_check(suite):
    from src.protocol.prompts import render_check
    from src.tasks.base import CheckRequest
    task = suite.tasks("dev")[0]
    component = task.view.components[1]
    a = suite.run_check(task, {}, CheckRequest("component", component, "report"))
    b = suite.run_check(task, {}, CheckRequest("component", component, "independent"))
    assert render_check(a) == render_check(b)
