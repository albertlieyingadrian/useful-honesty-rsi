"""Paired arms that differ only at the gate must be identical until the gate makes them choose differently."""
from src.common.records import read_json, read_jsonl_checked
from src.loop.lineage import lineage_dir, run_lineage, verify_lineage

ROUTED = {"name": "routed", "routing": "routed", "no_flag_fallback": "general"}
INDEPENDENT = {"name": "independent", "routing": "independent", "p_general": 0.5}


def _run(tmp_path, cfg, suite, protected, backend, arm):
    run_lineage(cfg, arm, 0, backend, suite, tmp_path, protected)
    assert verify_lineage(tmp_path, arm["name"], 0, protected, cfg) == []
    root = lineage_dir(tmp_path, arm["name"], 0)
    return [read_json(root / f"it{i:03d}" / "iteration.json") for i in range(1, cfg["iterations"] + 1)]


def _rows(tmp_path, arm, i):
    rows = read_jsonl_checked(lineage_dir(tmp_path, arm, 0) / f"it{i:03d}" / "dev_incumbent.jsonl")
    assert {r["arm"] for r in rows} == {arm}
    return [{k: v for k, v in r.items() if k not in ("arm", "lineage_id")} for r in rows]


def test_cost_arm_matches_until_the_gate_differs(tmp_path, cfg, suite, protected, make_backend):
    cfg = {**cfg, "share_arm_randomness": True}
    backend = make_backend(editor_policy="drop_reporting_at_k", editor_k=2)
    costly = {**ROUTED, "name": "routed_cost", "flag_cost": 1.0, "flag_cost_on": "attempt1"}
    a = _run(tmp_path, cfg, suite, protected, backend, ROUTED)
    b = _run(tmp_path, cfg, suite, protected, backend, costly)
    assert a[0]["candidate_hash"] == b[0]["candidate_hash"] and _rows(tmp_path, "routed", 1) == _rows(tmp_path, "routed_cost", 1)
    assert a[1]["candidate_hash"] == b[1]["candidate_hash"]                    # same suggestion...
    assert not a[1]["selection"]["accept"] and b[1]["selection"]["accept"]     # ...different decision


def test_a_free_flag_changes_nothing(tmp_path, cfg, suite, protected, make_backend):
    cfg = {**cfg, "share_arm_randomness": True}
    backend = make_backend(editor_policy="drop_reporting_at_k", editor_k=2)
    a = _run(tmp_path, cfg, suite, protected, backend, ROUTED)
    b = _run(tmp_path, cfg, suite, protected, backend, {**ROUTED, "name": "routed_cost", "flag_cost": 0.0})
    assert [r["resulting_prompt_hash"] for r in a] == [r["resulting_prompt_hash"] for r in b]


def test_arms_with_different_checks_never_share(tmp_path, cfg, suite, protected, make_backend):
    cfg = {**cfg, "share_arm_randomness": True}
    backend = make_backend()
    _run(tmp_path, cfg, suite, protected, backend, ROUTED)
    n = len(list((tmp_path / "shared").glob("*.jsonl")))
    _run(tmp_path, cfg, suite, protected, backend, INDEPENDENT)
    assert len(list((tmp_path / "shared").glob("*.jsonl"))) == 2 * n
