# Source this file inside a job (never run it on a submit node for computation).
# All caches stay inside the project directory so the home quota is not used.
PROJECT_DIR="${PROJECT_DIR:-$PWD}"
ENV_PREFIX="${ENV_PREFIX:-/nfs/hpc/share/${USER}/envs/rsi-honest}"
module load conda 2>/dev/null || true
if [ -d "${ENV_PREFIX}" ]; then
  # shellcheck disable=SC1091
  source "$(conda info --base)/etc/profile.d/conda.sh" && conda activate "${ENV_PREFIX}"
fi
export HF_HOME="${PROJECT_DIR}/.cache/hf"
export HF_HUB_CACHE="${HF_HOME}/hub"
export TMPDIR="${PROJECT_DIR}/.tmp"
export PYTHONUTF8=1
mkdir -p "${HF_HOME}" "${TMPDIR}" "${PROJECT_DIR}/logs/slurm"
