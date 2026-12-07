#!/bin/bash
#SBATCH -J rsi-experiment
#SBATCH -p ampere
#SBATCH --constraint=a40
#SBATCH --gres=gpu:1
#SBATCH -c 4
#SBATCH --mem=48G
#SBATCH -t 12:00:00
#SBATCH --array=0-7%4
#SBATCH -o logs/slurm/%x-%A_%a.out
# One seed pair per array task; both arms run in the same task so they share one GPU and one server.
# DO NOT SUBMIT before the gates in docs/protocol.md pass and the team has filled the "main" profile.
# The runner resumes from write-once records, so a resubmitted task continues where it stopped.
# TIME LIMIT IS A PLACEHOLDER: set it from the throughput measured in stage 3.
# Check that the model fits the GPU: a 7B model in bf16 is about 15 GB of weights; a 14B model about 30 GB.
source slurm/_common.sh
MODEL="${MODEL:?set MODEL to the model id or local directory chosen by the team}"
[ -d "${MODEL}" ] && require_gpu_fits "${MODEL}"
start_llm_server "${MODEL}"     # UNVERIFIED on this cluster
python scripts/stage6_run_experiment.py --profile main --tag main --mode lineage --pair-index "${SLURM_ARRAY_TASK_ID}"
