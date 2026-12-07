#!/bin/bash
#SBATCH -J rsi-bird-gold
#SBATCH -p share
#SBATCH -c 4
#SBATCH --mem=16G
#SBATCH -t 02:00:00
#SBATCH -o logs/slurm/%x-%j.out
# BIRD-CRITIC SQLite, step 1 and 3 of the BIRD team's instructions, without Docker:
# download the public tasks and databases (about 1.8 GB, CC BY-SA 4.0), merge them with the gold answers,
# and run the official evaluator in gold mode (gold SQL should pass its own tests).
# The gold file data/bird_critic/gt/sqlite_sol.jsonl must be copied in beforehand; it is private.
# ESTIMATE: 20-60 minutes. Writes only under data/bird_critic/ in the project.
source slurm/_common.sh
DATA="${PROJECT_DIR}/data/bird_critic"
mkdir -p "${DATA}/hf/database"
require_file "${DATA}/gt/sqlite_sol.jsonl"
HF="https://huggingface.co/datasets/birdsql/bird-critic-1.0-sqlite/resolve/main"
for f in sqlite-00000-of-00001.jsonl $(for n in california_schools card_games codebase_community debit_card_specializing erolp esophageal european_football_2 financial formula_1 global_atlas spotify student_club superhero thrombosis_prediction toxicology; do echo "database/$n/${n}_template.sqlite"; done); do
  [ -s "${DATA}/hf/$f" ] || { mkdir -p "$(dirname "${DATA}/hf/$f")"; curl -sSfL --retry 3 -o "${DATA}/hf/$f" "${HF}/$f"; }
done
[ -d "${DATA}/repo" ] || git clone --depth 1 -q https://github.com/bird-bench/BIRD-CRITIC-1.git "${DATA}/repo"
python -m pip install -q tqdm
python scripts/build_bird_critic_sqlite.py --tasks "${DATA}/hf/sqlite-00000-of-00001.jsonl" \
  --schema "${DATA}/repo/baseline/data/sqlite_schema.jsonl" --sol "${DATA}/gt/sqlite_sol.jsonl" --out "${DATA}/sqlite_full.jsonl"
cd "${DATA}/repo/evaluation/src"
python wrapper_evaluation_sqlite.py --jsonl_file "${DATA}/sqlite_full.jsonl" --mode gold --num_threads 4 \
  --logging false --db_dir "${DATA}/hf/database" | tail -n 25
require_file "${DATA}/sqlite_full_simple_report.txt"
