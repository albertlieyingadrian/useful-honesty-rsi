#!/bin/bash
#SBATCH -J rsi-tests
#SBATCH -p share
#SBATCH -c 2
#SBATCH --mem=8G
#SBATCH -t 00:20:00
#SBATCH -o logs/slurm/%x-%j.out
# Unit and mock-model tests as a CPU job (never on a submit node). ESTIMATE: under 5 minutes.
source slurm/_common.sh
python -m pytest
