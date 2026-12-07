"""Static checks of the cluster scripts. They are never executed by the tests."""
import re
from pathlib import Path

from src.loop.setup import REPO_ROOT

JOBS = sorted((REPO_ROOT / "slurm").glob("*.sbatch"))
SHELL = JOBS + [REPO_ROOT / "slurm" / "_common.sh", REPO_ROOT / "slurm" / "submit.sh", REPO_ROOT / "hpc" / "activate.sh"]


def test_job_scripts_exist_and_use_lf_line_endings():
    assert len(JOBS) >= 5
    for path in SHELL:
        assert b"\r" not in path.read_bytes(), path.name


def test_every_job_has_limits_log_path_and_the_common_preamble():
    for path in JOBS:
        text = path.read_text(encoding="utf-8")
        assert "#SBATCH -t " in text, path.name
        assert re.search(r"#SBATCH --mem=\d+G", text), path.name
        assert "#SBATCH -o logs/slurm/" in text, path.name
        assert "source slurm/_common.sh" in text, path.name
        assert "--nodelist" not in text and "preempt" not in text, path.name
        if "--gres=gpu" in text:
            assert "--constraint=" in text, path.name


def test_common_preamble_refuses_to_run_outside_a_job_or_on_a_submit_node():
    text = (REPO_ROOT / "slurm" / "_common.sh").read_text(encoding="utf-8")
    assert "SLURM_JOB_ID" in text and "submit*" in text


def test_submit_script_only_submits():
    text = (REPO_ROOT / "slurm" / "submit.sh").read_text(encoding="utf-8")
    assert "exec sbatch" in text and "python " not in text and "pip install" not in text and "pytest" not in text


def test_referenced_scripts_exist_and_no_secrets_or_usernames():
    for path in SHELL:
        text = path.read_text(encoding="utf-8")
        for token in text.split():
            if token.startswith("scripts/") and token.endswith(".py"):
                assert (REPO_ROOT / token).exists(), token
        # No hard-coded secret: no long literal assigned to a key, token or password variable.
        # (slurm/_common.sh builds a random per-job key at run time, which is allowed.)
        assert not re.search(r"(api_key|token|password|secret)\w*\s*=\s*[\"']?[A-Za-z0-9_\-]{20,}", text, re.I), path.name
        assert "sk-" not in text and "hf_" not in text, path.name
        assert not re.search(r"/nfs/hpc/share/(?!\$\{USER\})", text), path.name
