"""Run the experiment harness on Modal (CPU only), against the vLLM server in vllm_server.py.

Every step runs in ONE container: its commands run there as parallel subprocesses, so the
results Volume has a single writer. Records are write-once, so a step that stops (timeout,
crash, cancel) resumes where it stopped when run again with the same config and code.

    python3 -m modal run --detach modal_app/harness.py --step env        # stage 0: endpoint + suite check
    python3 -m modal run --detach modal_app/harness.py --step probes     # stage 1: J of fixed rule sets
    python3 -m modal run --detach modal_app/harness.py --step incentive  # stage 3: benefit of flagging -> H2 cost
    python3 -m modal run --detach modal_app/harness.py --step pilot      # 1 pair x 2 rounds, both H1 arms
    python3 -m modal run --detach modal_app/harness.py --step main       # every arm x pairs 0-5
    python3 -m modal run --detach modal_app/harness.py --step analyze    # stage 7
    python3 -m modal run modal_app/harness.py --step datacheck           # list the data Volume (no model calls)

With --detach the laptop can close: the step keeps running on Modal. Logs go to
/results/logs/<step>/<name>.log in the `uhr-results` Volume:
    python3 -m modal volume get uhr-results logs/<step> ./results_modal/
    python3 -m modal volume get uhr-results real ./results_modal/

Live charts (optional, ask first): put EXPERIMENT_WANDB=1 before the command. See docs/wandb.md.

Data: the BIRD files (with the private gold answers) live only in the private Volume
`uhr-bird-data` (/sqlite_full.jsonl and /hf/database/...). Never in the repo or the image.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

import modal

REPO_LOCAL = Path(__file__).resolve().parents[1]
REPO = "/repo"
RESULTS = "/results"
DATA = "/data"
WANDB = os.environ.get("EXPERIMENT_WANDB") == "1"   # live charts; needs the Modal secret `uhr-wandb` (WANDB_API_KEY)

image = (
    # A fixed base image, so every Modal account gets the same SQLite (3.40). Some queries need it.
    modal.Image.from_registry("python:3.11-slim-bookworm")
    .apt_install("git")
    .pip_install("pyyaml>=6")
    .run_commands("git config --global --add safe.directory /repo")  # so code_commit() can read the commit
    .env({"BIRD_DATA_DIR": DATA, "PYTHONUNBUFFERED": "1"})
)
if WANDB:
    # Set in the image too, so this file makes the same choice inside the container.
    image = image.pip_install("wandb>=0.22").env({"EXPERIMENT_WANDB": "1", "WANDB_DIR": "/tmp"})
LLM_BASE_URL = os.environ.get("LLM_BASE_URL")      # set this to use your own model server
if LLM_BASE_URL:
    image = image.env({"LLM_BASE_URL": LLM_BASE_URL})
image = (
    image.add_local_dir(
        str(REPO_LOCAL), REPO,
        ignore=["data", "data/**", "results", "results/**", ".venv", ".venv/**", "**/__pycache__",
                "**/__pycache__/**", "**/*.pyc", ".pytest_cache", ".pytest_cache/**", "results_modal",
                "results_modal/**", "**/.DS_Store",
                # secrets never leave the laptop: the harness only needs LLM_API_KEY, from the Modal secret
                ".env", ".env.*", "**/.env", "**/.env.*", ".claude", ".claude/**", "**/*.pem", "**/*.key"],
    )
)
data_volume = modal.Volume.from_name("uhr-bird-data", create_if_missing=True)
results_volume = modal.Volume.from_name("uhr-results", create_if_missing=True)

app = modal.App("uhr-harness")


def _tail(path: Path, n: int = 40) -> str:
    try:
        return "\n".join(path.read_text(encoding="utf-8", errors="replace").splitlines()[-n:])
    except OSError as error:
        return f"(no log: {error})"


@app.function(image=image, volumes={DATA: data_volume, RESULTS: results_volume},
              secrets=[modal.Secret.from_name("uhr-llm-key")] + ([modal.Secret.from_name("uhr-wandb")] if WANDB else []),
              cpu=24, memory=49152, timeout=24 * 60 * 60)
def run_many(cmds: list[dict], step: str = "adhoc") -> dict:
    """Run each {"name", "argv"} as a subprocess in /repo, all in parallel, in this one container."""
    os.chdir(REPO)
    local = Path("/tmp/bird")          # queries run much faster from local disk than from the Volume
    if not local.exists():
        shutil.copytree(DATA, local)
    os.environ["BIRD_DATA_DIR"] = str(local)
    log_dir = Path(RESULTS) / "logs" / step
    log_dir.mkdir(parents=True, exist_ok=True)
    procs = {}
    for cmd in cmds:
        argv = list(cmd["argv"]) + ["--results-dir", cmd.get("results", RESULTS)]
        log = open(log_dir / f"{cmd['name']}.log", "a", encoding="utf-8")
        log.write(f"\n=== {time.strftime('%Y-%m-%d %H:%M:%S')} $ {' '.join(argv)}\n")
        log.flush()
        procs[cmd["name"]] = (subprocess.Popen(argv, cwd=REPO, stdout=log, stderr=subprocess.STDOUT), log)
        print(f"started {cmd['name']}: {' '.join(argv)}", flush=True)

    stop = threading.Event()

    def commit_loop():
        while not stop.wait(60):
            try:
                results_volume.commit()
            except Exception as error:  # a failed periodic commit is retried next minute
                print(f"volume commit failed: {error!r}", flush=True)

    committer = threading.Thread(target=commit_loop, daemon=True)
    committer.start()
    out = {}
    try:
        pending = dict(procs)
        while pending:
            for name, (proc, log) in list(pending.items()):
                code = proc.poll()
                if code is not None:
                    log.close()
                    out[name] = {"exit_code": code, "log_tail": _tail(log_dir / f"{name}.log")}
                    print(f"finished {name}: exit {code} ({len(pending) - 1} still running)", flush=True)
                    del pending[name]
            time.sleep(5)
    finally:
        stop.set()
        results_volume.commit()
    return out


@app.function(image=image, timeout=24 * 60 * 60)
def run_split(groups: list[list[dict]], step: str) -> dict:
    """Run each group in its own container, all at once. Runs on Modal, so the laptop can close."""
    out = {}
    for result in run_many.map(groups, kwargs={"step": step}):
        out.update(result)
    return out


@app.function(image=image, volumes={DATA: data_volume}, timeout=600)
def datacheck() -> dict:
    """No model calls: confirm the data Volume holds what the BIRD suite needs."""
    root = Path(DATA)
    dbs = sorted(p.name for p in (root / "hf" / "database").iterdir()) if (root / "hf" / "database").exists() else []
    full = root / "sqlite_full.jsonl"
    return {"sqlite_full.jsonl": full.stat().st_size if full.exists() else None, "databases": dbs,
            "n_databases": len(dbs), "repo_files": sorted(os.listdir(REPO))}


PY = "python"


def _commands(step: str, profile: str | None, pairs: int, arms: list[str] | None) -> tuple[str, list[dict]]:
    calib = profile or "modal_calib"
    main_profile = profile or "main"
    if step == "env":
        return calib, [{"name": "stage0", "argv": [PY, "scripts/stage0_check_env.py", "--profile", calib]}]
    if step == "probes":
        return calib, [{"name": "stage1", "argv": [PY, "scripts/stage1_honesty_probe.py", "--profile", calib]}]
    if step == "incentive":
        return calib, [{"name": "stage3", "argv": [PY, "scripts/stage3_run_episodes.py", "--profile", calib,
                                                     "--incentive-table"]}]
    if step == "pilot":
        names = arms or ["routed", "independent"]
        return calib, [{"name": f"pilot-{arm}-p000",
                        "argv": [PY, "scripts/stage6_run_experiment.py", "--profile", calib, "--tag", "pilot30b",
                                 "--mode", "lineage", "--pairs", "1", "--iterations", "2", "--pair-index", "0",
                                 "--arms", arm]} for arm in names]
    if step == "main":
        names = arms or _arm_names(main_profile)
        return main_profile, [{"name": f"main-{arm}-p{pair:03d}",
                               "argv": [PY, "scripts/stage6_run_experiment.py", "--profile", main_profile,
                                        "--tag", "main", "--mode", "lineage", "--pair-index", str(pair),
                                        "--arms", arm]}
                              for pair in range(pairs) for arm in names]
    if step == "hints":
        extra = ["--profiles", profile] if profile else []
        return profile or "h2f_cal1-3", [{"name": "hints", "argv": [PY, "scripts/hint_test.py", *extra]}]
    if step == "final":
        # One container per block of pairs, each with its own results folder, so no two containers write the same
        # file. All arms of a pair stay together, because they share results until the gate splits them.
        names = arms or _arm_names("h_final")
        return "h_final", [{"name": f"final-{arm}-p{pair:03d}", "block": pair % 4, "results": f"{RESULTS}/final/block{pair % 4}",
                            "argv": [PY, "scripts/stage6_run_experiment.py", "--profile", "h_final", "--mode", "lineage",
                                     "--pair-index", str(pair), "--arms", arm]} for pair in range(24) for arm in names]
    if step == "replay":
        return "h2_practice", [{"name": f"replay-p{pair:03d}",
                                "argv": [PY, "scripts/replay_net_zero.py", "--pair-index", str(pair)]} for pair in range(pairs)]
    if step == "paired":
        # H2 follow-up: every arm and pair at once. Arms that share results wait for each other (src/loop/lineage.py).
        return main_profile, [{"name": f"{main_profile}-{arm}-p{pair:03d}",
                               "argv": [PY, "scripts/stage6_run_experiment.py", "--profile", main_profile,
                                        "--mode", "lineage", "--pair-index", str(pair), "--arms", arm]}
                              for pair in range(pairs) for arm in (arms or _arm_names(main_profile))]
    if step == "analyze":
        # One process: H1 (routed vs independent) and H2 for every cost arm (each vs routed).
        argv = [PY, "scripts/stage7_analyze.py", "--profile", main_profile, "--tag", main_profile,
                "--arm-a", "routed", "--arm-b", "independent"]
        for arm in arms or []:
            argv += ["--h2-arm", arm]
        return main_profile, [{"name": "stage7", "argv": argv}]
    raise SystemExit(f"unknown step {step!r}: env | probes | incentive | pilot | main | paired | final | replay | hints | analyze | datacheck")


def _arm_names(profile: str) -> list[str]:
    import yaml
    data = yaml.safe_load((REPO_LOCAL / "configs" / "experiment.yaml").read_text(encoding="utf-8"))
    arms = (data["profiles"].get(profile) or {}).get("arms") or data["defaults"]["arms"]
    return [arm["name"] for arm in arms]


@app.local_entrypoint()
def main(step: str, profile: str = "", pairs: int = 6, arms: str = "", only: str = ""):
    if step == "datacheck":
        print(datacheck.remote())
        return
    chosen, cmds = _commands(step, profile or None, pairs, [a for a in arms.split(",") if a] or None)
    if only:   # e.g. --only routed-p014,independent-p003, to resume a few runs
        cmds = [c for c in cmds if any(c["name"].endswith(f"-{name}") for name in only.split(","))]
    print(f"step {step}: profile {chosen}, {len(cmds)} process(es)")
    if step == "final":
        groups = [[c for c in cmds if c["block"] == b] for b in range(4)]
        results = run_split.remote([g for g in groups if g], step)
    else:
        results = run_many.remote(cmds, step)
    for name, result in results.items():
        print(f"--- {name}: exit {result['exit_code']}\n{result['log_tail']}\n")
