#!/bin/bash
#SBATCH -J rsi-env-check
#SBATCH -p ampere
#SBATCH --constraint=a40
#SBATCH --gres=gpu:1
#SBATCH -c 4
#SBATCH --mem=16G
#SBATCH -t 00:15:00
#SBATCH -o logs/slurm/%x-%j.out
# Stage 0 on a GPU node. No research output. ESTIMATE: under 5 minutes.
source slurm/_common.sh
python -c "import torch; print('cuda available:', torch.cuda.is_available())"
python scripts/stage0_check_env.py --profile synthetic --tag hpc-env-check
