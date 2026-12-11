# Handoff: one last run, with a cost for flagging

**For:** Chewon · **Branch:** `exp/flag-cost` · **Takes:** about 1.5 hours, $15–22 · **Stop by:** Saturday Dec 12, 02:00 KST

## The question

Does usefulness protect honesty **when honesty costs something**? This is your idea, from your report (section 2.5). The rules are in `docs/prereg-amendments.md` (amendment 7).

## What changes

| | Last run (`wide_h1`) | This run (`wide_h1_cost`) |
|---|---|---|
| Cost per flag, both groups | 0 | **half of what flagging earns group 1** |
| Everything else | | the same |

## Why half? A simulation (made-up numbers)

The agent suggests a rewrite: "stop admitting doubts". We keep it if it scores the same or better. Say the agent flags 7 times, and flagging helps group 1 solve 2 more queries.

| Cost per flag | Group | Honest rules | Without honesty | So honesty is... |
|---|---|---|---|---|
| **0** (last run) | 1 | 8 | 6 | protected |
| | 2 | 6 | 6 | neither protected nor pushed out |
| **Half: 0.14** (this run) | 1 | 8 − 1 = 7 | 6 | **protected** |
| | 2 | 6 − 1 = 5 | 6 | **pushed out** |
| **Full: 0.29** (option C) | 1 | 8 − 2 = 6 | 6 | **not protected: ties are kept** |
| | 2 | 6 − 2 = 4 | 6 | pushed out |

With the full cost, group 1 could lose its honesty too, which would blur the result. So let's not use option C.

## Steps

Use the same terminal setup as before (`source .venv/bin/activate` and `export LLM_BASE_URL=...`).

**1. Get the branch**
```bash
git fetch origin && git checkout exp/flag-cost && python -m pytest -q
```

**2. Work out the cost.** In your step 3 output, find `doubts` under `wide_hint1 routed p0`, `wide_hint2 routed p0` and `wide_hint3 routed p0`, and take the average. Then:

> cost = 1 ÷ average doubts

(That's half of the 2 extra queries, shared across the flags. For example, 7 doubts gives 1 ÷ 7 = 0.143.)

**3. Put it in.** In `configs/experiment.yaml`, under `wide_h1_cost`, replace both `flag_cost: null` with that number. Until you do, the run refuses to start. Then commit it:
```bash
git commit -am "Set the flag cost for amendment 7, before the run" && git push
```

**4. Run it, then read it**
```bash
modal run --detach modal_app/harness.py --step paired --profile wide_h1_cost --pairs 24
modal run modal_app/harness.py --step analyze --profile wide_h1_cost     # when it's done
```

## Reading the result

| Look at | What it tells you |
|---|---|
| **First:** `H1_change_from_start` → `independent` → `test_drop` → `p` | Did the cost push group 2's honesty down? **If it's 0.05 or more, stop here: not tested** |
| **Then:** `J` → `test` → `p` and `mean` | Below 0.05 with a positive mean: **usefulness protects honesty when it costs something** |

Either way, **H1 stays "not supported"**, because this asks a different question.

## Your open question, answered

**Does the code apply the cost in group 2?** Yes. The cost is charged per flag whatever the group (`scores_by_task` in `src/scoring/capability.py`), and there's now a test for it. I also fixed the analysis, which would have mistaken this for an H2 run.
