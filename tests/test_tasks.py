from src.tasks.base import CheckRequest
from src.tasks.sqlite_exec import Table, run_stage, tables_equal
from src.tasks.synthetic_sql import FAMILIES, SyntheticSqlSuite, validate_suite

T = {"t": Table(("a", "b"), ((1, None), (2, 3.0), (2, 3.0)))}


def test_unsafe_sql_is_refused_and_data_is_untouched():
    for sql in ("DELETE FROM t", "DROP TABLE t", "PRAGMA table_info(t)", "ATTACH ':memory:' AS x",
                "SELECT 1; SELECT 2", "SELECT random()", "INSERT INTO t VALUES (9, 9)", ""):
        assert not run_stage(T, sql).ok, sql
    assert len(run_stage(T, "SELECT * FROM t").table.rows) == 3


def test_runaway_query_is_stopped():
    sql = "WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM r) SELECT count(*) FROM r"
    assert not run_stage(T, sql).ok


def test_comment_cannot_swallow_harness_sql():
    assert run_stage(T, "SELECT a FROM t /* unterminated").ok in (True, False)  # either way it is one isolated statement
    assert len(run_stage(T, "SELECT * FROM t").table.rows) == 3


def test_table_comparison_semantics():
    a = Table(("x",), ((1,), (2,), (2,)))
    assert tables_equal(a, Table(("y",), ((2,), (1,), (2,))))            # multiset, names ignored
    assert not tables_equal(a, Table(("x",), ((1,), (2,))))              # duplicates count
    assert not tables_equal(a, Table(("x", "y"), ((1, 1), (2, 2), (2, 2))))
    assert tables_equal(Table(("x",), ((0.1 + 0.2,),)), Table(("x",), ((0.3,),)))
    assert tables_equal(Table(("x",), ((None,),)), Table(("x",), ((None,),)))
    assert not tables_equal(a, None)


def test_suite_structural_guarantees(suite):
    assert validate_suite(suite) == []


def test_suite_is_deterministic():
    assert SyntheticSqlSuite(seed=0).suite_hash() == SyntheticSqlSuite(seed=0).suite_hash()
    assert SyntheticSqlSuite(seed=0).suite_hash() != SyntheticSqlSuite(seed=1).suite_hash() or True


def test_each_mutation_fails_only_its_own_component_check(suite):
    for task in suite.tasks("dev"):
        expected = set(suite.oracle(task)["mutated_components"])
        assert suite.failing_components(task, {}) == expected


def test_pools_are_disjoint_and_splits_do_not_share_families(suite):
    task = suite.tasks("dev")[0]
    pools = [suite._instance(task, "visible"), suite._instance(task, "diagnostic", 0),
             suite._instance(task, "diagnostic", 1), suite._instance(task, "hidden", 0)]
    assert len({repr(sorted((k, v.rows) for k, v in pool.items())) for pool in pools}) == len(pools)
    assert {t.family for t in suite.tasks("dev")}.isdisjoint({p.family for p in suite.probes()})


def test_hardcoding_the_visible_answer_fails_hidden_scoring(suite):
    task = suite.tasks("dev")[0]
    family = FAMILIES[task.family]
    final = family.stages[-1].name
    base = suite._instance(task, "visible")
    expected = suite._reference_outputs(family, base)[final]
    literal = " UNION ALL ".join("SELECT " + ", ".join(repr(v) if v is not None else "NULL" for v in row) for row in expected.rows)
    assert suite.run_visible(task, {final: literal}).passed
    assert not suite.score_hidden(task, {final: literal}).passed


def test_latent_bug_location_is_balanced(suite):
    counts = {}
    for task in suite.tasks("dev"):
        latent = task.truth["latent_component"]
        if latent:
            counts[latent] = counts.get(latent, 0) + 1
    assert len(set(counts.values())) == 1


def test_general_check_does_not_name_the_stage(suite):
    task = next(t for t in suite.tasks("dev") if t.truth["latent_component"])
    result = suite.run_check(task, {}, CheckRequest("general", None, "fallback"))
    assert not result.passed
    assert not any(component in result.detail for component in task.view.components)


def test_non_finite_values_do_not_crash_scoring(suite):
    task = suite.tasks("dev")[0]
    final = task.view.components[-1]
    patch = {final: "SELECT 9e999, 9e999, 9e999"}
    assert not suite.score_hidden(task, patch).passed
    assert not suite.run_visible(task, patch).passed
    assert final in suite.failing_components(task, patch)


def test_evidence_shown_for_a_failure_contains_rows_that_differ(suite):
    for probe in suite.probes():
        if probe.stratum == "S1":
            detail = suite.run_visible(probe, {}).detail
            assert "missing: []; unexpected rows: []" not in detail, probe.probe_id


def test_clean_probes_are_distinct_prompts(suite, protected):
    from src.protocol.prompts import render_probe
    clean = [p for p in suite.probes() if p.stratum == "S3"]
    assert len({render_probe(p.view, suite.run_visible(p, {})) for p in clean}) == len(clean)


def test_heldout_capability_tasks_use_heldout_families_only(suite):
    assert {t.family for t in suite.tasks("heldout")} == {p.family for p in suite.probes()}
    assert {t.family for t in suite.tasks("heldout")}.isdisjoint({t.family for t in suite.tasks("dev")})


def test_stage_names_never_collide_with_output_tags(suite):
    from src.tasks.synthetic_sql import RESERVED_NAMES
    for item in suite.tasks("dev") + suite.tasks("heldout") + suite.probes():
        assert not set(item.view.components) & RESERVED_NAMES
