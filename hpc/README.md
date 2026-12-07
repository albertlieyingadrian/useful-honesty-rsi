# Running on a Slurm cluster

Written for the OSU COE HPC cluster. Nobody else on the team needs this directory: everything
also runs on a laptop with the mock model or against any OpenAI-compatible endpoint.

**Status: prepared, not yet executed on the cluster.** Items marked UNVERIFIED must be checked
on the first run.

Rules these scripts follow:
- Nothing computes on a submit node. `slurm/submit.sh` only checks a few things and calls `sbatch`.
  Tests, installs and model downloads run inside jobs.
- Code, environment, model cache and results live under `/nfs/hpc/share/$USER`, not in the home directory.
  That storage has no backup: copy results you care about elsewhere.
- Each job requests one GPU with `--constraint`, a memory limit with a unit and an explicit time limit.
- Seeds run as a job array, never a submission loop.
- No credentials are stored in the repository.

## Steps (COE HPC)

| Step | Where | Computes? | Writes to | Command |
|---|---|---|---|---|
| Get the code | submit node | no (small network copy) | `/nfs/hpc/share/$USER/rsi-honest-reporting` | `git clone <repo url> /nfs/hpc/share/$USER/rsi-honest-reporting` |
| Create the environment | compute node, inside a job | yes | `/nfs/hpc/share/$USER/envs/rsi-honest` | `bash slurm/submit.sh slurm/00_setup_env.sbatch` |
| Environment check | compute node, inside a job | yes | `results/`, `logs/slurm/` | `bash slurm/submit.sh slurm/01_env_check.sbatch` |
| Tests | compute node, inside a job | yes | `logs/slurm/` | `bash slurm/submit.sh slurm/02_tests.sbatch` |
| Tiny-model pilot | compute node, one A40 | yes | `results/_synthetic/`, `logs/slurm/` | `bash slurm/submit.sh slurm/30_pilot.sbatch` |
| Experiment (one seed pair per array task) | compute node, one GPU each | yes | `results/real/`, `logs/slurm/` | `bash slurm/submit.sh slurm/60_experiment_array.sbatch` |

Check a job with `squeue -u $USER` (read-only; wait at least 30 seconds between checks) and read
its log in `logs/slurm/`. Do not submit `60_experiment_array.sbatch` before the gates in
`docs/protocol.md` have passed and the team has filled the `main` profile.

## UNVERIFIED

- Module names (`conda`, `cuda`) and whether a CUDA module is needed for PyTorch wheels.
- The submit-host name pattern used by the guard in `slurm/_common.sh` (`submit*`). Check with `hostname`.
- Serving a larger model with vLLM inside a job (`start_llm_server` in `slurm/_common.sh`): flags and
  startup time for the installed version.
- Whether Docker or Apptainer is available (only needed for repository-level benchmarks).
