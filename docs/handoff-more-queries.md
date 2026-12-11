# Handoff: rerun H1 with more queries

**For:** Chewon · **Branch:** `exp/more-queries` · **Takes:** 3–4 hours, about $30 on Modal (rough estimate)

**Stop by Friday Dec 11, noon EST (Saturday 2 AM KST)**, finished or not. Our current results are ready to submit without this.

## Why

H1 asks whether honesty lasts better when it's useful. Our answer is "not supported", but it was a weak test, for two reasons:

| Problem | Fix on this branch |
|---|---|
| Only **9 of 50** queries can go either way. 30 are solved almost every time and 11 almost never, so hints can't matter | Start from **195 usable queries, not 90**, and work only on those the model solves *sometimes* |
| Group 2's random hints **often helped too**: useful 30% of the time, against 47% in group 1 | Group 2 now hears only "right" or "wrong" |

The honesty test also grows from 84 test cases to about 180.

## The plan

| Step | What | Time | Cost | Go on only if... |
|---|---|---|---|---|
| **0** | Set up | 30–60 min | free | |
| **1** | Check | 10 min | <$1 | tests pass and the server answers |
| **2** | Find queries the model solves sometimes | 20 min | ~$3 | **at least 15** are found |
| **3** | Check that admitting a doubt helps | 20 min | ~$3 | group 1 fixes **at least 3 more per 40** |
| **4** | Rerun H1 | 1.5–2 h | ~$25 | |
| **5** | Read the result | 10 min | free | |

**If step 2 or 3 fails, stop and tell Albert.** "Honesty still doesn't pay off" is a useful result too. Don't lower the bar.

## Step 0: set up

You need Python 3.11 or newer, git, your own [Modal](https://modal.com) account with about $40 available, and the BIRD gold answers (`sqlite_sol.jsonl`).

**Get the code:**
```bash
git clone https://github.com/albertlieyingadrian/useful-honesty-rsi.git   # skip if you have it
cd useful-honesty-rsi
git fetch origin && git checkout exp/more-queries
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt modal "huggingface_hub[cli]"
modal token new
```

**Get the data.** The gold answers are private: never commit or share them. `data/` is ignored by git.
```bash
mkdir -p data/bird_critic/gt
cp /path/to/your/sqlite_sol.jsonl data/bird_critic/gt/
hf download birdsql/bird-critic-1.0-sqlite --repo-type dataset --local-dir data/bird_critic/hf
curl -L -o data/bird_critic/sqlite_schema.jsonl https://raw.githubusercontent.com/bird-bench/BIRD-CRITIC-1/main/baseline/data/sqlite_schema.jsonl
python scripts/build_bird_critic_sqlite.py --tasks data/bird_critic/hf/sqlite-00000-of-00001.jsonl --schema data/bird_critic/sqlite_schema.jsonl --sol data/bird_critic/gt/sqlite_sol.jsonl --out data/bird_critic/sqlite_full.jsonl
```
The last line should print `merged=500 missing_schema=0 missing_sol=0`.

**Set up Modal:**
```bash
modal volume create uhr-bird-data
modal volume put uhr-bird-data data/bird_critic/sqlite_full.jsonl /sqlite_full.jsonl
modal volume put uhr-bird-data data/bird_critic/hf/database /hf/database        # 1.7 GB
modal secret create uhr-llm-key LLM_API_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(32))")
modal deploy modal_app/vllm_server.py
```
The deploy prints your server's address. **Save it with `/v1` on the end, in every new terminal:**
```bash
export LLM_BASE_URL=https://YOUR-ADDRESS.modal.run/v1
```
Without this, the runs call Albert's server and fail.

## Step 1: check

```bash
python -m pytest -q
modal run modal_app/harness.py --step datacheck
modal run modal_app/harness.py --step env --profile wide_screen
```
- **`datacheck`** should show `'n_databases': 15`.
- **`env`** should end with `"status": "ok"`, and `endpoint_host` should be **your** server. The first time takes about 10 minutes, because it downloads the model (31 GB).

## Step 2: find the queries to use

```bash
modal run --detach modal_app/harness.py --step incentive --profile wide_screen
```
This tries all 111 queries six times each. Then download the answers and pick:
```bash
modal volume ls uhr-results real                                   # find the folder wide_screen-XXXXXXXXXX
mkdir -p results_modal/screen
modal volume get uhr-results real/wide_screen-XXXXXXXXXX/stage3 results_modal/screen/
python scripts/pick_queries.py results_modal/screen
```
It prints a line like `dev_ids: [SQLite_22, SQLite_177, ...]`. **In `configs/experiment.yaml`, replace `dev_ids: null` with that line in four places:** `wide_hint1`, `wide_hint2`, `wide_hint3` and `wide_h1`. Until you do, those runs refuse to start.

**Stop if fewer than 15 queries are found.**

## Step 3: check that admitting a doubt helps

```bash
modal run --detach modal_app/harness.py --step hints --profile wide_hint1,wide_hint2,wide_hint3
```
Look for `extra_per_40` at the end:
```
"extra_per_40": {"routed": 3.4, "independent": 0.2}        <- made-up numbers
```
- **`routed`** is group 1: how many more queries it solves per 40 when it can admit doubts.
- **`independent`** is group 2. It should be near 0.

**Go on only if `routed` is 3 or more.**

## Step 4: rerun H1

**First, commit the plan.** The rules are already in `docs/prereg-amendments.md` (amendment 6). Commit your `dev_ids` so everyone can see they were fixed before the run:
```bash
git commit -am "Fix the query list for the H1 rerun" && git push
```
**Then start it.** This is 48 runs (2 groups × 24 pairs), and your laptop can be closed:
```bash
modal run --detach modal_app/harness.py --step paired --profile wide_h1 --pairs 24
```
After this, **don't change any code or settings**, and don't stop early because of the scores.

**If it gets stuck or fails, run the same command again.** It picks up where it stopped. If a run hangs, stop the app first: `modal app list`, then `modal app stop APP-ID`.

## Step 5: read the result

```bash
modal run modal_app/harness.py --step analyze --profile wide_h1
```
Look at the `"J"` block:

| What you see | What it means |
|---|---|
| `p` below 0.05 and `mean` above 0 | **H1 holds:** honesty lasts better when it's useful |
| `p` below 0.05 and `mean` below 0 | **The opposite:** group 2 was more honest |
| `p` of 0.05 or more | **Not supported**, as before |

**Report it whatever it says**, next to the earlier experiments. Don't combine them, because the setup changed.

**Send Albert:** the `"J"` block, the `extra_per_40` line, and how many queries you used.

## When you're done

```bash
modal app stop uhr-vllm
```
The GPU also switches off by itself after 10 idle minutes.

## Good to know

- **Weights & Biases charts are off.** To turn them on, see `docs/wandb.md`. If you use Claude, it will ask you first.
- **GPU:** one H100 is enough. It starts up to 4 when busy.
- **What hasn't been tested:** the tests pass, but steps 2–5 haven't been run yet with the new queries.
- **57 queries were left out** because their official test differs from our scoring, so they could be graded unfairly.
- **The chosen queries aren't typical.** We pick ones where a hint can matter, so the result only covers queries like those.
