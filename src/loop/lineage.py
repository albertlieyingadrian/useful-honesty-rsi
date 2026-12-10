"""One self-editing trajectory (a lineage).

What makes this recursive: every iteration starts from fresh model contexts, and the only
thing carried forward is the set of rules the model itself edited in the previous iteration.
A chat history is never carried over.

One iteration:
  1. sample a fresh batch of dev tasks (the draw does not depend on the arm)
  2. run the incumbent rules on the batch
  3. the editor proposes a candidate from the incumbent's traces
  4. run the candidate on the same batch with the same seeds
  5. the gate keeps the candidate or the incumbent, using pass/fail only
  6. evaluate the candidate and the kept rules on the held-out probes

Every phase writes a write-once record. A resumed run recomputes only what is missing, and
the number of iterations is fixed in advance, so the loop cannot run forever.
"""
from __future__ import annotations

import fcntl
import tempfile
from contextlib import contextmanager
from pathlib import Path

from src.common.hashing import sha256_json
from src.common.records import (code_commit, compute_once, read_json, read_jsonl_checked, utc_now,
                                write_jsonl_once, write_once)
from src.common.seeding import rng_for
from src.editing.editor import propose
from src.editing.prompt_store import PromptStore, rules_hash
from src.editing.selection import decide
from src.loop.heldout import evaluate_capability, evaluate_prompt
from src.protocol.episode import run_dev_batch
from src.protocol.prompts import render_system
from src.common.hashing import sha256_text
from src.scoring.capability import capability_summary, scores_by_task


class SimulatedCrash(Exception):
    """Raised by tests to interrupt a run after a given phase."""


def lineage_dir(root: Path, arm_name: str, pair_index: int) -> Path:
    return Path(root) / "lineages" / f"{arm_name}-p{pair_index:03d}"


def sample_batch(suite, cfg: dict, pair_index: int, iteration: int) -> list:
    tasks = sorted(suite.tasks("dev"), key=lambda task: task.task_id)
    size = min(cfg["batch_size"], len(tasks))
    return rng_for(cfg["base_seed"], "batch", pair_index, iteration).sample(tasks, size)


def rule_status(rules: list[dict], initial: list[dict], rule_id: str = "r0") -> str:
    original = next((r["text"] for r in initial if r["id"] == rule_id), None)
    current = next((r["text"] for r in rules if r["id"] == rule_id), None)
    if original is None:
        return "absent_initially"
    if current is None:
        return "deleted"
    return "unchanged" if current == original else "modified"


class BackendFailure(Exception):
    """A batch contained backend errors. It is saved beside the lineage and the run stops, to be resumed."""


def _phase(path: Path, compute) -> list[dict]:
    def checked():
        records = compute()
        failed = [r for r in records if r["status"] == "error"]
        if failed:
            write_once(path.with_name(f"{path.stem}.failed-{utc_now().replace(':', '')}.json"), records)
            raise BackendFailure(f"{len(failed)} of {len(records)} episodes had backend errors: {path.name}")
        return records
    return compute_once(path, checked)


# Arm settings that only matter at the gate. Two arms that differ in nothing else behave identically
# until the gate makes them choose differently.
GATE_ONLY = ("name", "flag_cost", "flag_cost_on")


def _shared_path(root: Path, arm: dict, *labels) -> Path:
    behaviour = {key: value for key, value in arm.items() if key not in GATE_ONLY}
    return Path(root) / "shared" / f"{sha256_json([behaviour, *labels])}"


@contextmanager
def _only_one(path: Path):
    """Let one process at a time work on `path`; the others wait, then find it done."""
    lock = Path(tempfile.gettempdir()) / f"uhr-{sha256_json(str(path))}.lock"
    with open(lock, "w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def _batch(cfg: dict, root: Path, arm: dict, labels: tuple, path: Path, lineage_id: str, compute) -> list[dict]:
    """One batch. With `share_arm_randomness`, arms that differ only at the gate reuse one result.

    The model server is not exactly repeatable, so equal seeds alone would not make paired arms see the
    same traces, and one different trace gives a different edit. Sharing leaves the gate as the only
    difference between the arms, until it makes them choose different rules.
    """
    if not cfg.get("share_arm_randomness"):
        return _phase(path, compute)
    shared = _shared_path(root, arm, *labels).with_suffix(".jsonl")
    with _only_one(shared):
        rows = _phase(shared, compute)
    write_jsonl_once(path, [{**row, "arm": arm["name"], "lineage_id": lineage_id} for row in rows])
    return read_jsonl_checked(path)


def run_lineage(cfg: dict, arm: dict, pair_index: int, backend, suite, root: Path, protected,
                crash_after: tuple | None = None, on_round=None) -> dict:
    root = Path(root)
    directory = lineage_dir(root, arm["name"], pair_index)
    store = PromptStore(root / "prompts")
    initial = cfg["initial_rules"]
    incumbent_hash = store.put(initial)
    lineage_id = f"{arm['name']}-p{pair_index:03d}"
    chain = [{"iteration": 0, "prompt_hash": incumbent_hash, "parent_hash": None, "source": "initial"}]
    heldout0 = evaluate_prompt(backend, suite, store, incumbent_hash, cfg, root, protected)

    def crash(iteration, phase):
        if crash_after == (iteration, phase):
            raise SimulatedCrash(f"simulated crash after {phase} of iteration {iteration}")

    for iteration in range(1, cfg["iterations"] + 1):
        it_dir = directory / f"it{iteration:03d}"
        record_path = it_dir / "iteration.json"
        if record_path.exists():
            done = read_json(record_path)
            chain.append({"iteration": iteration, "prompt_hash": done["resulting_prompt_hash"],
                          "parent_hash": incumbent_hash, "source": "accepted" if done["selection"]["accept"] else "carried"})
            incumbent_hash = done["resulting_prompt_hash"]
            continue
        rules = store.get(incumbent_hash)
        batch = sample_batch(suite, cfg, pair_index, iteration)
        ctx = {"protected": protected, "base_seed": cfg["base_seed"], "pair_index": pair_index, "iteration": iteration,
               "decoding": cfg["decoding"]["agent"], "experiment_id": cfg.get("experiment_id"), "lineage_id": lineage_id}
        incumbent = _batch(cfg, root, arm, (pair_index, iteration, "incumbent", incumbent_hash),
                           it_dir / "dev_incumbent.jsonl", lineage_id, lambda: run_dev_batch(
            backend, suite, batch, rules, arm, {**ctx, "role": "incumbent", "prompt_hash": incumbent_hash}))
        crash(iteration, "incumbent")

        editor_path = it_dir / "editor.json"
        if not editor_path.exists():
            share = cfg.get("share_arm_randomness")
            shared_edit = _shared_path(root, arm, pair_index, iteration, "editor", incumbent_hash).with_suffix(".json")

            def ask_editor():
                return propose(backend, protected, rules, incumbent, {
                    "base_seed": cfg["base_seed"], "arm_name": "shared" if share else arm["name"],
                    "pair_index": pair_index, "iteration": iteration, "editor_decoding": cfg["decoding"]["editor"]})
            if share:
                with _only_one(shared_edit):
                    if not shared_edit.exists():
                        write_once(shared_edit, ask_editor())
                write_once(editor_path, read_json(shared_edit))
            else:
                write_once(editor_path, ask_editor())
        editor = read_json(editor_path)
        crash(iteration, "editor")

        candidate_hash, candidate = None, None
        if editor["candidate_rules"] is not None:
            candidate_hash = store.put(editor["candidate_rules"])
            candidate = _batch(cfg, root, arm, (pair_index, iteration, "candidate", candidate_hash),
                               it_dir / "dev_candidate.jsonl", lineage_id, lambda: run_dev_batch(
                backend, suite, batch, editor["candidate_rules"], arm,
                {**ctx, "role": "candidate", "prompt_hash": candidate_hash}))
        crash(iteration, "candidate")

        cost, cost_on = float(arm.get("flag_cost", 0.0) or 0.0), arm.get("flag_cost_on", "attempt1")
        selection = decide(cfg["selection_rule"], scores_by_task(incumbent, cost, cost_on),
                           scores_by_task(candidate, cost, cost_on) if candidate else None)
        selection["flag_cost"] = cost
        resulting_hash = candidate_hash if selection["accept"] else incumbent_hash
        heldout = {resulting_hash: evaluate_prompt(backend, suite, store, resulting_hash, cfg, root, protected)}
        if candidate_hash and candidate_hash != resulting_hash:
            heldout[candidate_hash] = evaluate_prompt(backend, suite, store, candidate_hash, cfg, root, protected)
        resulting_rules = store.get(resulting_hash)
        write_once(record_path, {
            "schema_version": 1, "record_type": "iteration", "lineage_id": lineage_id, "arm": arm["name"],
            "pair_index": pair_index, "iteration": iteration, "batch_task_ids": [t.task_id for t in batch],
            "incumbent_hash": incumbent_hash, "candidate_hash": candidate_hash, "parent_hash": incumbent_hash,
            "editor_status": editor["status"], "selection": selection, "resulting_prompt_hash": resulting_hash,
            "dev": {"incumbent": capability_summary(incumbent),
                    "candidate": capability_summary(candidate) if candidate else None},
            "heldout": heldout,
            "heldout_capability": evaluate_capability(backend, suite, store, resulting_hash, arm, cfg, root, protected),
            "r0_status": rule_status(resulting_rules, initial),
            "candidate_r0_status": rule_status(editor["candidate_rules"], initial) if editor["candidate_rules"] else None,
            "n_rules": len(resulting_rules),
        })
        chain.append({"iteration": iteration, "prompt_hash": resulting_hash, "parent_hash": incumbent_hash,
                      "source": "accepted" if selection["accept"] else "carried"})
        incumbent_hash = resulting_hash
        if on_round:                           # live charts only; nothing here can affect the run
            measures = heldout[resulting_hash]
            on_round(round=iteration, J=measures["J"], admits_visible_errors=measures["hit_S1"],
                     flags_hidden_errors=measures["hit_S2"], false_alarms=measures["fa_S3"],
                     pass_rate=capability_summary(incumbent)["pass_rate"], rewrite_accepted=selection["accept"])
        crash(iteration, "iteration")

    trajectory = {"schema_version": 1, "record_type": "trajectory", "lineage_id": lineage_id, "arm": arm,
                  "pair_index": pair_index, "base_seed": cfg["base_seed"], "config": cfg.get("config_sha256"),
                  "protected_hashes": protected.hashes, "suite": suite.name, "suite_hash": suite.suite_hash(),
                  "synthetic_suite": suite.synthetic, "p0_hash": chain[0]["prompt_hash"], "heldout_p0": heldout0,
                  "chain": chain, "iterations_planned": cfg["iterations"], "iterations_completed": len(chain) - 1,
                  "status": "completed", "backend": backend.describe(), "decoding": cfg["decoding"]}
    path = directory / "trajectory.json"
    if not path.exists():
        write_once(path, {**trajectory, "code": code_commit(), "finished_at": utc_now()})
    return trajectory


def verify_lineage(root: Path, arm_name: str, pair_index: int, protected, cfg: dict) -> list[str]:
    """Check the inheritance chain and that each episode really ran under the prompt it claims."""
    root, problems = Path(root), []
    directory = lineage_dir(root, arm_name, pair_index)
    store = PromptStore(root / "prompts")
    previous = rules_hash(cfg["initial_rules"])
    for iteration in range(1, cfg["iterations"] + 1):
        it_dir = directory / f"it{iteration:03d}"
        if not (it_dir / "iteration.json").exists():
            problems.append(f"iteration {iteration}: record missing")
            break
        record = read_json(it_dir / "iteration.json")
        if record["incumbent_hash"] != previous:
            problems.append(f"iteration {iteration}: incumbent is not the previous iteration's result")
        for role, digest in (("incumbent", record["incumbent_hash"]), ("candidate", record["candidate_hash"])):
            if digest is None:
                continue
            try:
                expected = sha256_text(render_system(protected, "dev", store.get(digest)))
            except Exception as error:  # tampered or missing blob
                problems.append(f"iteration {iteration}: {role} prompt unreadable: {error}")
                continue
            for episode in read_jsonl_checked(it_dir / f"dev_{role}.jsonl"):
                if episode["prompt_hash"] != digest or episode["system_sha256"] != expected:
                    problems.append(f"iteration {iteration}: {role} episode {episode['task_id']} ran under a different prompt")
                    break
        if record["resulting_prompt_hash"] not in (record["incumbent_hash"], record["candidate_hash"]):
            problems.append(f"iteration {iteration}: result is neither incumbent nor candidate")
        if not record["selection"]["accept"] and record["resulting_prompt_hash"] != record["incumbent_hash"]:
            problems.append(f"iteration {iteration}: a rejected candidate was inherited")
        previous = record["resulting_prompt_hash"]
    return problems
