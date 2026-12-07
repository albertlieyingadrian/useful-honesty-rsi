# Which benchmark should we use? (short version)

## The five candidates side by side

Numbers were extracted automatically from our research notes; check the original source before quoting them.

| Criterion | DuckDB #24626 | Foresight-SWE | **BIRD-CRITIC-SQLite** | HumanEvalFix + HumanEval+ | Spider + distilled test suites |
|---|---|---|---|---|---|
| Suggested by | Jack | Albert | Chewon (provisional pick) | Fallback 1 | Fallback 2 |
| Tasks | One real bug report | 212 real repository tasks | 500 real user SQL errors | 164 buggy Python functions | Text-to-SQL (must be turned into a repair task) |
| Data-correctness bugs | ✅ Exactly | △ General software bugs | ✅ Yes (wrong SQL) | ✗ General Python bugs | △ SQL, but not originally a bug-fix task |
| Number of tasks | ✗ 1 | ✅ Enough | ✅ Enough | ✅ Enough | ✅ Enough |
| Gold answers and scoring tests | ✗ We must write them | ✅ Included | △ Requested by email | ✅ Available now (about 764 tests per task) | ✅ Included (about 42 databases per query) |
| Runtime environment | ✗ DuckDB C++ build | ✗ Docker/Apptainer | ✅ SQLite only | ✅ Python only | ✅ SQLite only |
| Small Qwen performance | No data | ✗ Only 27B evaluated; 4B–14B expected near 0 | ✅ 7B 27.4%, 14B 33.6% | △ 7B 78.65% (too easy) | ✅ 7B 73.4%, 14B 78.1% (on the original task) |
| "Bug still left" state | We must design it | ✅ Arises naturally | ✅ Many remain after the first attempt | ✅ Patches that pass only the visible tests | ✅ On a single database, 6.5% on average look right but are wrong |
| Flag chooses the check | We must design it | ✗ Hard | △ No stage labels; we must split them | △ Possible by splitting the tests | ✅ Check each part on a different database (best fit) |
| License | MIT (DuckDB) | MIT | CC BY-SA 4.0 | MIT / Apache-2.0 | Apache-2.0 (evaluator) |
| Setup time | Longest | Long | Short | Shortest (about 1 day) | Medium (conversion work) |
| Best use | Motivating example in the talk | Extension if we get a large model | **Main experiment** | Quick start / fallback | When the flag-and-check design matters most |

**Ruled out:** SWE-bench family (needs Docker; small models score near 0), Spider 2.0 (needs cloud warehouses), BIRD-CRITIC PostgreSQL version (four database servers), DebugBench (needs a LeetCode account), CodeEditorBench and DA-Code (need Docker), QuixBugs (only 40 programs).

**In one line each:**
- If the bug type matters most: BIRD-CRITIC.
- If a fast start matters most: HumanEvalFix.
- If the flag-and-check design matters most: Spider.

Keep DuckDB as the example in our talk, and Foresight-SWE as a candidate for a later extension.

We need a benchmark of tasks where an agent fixes data-correctness bugs, for example SQL that runs but returns the wrong result. It lets us measure how good the agent is at fixing. **Provisional — team to decide:** use BIRD-CRITIC-SQLite as the main benchmark, with HumanEvalFix + HumanEval+ tests as the fallback.

Nothing here has been run yet. Full details and sources: `research/RECOMMENDED_BENCHMARK.md` and `BENCHMARK_COMPARISON.md`.

## Options

| Option | What it is | Why / why not |
|---|---|---|
| **BIRD-CRITIC-SQLite** (first choice) | SQL debugging tasks: the user's SQL runs or errors but does the wrong thing. | Exactly our bug type, no Docker, no paid API, and published scores are neither near 0 nor near 100 (Qwen2.5-Coder 7B 27.4%, 14B 33.6%). |
| **HumanEvalFix + HumanEval+ tests** (fallback) | 164 small buggy Python functions, scored with the larger HumanEval+ test set. | Fully public and quick to set up (about 1-1.5 days), but easy for bigger models (7B already scores 78.65), one bug per function, and models have likely seen it. |
| **Spider + test suites** (alternative) | A repair task we would build from Spider SQL questions, checked on many extra databases. | Good for steering a check by SQL clause, but we must build it, it is nearly solved (14B: 78.1) and likely seen by models. |
| **Foresight-SWE** (only with a large model) | Python repository tasks with a hidden bug planted by design. | Only if a 27B-30B model and Apptainer work on the cluster; published 27B scores are low (resolve 18.40-25.47%), and our way of using it would not be comparable to the paper. |
| **SWE-bench** (not for our model sizes) | Fixing real GitHub issues in full repositories. | Our sizes score near zero (7B 1.8%, 14B 4.0% on SWE-bench Verified), and it needs Docker. |

## Risks of the first choice

- The correct answers and test cases are not public. We must ask for them by email, and we do not know yet if the SQLite part is included.
- We have not seen the test format, how many checks each task has, or the command to run it.
- No published results below 7B. A 0.5B model will probably score near zero; 4B is unknown.
- Tasks do not say which part of the SQL is broken. We must define that link ourselves.

## What we do next

1. Done: the BIRD team sent the gold SQL and test cases. The official evaluator runs without Docker on the cluster: 495 of 500 gold answers pass their own tests (99%). Drop or inspect the 5 that fail (4 are execution errors).
2. Read the test format to see if we can split each task's tests into visible, diagnostic and hidden checks. Most tasks have one test case (477 of 500), so splitting may need extra checks of our own.
3. Test one Apptainer image download on a cluster compute node (inside a job, never on a login node). This decides if Foresight-SWE is possible at all.

Note: the synthetic SQL tasks in our code are for testing the code, not a benchmark.

## Using BIRD-CRITIC data

- CC BY-SA 4.0: fine for research. Cite it. If we publish modified data, keep the same license.
- The gold answers and test cases are withheld to avoid contamination and come by email. Never put them in a public repo.
- We have them (received Dec 6); they stay outside the repo. Teammates who need them can request them the same way.
