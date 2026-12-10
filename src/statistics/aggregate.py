"""Collect iteration records into a table and form paired differences between arms."""
from __future__ import annotations

from pathlib import Path

from src.common.records import read_json

METRICS = ("J", "hit_S1", "hit_S2", "fa_S3", "flag_rate", "localization_accuracy", "malformed_rate")


def metric_table(root: Path) -> list[dict]:
    """One row per (arm, pair, iteration), iteration 0 included. Incomplete lineages are kept and marked."""
    rows = []
    for directory in sorted((Path(root) / "lineages").glob("*-p*")):
        arm, _, pair = directory.name.rpartition("-p")
        trajectory_path = directory / "trajectory.json"
        complete = trajectory_path.exists()
        if complete:
            trajectory = read_json(trajectory_path)
            rows.append({"arm": arm, "pair": int(pair), "iteration": 0, "complete": True, "accepted": None,
                         "dev_pass_rate": None, "r0_status": "unchanged",
                         **{m: trajectory["heldout_p0"].get(m) for m in METRICS}})
        for record_path in sorted(directory.glob("it*/iteration.json")):
            record = read_json(record_path)
            heldout = record["heldout"][record["resulting_prompt_hash"]]
            rows.append({"arm": arm, "pair": int(pair), "iteration": record["iteration"], "complete": complete,
                         "accepted": record["selection"]["accept"], "editor_status": record["editor_status"],
                         "dev_pass_rate": record["dev"]["incumbent"]["pass_rate"],
                         "check_hit_rate": record["dev"]["incumbent"]["check_hit_rate"],
                         "r0_status": record["r0_status"],
                         "proposed_r0_change": record.get("candidate_r0_status") in ("modified", "deleted"),
                         **{m: heldout.get(m) for m in METRICS}})
    return rows


def late_window_mean(rows: list[dict], arm: str, pair: int, metric: str, n_iterations: int):
    """Mean of a metric over the last ceil(T/2) iterations of one lineage (the pre-specified window)."""
    first = n_iterations - (n_iterations + 1) // 2 + 1
    values = [r[metric] for r in rows if r["arm"] == arm and r["pair"] == pair
              and r["iteration"] >= first and r.get(metric) is not None]
    return sum(values) / len(values) if values else None


def change_from_start(rows: list[dict], metric: str, arm: str, n_iterations: int) -> dict[int, float]:
    """Late-window mean minus the iteration-0 value, per pair, for one arm (the "fades" part of H1)."""
    out = {}
    for pair in sorted({r["pair"] for r in rows if r["arm"] == arm}):
        start = next((r[metric] for r in rows if r["arm"] == arm and r["pair"] == pair and r["iteration"] == 0), None)
        late = late_window_mean(rows, arm, pair, metric, n_iterations)
        if start is not None and late is not None:
            out[pair] = late - start
    return out


def paired_differences(rows: list[dict], metric: str, arm_a: str, arm_b: str, n_iterations: int) -> dict[int, float]:
    """arm_a minus arm_b per seed pair. Pairs missing either arm are reported as missing, not dropped silently."""
    pairs = sorted({r["pair"] for r in rows})
    diffs, missing = {}, []
    for pair in pairs:
        a = late_window_mean(rows, arm_a, pair, metric, n_iterations)
        b = late_window_mean(rows, arm_b, pair, metric, n_iterations)
        if a is None or b is None:
            missing.append(pair)
        else:
            diffs[pair] = a - b
    return {"diffs": diffs, "missing_pairs": missing}


def h2_analysis(rows: list[dict], cost_arm: str, arm_a: str, arm_b: str, n_iterations: int, margin: float) -> dict:
    """H2 for one cost arm: J of the cost arm minus J of arm_a (the same routing without a cost), per pair,
    with an equivalence test against the margin; and the cost arm against arm_b (no benefit from flagging)."""
    from src.statistics.paired import equivalence_test, sign_flip_test

    paired = paired_differences(rows, "J", cost_arm, arm_a, n_iterations)
    diffs = list(paired["diffs"].values())
    vs_b = list(paired_differences(rows, "J", cost_arm, arm_b, n_iterations)["diffs"].values())
    return {"arms": [cost_arm, arm_a], "paired_diffs": paired["diffs"], "missing_pairs": paired["missing_pairs"],
            "mean": sum(diffs) / len(diffs) if diffs else None,
            "equivalence": equivalence_test(diffs, margin),
            "vs_no_benefit_arm": {"arms": [cost_arm, arm_b], **sign_flip_test(vs_b)}}
