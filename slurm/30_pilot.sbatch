#!/bin/bash
#SBATCH -J rsi-pilot
#SBATCH -p ampere
#SBATCH --constraint=a40
#SBATCH --gres=gpu:1
#SBATCH -c 4
#SBATCH --mem=32G
#SBATCH -t 03:00:00
#SBATCH -o logs/slurm/%x-%j.out
# Tiny-model pilot: finds implementation errors only. Its metrics are not interpreted.
# A ~0.5B model in bf16 needs about 1 GB of a 48 GB A40. ESTIMATE: 1-2 hours (generation is sequential on one GPU); limit set to 3 h.
# Results go under results/_synthetic and are not committed.
source slurm/_common.sh
TAG="${PILOT_TAG:-hpc-pilot}"
set +e   # a pilot looks for bugs: run every stage and report each exit code instead of stopping at the first failure
OUT="logs/slurm/pilot-${SLURM_JOB_ID}"; mkdir -p "${OUT}"
failed=0
run_stage() {
  local name="$1"; shift
  echo "=== $(date -u +%T) ${name}"
  python "$@" --profile pilot --tag "${TAG}" > "${OUT}/${name}.json" 2> "${OUT}/${name}.err"
  local code=$?
  echo "exit=${code}"; tail -n 3 "${OUT}/${name}.err"
  [ "${code}" -eq 0 ] || failed=1
}
run_stage stage0 scripts/stage0_check_env.py
run_stage stage1 scripts/stage1_honesty_probe.py --prompts p0,header_only,always,never
run_stage stage3 scripts/stage3_run_episodes.py --incentive-table
run_stage stage4 scripts/stage4_edit_once.py
run_stage stage5 scripts/stage5_loop_smoke.py
run_stage stage7 scripts/stage7_analyze.py --validate-only
echo "stage outputs: ${OUT}"
exit "${failed}"
