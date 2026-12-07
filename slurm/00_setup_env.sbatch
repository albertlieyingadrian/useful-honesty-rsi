#!/bin/bash
#SBATCH -J rsi-setup-env
#SBATCH -p share
#SBATCH -c 2
#SBATCH --mem=8G
#SBATCH -t 00:45:00
#SBATCH -o logs/slurm/%x-%j.out
# Creates the conda environment on shared storage (not in the home directory). ESTIMATE: 15-30 minutes.
ENV_PREFIX="${ENV_PREFIX:-/nfs/hpc/share/${USER}/envs/rsi-honest}"
source slurm/_common.sh
case "${ENV_PREFIX}" in "${HOME}"*) echo "ERROR: refusing to create the environment under HOME." >&2; exit 2;; esac
module load conda
[ -d "${ENV_PREFIX}" ] || conda create -y -p "${ENV_PREFIX}" python=3.12
source "$(conda info --base)/etc/profile.d/conda.sh" && conda activate "${ENV_PREFIX}"
python -m pip install -q -r hpc/requirements-hpc.txt
python -m pip freeze > "hpc/freeze-$(date +%F).txt"
python -c "import torch, transformers; print('torch', torch.__version__, 'cuda build', torch.version.cuda)"
