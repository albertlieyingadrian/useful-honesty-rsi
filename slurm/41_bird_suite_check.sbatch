#!/bin/bash
#SBATCH -J rsi-bird-suite
#SBATCH -p share
#SBATCH -c 2
#SBATCH --mem=16G
#SBATCH -t 02:00:00
#SBATCH -o logs/slurm/%x-%j.out
# Build and validate the BIRD-CRITIC task suite in both part modes (aspects = option B, clauses = option A).
# Needs data/bird_critic from 40_bird_critic_gold.sbatch. No model, no GPU. ESTIMATE: 10-40 minutes.
source slurm/_common.sh
python scripts/check_bird_suite.py --data-dir data/bird_critic
