#!/bin/bash
# The only script meant to run on a submit node. It checks a few things and calls sbatch; it computes nothing.
# Usage: bash slurm/submit.sh slurm/<job>.sbatch [extra sbatch arguments]
set -euo pipefail
job="${1:?usage: bash slurm/submit.sh slurm/<job>.sbatch [sbatch args]}"; shift
[ -f "${job}" ] && [ -f pyproject.toml ] || { echo "ERROR: run this from the repository root." >&2; exit 2; }
mkdir -p logs/slurm
if grep -lq $'\r' "${job}" slurm/_common.sh hpc/activate.sh; then echo "ERROR: CRLF line endings found." >&2; exit 2; fi
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  if [ -n "$(git status --porcelain)" ]; then echo "ERROR: uncommitted changes; commit or stash first." >&2; exit 2; fi
  echo "submitting ${job} at commit $(git rev-parse --short HEAD)"
else
  echo "WARNING: not a git checkout (copied folder); runs will record no commit id." >&2
  echo "submitting ${job}"
fi
exec sbatch --chdir="${PWD}" "$@" "${job}"
