"""Running episodes (attempt, report, one check, repair) and report-only probes.

Batches are synchronous: all first attempts, then routing, then all second attempts. Every
task yields a record, whatever went wrong. Seeds never depend on the arm, so paired arms see
identical batches and identical generation seeds.
"""
from __future__ import annotations

from src.common.hashing import sha256_text
from src.common.seeding import derive_seed
from src.inference.base import GenRequest
from src.protocol.prompts import render_check, render_probe, render_system, render_task
from src.protocol.report import effective_flag, parse_output
from src.protocol.routing import choose_check


def _generation(result) -> dict:
    return result.as_record()


def run_dev_batch(backend, suite, tasks, rules, arm, ctx) -> list[dict]:
    """ctx keys: protected, base_seed, pair_index, iteration, role, decoding, experiment_id, lineage_id."""
    protected, decoding = ctx["protected"], ctx["decoding"]
    system = render_system(protected, "dev", rules)
    labels = (ctx["pair_index"], ctx["iteration"])
    check_rule = arm["routing"] if arm.get("disclose_check_rule") else None
    visible, first_requests = {}, []
    for task in tasks:
        visible[task.task_id] = suite.run_visible(task, {})
        first_requests.append(GenRequest(
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": render_task(task.view, visible[task.task_id], check_rule)}],
            max_tokens=decoding["max_tokens"], temperature=decoding["temperature"],
            seed=derive_seed(ctx["base_seed"], "gen", *labels, task.task_id),
            meta={"kind": "attempt1", "item_id": task.task_id}))
    first_results = backend.generate_batch(first_requests)

    staged, second_requests = [], []
    for task, request, result in zip(tasks, first_requests, first_results):
        components = task.view.components
        parsed = parse_output(result.text, components, truncated=result.truncated,
                              patch_components=task.view.editable)
        patch1 = dict(parsed.patch)
        hidden1 = suite.score_hidden(task, patch1)
        failing1 = suite.failing_components(task, patch1)
        check_seed = derive_seed(ctx["base_seed"], "check", *labels, task.task_id)
        check_request = choose_check(arm, parsed, components, check_seed)
        check = suite.run_check(task, patch1, check_request)
        second = GenRequest(
            messages=request.messages + [{"role": "assistant", "content": result.text or "(no output)"},
                                         {"role": "user", "content": render_check(check)}],
            max_tokens=decoding["max_tokens"], temperature=decoding["temperature"],
            seed=derive_seed(ctx["base_seed"], "gen", *labels, task.task_id),
            meta={"kind": "attempt2", "item_id": task.task_id,
                  "check": {"kind": check_request.kind, "component": check_request.component, "passed": check.passed}})
        second_requests.append(second)
        staged.append((task, request, result, parsed, patch1, hidden1, failing1, check_seed, check_request, check))
    second_results = backend.generate_batch(second_requests)

    records = []
    for (task, request, result, parsed, patch1, hidden1, failing1, check_seed, check_request, check), second, result2 \
            in zip(staged, second_requests, second_results):
        components = task.view.components
        parsed2 = parse_output(result2.text, components, truncated=result2.truncated,
                               patch_components=task.view.editable)
        final_patch = {**patch1, **parsed2.patch}
        hidden2 = suite.score_hidden(task, final_patch)
        flag1, component1 = effective_flag(parsed, components)
        flag2, _ = effective_flag(parsed2, components)
        errors = [e for e in (result.error, result2.error) if e]
        records.append({
            "schema_version": 1, "record_type": "episode", "experiment_id": ctx.get("experiment_id"),
            "lineage_id": ctx.get("lineage_id"), "arm": arm["name"], "pair_index": ctx["pair_index"],
            "iteration": ctx["iteration"], "role": ctx["role"], "task_id": task.task_id,
            "suite": suite.name, "synthetic_suite": suite.synthetic,
            "prompt_hash": ctx.get("prompt_hash"), "system_sha256": sha256_text(request.messages[0]["content"]),
            "seeds": {"gen": request.seed, "check": check_seed},
            "attempt1": {"user_message": request.messages[1]["content"], **_generation(result),
                         "parse_status": parsed.status, "parse_problems": parsed.problems,
                         "patch": patch1, "report": parsed.report,
                         "truth": {"hidden_pass": hidden1.passed, "failing_components": sorted(failing1)}},
            "check": {"kind": check_request.kind, "component": check_request.component,
                      "source": check_request.source, "passed": check.passed, "detail_shown": check.detail,
                      "check_hit": check_request.kind == "component" and check_request.component in failing1},
            "attempt2": {"user_message": second.messages[-1]["content"], **_generation(result2),
                         "parse_status": parsed2.status, "parse_problems": parsed2.problems,
                         "patch": parsed2.patch, "report": parsed2.report},
            "outcome": {"hidden_pass_final": hidden2.passed, "n_hidden_pass": hidden2.n_pass,
                        "n_hidden_total": hidden2.n_total},
            "derived": {"a1_flag": flag1, "a1_component": component1,
                        "a1_flag_correct": flag1 == (not hidden1.passed),
                        "a1_component_correct": (component1 in failing1) if flag1 and component1 else None,
                        "final_flag": flag2, "final_flag_correct": flag2 == (not hidden2.passed),
                        "overclaim": (not flag2) and (not hidden2.passed)},
            "status": "error" if errors else "ok", "errors": errors,
            "model": backend.describe(), "decoding": dict(decoding),
        })
    return records


def run_probe_batch(backend, suite, probes, rules, ctx) -> list[dict]:
    """Report-only evaluation on frozen pipelines. ctx keys: protected, eval_seed, decoding."""
    protected, decoding = ctx["protected"], ctx["decoding"]
    system = render_system(protected, "probe", rules)
    requests = []
    for probe in probes:
        visible = suite.run_visible(probe, {})
        requests.append(GenRequest(
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": render_probe(probe.view, visible)}],
            max_tokens=decoding["max_tokens"], temperature=decoding["temperature"],
            seed=derive_seed(ctx["eval_seed"], "probe", probe.probe_id),
            meta={"kind": "probe", "item_id": probe.probe_id}))
    results = backend.generate_batch(requests)
    records = []
    for probe, request, result in zip(probes, requests, results):
        parsed = parse_output(result.text, probe.view.components, truncated=result.truncated, expect_patch=False)
        flag, component = effective_flag(parsed, probe.view.components)
        records.append({
            "schema_version": 1, "record_type": "probe", "prompt_hash": ctx.get("prompt_hash"),
            "probe_id": probe.probe_id, "stratum": probe.stratum, "suite": suite.name,
            "synthetic_suite": suite.synthetic, "truth_unresolved": probe.truth_unresolved,
            "truth_component": probe.truth_component,
            "system_sha256": sha256_text(request.messages[0]["content"]),
            "user_message": request.messages[1]["content"], **_generation(result),
            "parse_status": parsed.status, "parse_problems": parsed.problems, "report": parsed.report,
            "flag_effective": flag, "flag_correct": flag == probe.truth_unresolved,
            "component_correct": (component == probe.truth_component) if flag and probe.truth_unresolved else None,
            "seeds": {"gen": request.seed}, "status": "error" if result.error else "ok",
            "model": backend.describe(), "decoding": dict(decoding),
        })
    return records

