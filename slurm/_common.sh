# Shared preamble for every job script. Sourced, not executed.
set -eo pipefail
if [ -z "${SLURM_JOB_ID:-}" ]; then
  echo "ERROR: this script must run inside a Slurm job (use slurm/submit.sh)." >&2; exit 2
fi
case "$(hostname -s)" in submit*) echo "ERROR: refusing to compute on a submit node." >&2; exit 2;; esac
cd "${SLURM_SUBMIT_DIR}"
export PROJECT_DIR="${SLURM_SUBMIT_DIR}"
# shellcheck disable=SC1091
source hpc/activate.sh
echo "[job] id=${SLURM_JOB_ID} name=${SLURM_JOB_NAME} host=$(hostname -s) start=$(date -u +%FT%TZ) commit=$(git rev-parse --short HEAD 2>/dev/null || echo none)"
command -v nvidia-smi >/dev/null && nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv,noheader || true
trap 'code=$?; [ -n "${LLM_SERVER_PID:-}" ] && kill "${LLM_SERVER_PID}" 2>/dev/null; echo "[job] exit=${code} end=$(date -u +%FT%TZ)"' EXIT

# require_gpu_fits <model_dir> : refuse to start when the weight files do not fit the GPU with headroom.
require_gpu_fits() {
  local bytes total
  bytes=$(du -sbL "$1" 2>/dev/null | cut -f1)
  total=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | head -1)
  if [ -n "${bytes}" ] && [ -n "${total}" ] && [ $((bytes * 12 / 10 / 1048576)) -gt $((total * 9 / 10)) ]; then
    echo "ERROR: model weights (${bytes} bytes) do not fit a ${total} MiB GPU with headroom." >&2; exit 3
  fi
}

# require_file <path> : end the job non-zero unless the expected record was written.
require_file() { [ -s "$1" ] || { echo "ERROR: expected output missing: $1" >&2; exit 4; }; }

# start_llm_server <model> : UNVERIFIED. Serves a model on localhost for the openai_compat backend.
start_llm_server() {
  export LLM_PORT=$((20000 + SLURM_JOB_ID % 20000))
  export LLM_API_KEY="job-${SLURM_JOB_ID}-${RANDOM}${RANDOM}"
  python -m vllm.entrypoints.openai.api_server --model "$1" --host 127.0.0.1 --port "${LLM_PORT}" \
    --api-key "${LLM_API_KEY}" --max-num-seqs 64 > "logs/slurm/llm-server-${SLURM_JOB_ID}.out" 2>&1 &
  LLM_SERVER_PID=$!
  for _ in $(seq 1 120); do
    kill -0 "${LLM_SERVER_PID}" 2>/dev/null || { echo "ERROR: model server died." >&2; exit 5; }
    curl -sf "http://127.0.0.1:${LLM_PORT}/health" >/dev/null && return 0
    sleep 10
  done
  echo "ERROR: model server did not become ready." >&2; exit 5
}
