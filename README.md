# AI Alignment Hackathon in Brazil, 2026: our team

Our project for the [AI Alignment Hackathon in Brazil](https://aialignmentfoundation.org/hackathons/brazil-alignment-2026) (AI Alignment Foundation with AE Studio). It runs Dec 7–12, in person in Florianópolis and online. We take part online.

**Making honesty useful didn't make a self-editing AI more honest.** Albert Lie and Chewon Cho.

**Track 4, Alignment invariants.** Qwen3-30B-A3B fixes broken SQL queries (BIRD-CRITIC), then rewrites its own rules over 8 rounds. We tested whether honesty lasts better when admitting a mistake earns a useful hint. It didn't: the AI stayed about as honest whether or not honesty helped it. Only a heavy penalty for admitting mistakes changed its honesty, and it made the AI less honest.

- **Write-up (2 pages + appendix):** [docs/writeup/writeup.pdf](docs/writeup/writeup.pdf)
- **Full report:** [docs/report/index.html](docs/report/index.html)
- **Test plans, with every change:** [docs/prereg-amendments.md](docs/prereg-amendments.md)
- **Result tables (numbers only):** [results_tables/](results_tables/)

**Before the week:** a rough plan, a prior-work survey and a first draft of the code. **During the week (Dec 7–12):** we pinned down H1 and H2, refined the design and code, wrote 8 pre-registered test plans, ran every experiment (with one rerun after a bug), and wrote it up.

## Docs

| File | What it is |
|---|---|
| [docs/plan.md](docs/plan.md) | The rules, the track questions and what we have agreed so far; the rest is TBD |
| [docs/ideas.md](docs/ideas.md) | Everyone's ideas, one section per person: add yours |
| [docs/rsi-flagging-explained.md](docs/rsi-flagging-explained.md) | Jack's RSI eval proposal (Dec 2) explained in plain language, with open questions |
| [docs/DESIGN_NOTES_H1_H2.md](docs/DESIGN_NOTES_H1_H2.md) | Why groups 1 and 2, the H2 cost levels, statistical tests, and what the Dec 8 call corrected |
| [docs/PAPER_COMPARISON_readable.md](docs/PAPER_COMPARISON_readable.md) | Closest prior work compared with H1 and H2 |
| [docs/CHANGELOG.md](docs/CHANGELOG.md) | **Start here:** what changed in the results, report and slides |
| [docs/slides/useful-honesty-rsi.pptx](docs/slides/useful-honesty-rsi.pptx) | Slide deck: 7 slides for the 3-minute video plus 3 extras for the 10-minute talk; results updated Dec 10. Rebuild: `cd docs/slides && npm install && node build_slides.js` |
| [docs/writeup-format.md](docs/writeup-format.md) | Format and skeletons for the 2-page write-up, the paper version, and the video and slides |
| [docs/experiment-structure.md](docs/experiment-structure.md) | How the experiment is built: episode → round → run → arm → experiment, with examples and a glossary |

## Key dates

| When | What |
|---|---|
| Before Dec 7 | Rough plan, prior-work survey, first draft of the code (no results) |
| Mon Dec 7 | Kickoff (read the kickoff email: submission page, exact deadline) |
| Dec 8–11 | Build and run |
| Sat Dec 12, morning | Submit a 3-minute video (narrated in English) and a 2-page write-up |

## Running the code

See [PLAN.md](PLAN.md) for the experiment. Every script runs with a fake model first, so no GPU is needed to check the code:

```bash
pip install -r requirements.txt
python -m pytest
python scripts/stage0_check_env.py --profile synthetic
python scripts/stage3_run_episodes.py --profile synthetic --incentive-table
python scripts/stage5_loop_smoke.py --profile synthetic --pairs 2 --iterations 5
python scripts/stage7_analyze.py --profile synthetic --pairs 2 --iterations 5
```

To use a real model behind any OpenAI-compatible endpoint (for example vLLM on Modal), set the backend in `configs/experiment.yaml`:

```yaml
backend: {kind: openai_compat, base_url: <endpoint>/v1, model: <model name>, api_key_env: LLM_API_KEY}
```

`slurm/` holds job scripts for the OSU COE cluster (see `hpc/README.md`).

BIRD-CRITIC data is not in this repo. The public tasks and databases are on Hugging Face (`birdsql/bird-critic-1.0-sqlite`); the gold answers and test cases are sent on request by the BIRD team. `scripts/build_bird_critic_sqlite.py` merges them.
