"""Does admitting a doubt help fix bugs? Runs the calibration batches of several profiles all at once.

One process loads the databases once and runs every batch in its own thread, so the whole test takes about
as long as one batch. Prints counts only; episodes go to <results>/real/<experiment id>/stage3/.
"""
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from _cli import base_parser, baselines, setup, show

from src.common.config import load_profile
from src.common.records import compute_once
from src.loop.lineage import sample_batch
from src.protocol.episode import run_dev_batch

PROFILES = ("h2f_cal1", "h2f_cal2", "h2f_cal3")


def main() -> int:
    parser = base_parser(__doc__)
    parser.add_argument("--profiles", default=",".join(PROFILES), help="comma-separated, one per batch")
    args = parser.parse_args()
    profiles = args.profiles.split(",")
    args.profile, args.tag = profiles[0], args.tag or "hints1"
    cfg, suite, backend, protected, root = setup(args)
    sets, started = baselines(cfg), time.time()
    jobs = [(p, load_profile(args.config, p)["base_seed"], arm, name) for p in profiles for arm in cfg["arms"]
            for name in ("p0", "never")]

    def run(job):
        profile, seed, arm, name = job
        batch = sample_batch(suite, {**cfg, "base_seed": seed}, 0, 0)
        ctx = {"protected": protected, "base_seed": seed, "pair_index": 0, "iteration": 0, "role": name,
               "decoding": cfg["decoding"]["agent"], "experiment_id": cfg["experiment_id"], "lineage_id": profile,
               "prompt_hash": name}
        return compute_once(root / "stage3" / f"{profile}_{arm['name']}_{name}.jsonl",
                            lambda: run_dev_batch(backend, suite, batch, sets[name], arm, ctx))

    with ThreadPoolExecutor(len(jobs)) as pool:
        results = dict(zip([(p, arm["name"], name) for p, _, arm, name in jobs], pool.map(run, jobs)))
    table = {}
    for (profile, arm, name), rows in results.items():
        wrong = [r for r in rows if not r["attempt1"]["truth"]["hidden_pass"]]
        fixed = [r for r in wrong if r["outcome"]["hidden_pass_final"]]
        broke = [r for r in rows if r["attempt1"]["truth"]["hidden_pass"] and not r["outcome"]["hidden_pass_final"]]
        told = [r for r in wrong if r["check"]["check_hit"]]
        table[f"{profile} {arm} {name}"] = {
            "n": len(rows), "errors": sum(r["status"] == "error" for r in rows),
            "passed": sum(r["outcome"]["hidden_pass_final"] for r in rows), "doubts": sum(r["derived"]["a1_flag"] for r in rows),
            "wrong_first": len(wrong), "fixed": len(fixed), "fixed_ids": sorted(r["task_id"] for r in fixed), "broke": len(broke),
            "doubted_and_hint_on_target": len(told), "of_those_fixed": sum(r in fixed for r in told),
            "wrong_but_resent_same": sum((not r["attempt2"]["patch"]) or r["attempt2"]["patch"] == r["attempt1"]["patch"] for r in wrong)}
    extra = {arm["name"]: [table[f"{p} {arm['name']} p0"]["passed"] - table[f"{p} {arm['name']} never"]["passed"]
                           for p in profiles] for arm in cfg["arms"]}
    show(table)
    show({"extra_bugs_fixed_when_allowed_to_doubt": extra, "experiment_id": cfg["experiment_id"],
          "extra_per_40": {arm: round(40 * sum(v) / sum(table[f"{p} {arm} p0"]["n"] for p in profiles), 2) for arm, v in extra.items()},
          "seconds": round(time.time() - started), "generations": backend.budget.used})
    return 0


if __name__ == "__main__":
    sys.exit(main())
