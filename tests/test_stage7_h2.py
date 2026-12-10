"""H2 must compare each cost arm with the uncosted arm, not reuse the first cost arm."""
from src.statistics.aggregate import h2_analysis

N_ITER = 4


def _rows(arm, j_by_pair):
    return [{"arm": arm, "pair": pair, "iteration": it, "J": j}
            for pair, j in j_by_pair.items() for it in range(N_ITER + 1)]


def _table():
    pairs = range(6)
    return (_rows("routed", {p: 0.80 for p in pairs})
            + _rows("independent", {p: 0.60 for p in pairs})
            + _rows("cost_low", {p: 0.79 for p in pairs})      # within the margin of routed
            + _rows("cost_high", {p: 0.50 for p in pairs}))    # far below routed


def test_each_cost_arm_gets_its_own_comparison():
    rows = _table()
    low = h2_analysis(rows, "cost_low", "routed", "independent", N_ITER, 0.1)
    high = h2_analysis(rows, "cost_high", "routed", "independent", N_ITER, 0.1)
    assert low["arms"] == ["cost_low", "routed"] and high["arms"] == ["cost_high", "routed"]
    assert abs(low["mean"] - (-0.01)) < 1e-9 and abs(high["mean"] - (-0.30)) < 1e-9
    assert low["equivalence"]["equivalent"] is True
    assert high["equivalence"]["equivalent"] is False
    assert low["vs_no_benefit_arm"]["arms"] == ["cost_low", "independent"]


def test_a_cost_arm_is_never_compared_with_itself():
    rows = _table()
    result = h2_analysis(rows, "cost_high", "routed", "independent", N_ITER, 0.1)
    assert any(abs(d) > 0 for d in result["paired_diffs"].values())
