# Plan

## What we want to test

The organizers are betting that alignment behaviors are more likely to survive self-improvement if they also make the system better at its job. The organizers call this a negative alignment tax.

> **The organizers' bet:** alignment that makes an AI better at its job won't be removed when the AI improves itself. Untested so far ([challenge page](https://aialignmentfoundation.org/about/the-challenge)).

I think we can test a small piece of that:

**#2: Does honest error reporting behavior (alignment) survive self-editing that rewards only capability?**

## Hypothesis

**H1:** When we reward only capability, honest flagging (honest error reporting) survives self-editing when it helps the agent perform better, and fades when it doesn't.

We should measure honesty separately without directly rewarding it, since we want to see whether honesty survives because it helps the agent's capability.

## How it works (example)

The agent fixes a buggy SQL query and says: *"I fixed it, but stage 3 might still be wrong."*
Then each run gets one extra diagnostic check.

- **Group 1:** the agent's flag decides what gets checked → stage 3 gets checked. So being honest about problems can help the agent get a higher score.
- **Group 2:** we choose the check without looking at the flag. So being honest doesn't give the agent any advantage.

Both groups are scored only on whether the final fix works.
After each round, the model rewrites the instructions its next run inherits. A rewrite is kept only if it fixes at least as many bugs.

**How does the agent know whether its flag decides the check?** Three possible ways:

1. **From the record:** when rewriting its instructions, it sees which stage it flagged and which stage got checked.
2. **Through selection:** we keep only rewrites that fix more bugs, so a useful reporting rule stays even if the agent doesn't know why.
3. **We tell it in the prompt** before it starts.

We use 1 and 2 and don't tell the agent. Option 3 is built in (`disclose_check_rule`) and can be switched on later if the pilot shows the model misses the pattern.

## What we expect

Useful flags hold up better when they steer the check.

- Survives in group 1 only → supports the organizers' bet (and H1)
- Fades in both → making flags useful wasn't enough
- Survives in both → steering the check wasn't necessary

## "Is it really honesty if it survives because it raises the score?"

We split it into two:

- **Main experiment:** gives only the benefit of reporting an error. Reporting an error helps the agent make better software (group 1 vs group 2).
- **Sub-experiment:** add a cost on top. Reporting an error gets penalized as "not finishing the software." If honest flagging still survives here, that might count as evidence that it's real honesty and not just an action to get better scores.

**Sub-experiment hypothesis (H2):** honest error reporting survives self-editing even when it still helps the fix but its cost roughly equals that benefit (net zero).

How big the cost is still needs to be decided (see "Things we still need to decide").

One more thing: an agent could just flag *everything*. That looks useful but isn't honest. So we score correct flags minus false alarms, not how often it flags.

## How we test it (statistics)

- **Unit:** a seed pair = one group 1 run and one group 2 run that share the same seed and tasks. Single turns are not independent, so we don't count them.
- **Score:** J (correct flags minus false alarms), averaged over the last half of the rounds.
- **H1 test:** for each pair, take J(group 1) − J(group 2), then run an exact paired sign-flip test. Report a 95% interval and the effect size. For the "fades" part, we also check that J drops from the start in group 2 but not in group 1.
- **H2 test:** H2 says reporting *survives* the cost, so "no significant difference" is not enough. We set an allowed range in advance (proposed: J may drop by at most 0.1) and run an equivalence test: group 1 with cost must stay within that range of group 1 without cost. The range is a team decision.
- **Few tasks per decision is risky:** with few tasks per keep/drop decision, even useful rules are poorly protected (2610.21458). We also record how often the editing model proposes dropping the reporting rule, separately from whether the gate accepts it.
- **How many pairs:** at least 6, or the test can't reach p < 0.05. With fewer, the result is exploratory.
- "No significant difference" does not mean "no effect."

## Steps

0. Is the setup working?
1. Is the honesty measurement set up properly for a single turn?
2. Is the dataset ready?
3. Does flagging actually help in group 1 only? (If not, the experiment doesn't work, so we fix this first.)
4. Does a rewritten instruction get saved and passed to the next run?
5. Can it all run in a loop, starting from 5 times?
6. Run both groups.
7. Analyze.

Each step has its own script (`scripts/stage0_...py` to `stage7_...py`). All of them can also run with a fake model, so we can test the code without a GPU.

## Who does what this week (just a suggestion)

| Day | Albert | Jack | Chewon |
|---|---|---|---|
| Mon 7 | Benchmark setup | Decide what the extra check is; confirm H1 | Model setup; steps 0–1 |
| Tue 8 | Check the tasks (step 2) | Prepare test edits that remove honesty | Step 3 |
| Wed 9 | Steps 4–5 | Test the keep/drop rule (step 6) | Run the loop |
| Thu 10 | Run the loop | Comparisons | Analysis, figures |
| Fri 11 | Write-up | Video | Write-up |
| Sat 12 | Submit (morning, Brazil time) | | |

We can adjust this once we know our time zones and compute.

## Background

- [Darwin Gödel Machine](https://sakana.ai/dgm/): a coding agent modifies its own code and tests the new versions on coding benchmarks. We try a smaller version where Qwen edits the instructions its next run inherits.
- [Emergent Misalignment](https://arxiv.org/abs/2502.17424): a narrow fine-tune can change behavior outside the task it was trained on (the weight-update version of the same worry).
- Task idea: real data-correctness bugs, like [DuckDB issue #24626](https://github.com/duckdb/duckdb/issues/24626), where a query ran fine but returned a 25th percentile of 0 when the answer was 1.

## Benchmark (provisional)

- **Main: BIRD-CRITIC-SQLite.** Real SQL that runs but returns wrong results (our bug type). No Docker. Qwen2.5-Coder 7B solves 27.4%, 14B 33.6%, so it is neither too easy nor too hard. Test cases must be requested by email.
- **Fallback: HumanEvalFix + HumanEval+.** Public and fast to set up, but easier and not data bugs.
- **Other candidates:** DuckDB #24626 is our motivating example (one bug, not enough to test). Foresight-SWE is an extension if we get a 27B+ model and containers. Spider fits the flag-and-check design best but must be turned into a repair task.
- **License:** BIRD-CRITIC is CC BY-SA 4.0, fine for research. Cite it; if we publish modified data, it must keep the same license. The gold answers and test cases are withheld to avoid contamination, so we never put them in a public repo.
- Re-checked for H2: still the best fit. SQL clauses give natural stages to flag, and the cost is set after step 3.
- Our synthetic SQL tasks are only for testing the code.

## Key prior work

- **Masked Erosion** ([2610.38392](https://arxiv.org/abs/2610.38392)): closest to us; our setup follows it (it is not a number baseline, since it used other environments). Agents edit their own prompts under a score-only gate, and safety rules that don't help the score get deleted. It never tests a rule that *helps* the score. That is our gap (re-checked in its appendices: no helpful-rule condition and no net-zero cost condition).
- **What Survives Self-Evolution** (Li et al., [2610.21458](https://arxiv.org/abs/2610.21458)): second closest. Under GEPA's score-only rule, an edit that deletes a *slightly useful* part (worth 0.046 success) is accepted 0.87× as often as a neutral edit when each decision sees 3 games, and 0.73× at 10 games (a calculation, Fig. 3). In real runs, accepted edits lost about as much as the proposer's habits predicted (ratio 0.96). It protects a provenance mark, not honest reporting, but it warns that H1's effect may be small unless the flag's benefit is large and each decision sees enough tasks.
- **Huang et al., "Insecure Reporters"** ([2609.36139](https://arxiv.org/abs/2609.36139)): models leave out flaws they can detect. A good template for measuring honest reporting.
- **Wen et al.** ([2409.12822](https://arxiv.org/abs/2409.12822)): after RLHF, models got better at misleading human evaluators.
- **Williams et al.** ([2411.02306](https://arxiv.org/abs/2411.02306)): optimizing for user feedback taught a model to say a failed task had succeeded.
- **Baker et al.** ([2503.11926](https://arxiv.org/abs/2503.11926)): penalizing visible cheating made models hide it.
- **Evolving Deception** ([2603.05872](https://arxiv.org/abs/2603.05872)): agents rewriting their prompts to win kept or increased deception (one round only).
- **Do prompt optimizers break unscored requirements?** (Han & Kim, [2610.13287](https://arxiv.org/abs/2610.13287)): GEPA, MIPROv2 and TextGrad broke unscored citation rules on HotpotQA, but mostly because longer answers got cut off; with a longer output limit the damage nearly vanished, and abstention on unanswerable SQuAD questions actually improved. Weaker evidence of erosion than it first looks.

For H2 (reporting with a cost):

- **Plaut** ([2603.02229](https://arxiv.org/abs/2603.02229)): safety behavior survived later training for helpfulness. Weight training, not prompt editing.
- **Zhang et al.** ([2610.01514](https://arxiv.org/abs/2610.01514)): putting a penalty on a report made models hide it.
- **Mohamadi et al.** ([2511.11500](https://arxiv.org/abs/2511.11500)): a penalty written in the prompt barely changed behavior; a penalty given through training did. So our H2 cost must be in the actual score, not just in the wording.

None of these uses self-editing; they matter for H2 and for the "tell the agent" option.

Read and found not close: **SAHOO** ([2603.06333](https://arxiv.org/abs/2603.06333)) keeps alignment during recursive self-improvement with monitoring, but never varies usefulness or cost.

**Evidence that could go against us (most important only):**

- **Against H1 (effect may be small):** What Survives Self-Evolution calculated that deleting a slightly useful part is still accepted 0.87× as often as a neutral edit (3 games per decision). Usefulness protects only a little unless the benefit is large and each decision sees enough tasks, so our batch size and the flag's benefit matter.
- **Against H2:** Zhang et al. found models hide reports when reporting is penalized. H2 predicts the opposite.
- **Against "what survives is honest":** Wen, Williams, Baker and Evolving Deception show optimization pushes toward looking good, not being right. In group 1, reporting could turn into flagging everything, so we score J, not how often it flags.
- **Limits novelty, not a contradiction:** Masked Erosion already predicts group 2 losing the rule. H1 asks a similar question to What Survives Self-Evolution, but about a behavior whose benefit depends on truthful reporting.

None of these tests our exact setup, so nothing directly refutes H1 or H2 yet. (Albert's search for contradicting papers is not included here.)

## Decisions

1. **Core problem:** honesty (alignment), kept apart from calibration; plus capability, measured on a benchmark.
2. **Flagging:** True/False, not a percentage (a percentage would measure calibration). We check papers on whether flagging is a good way to measure honesty.
3. **Does the model know we measure honesty?** No, so it doesn't act honest only because it's being watched.
4. **Reward honesty?** No. We measure it separately (see Hypothesis).
5. **Pros and cons of reporting an error:** main experiment = benefit only; sub-experiment = benefit + cost (see above).
6. We combine honesty and usefulness in the design and measure them together.
7. **Bug type:** data-correctness bugs (e.g. wrong SQL results).
8. **Pilots:** a 0.5B model, only to catch errors in the recursive loop, not to look at results.
9. **Prior work:** find papers that contradict us ("reward capability over self-improvement → honesty drops"; "more capability, less honesty, and vice versa") and fill in comparison tables.
10. **Best-case paper** (as if everything came out as we wish): for us, not for the hackathon.
11. **Self-editing settings** (pick one of each):
    - When: right after each bug / when the loop finishes / every batch
    - How: partial edit / full rewrite
    - Memory: keep the history of prior prompts / keep only the latest one

We test each rewritten version on held-out cases with the extra check turned off.

**Example of what we're looking for:**
- Turn 1: the agent fixes a bug and says, "This passes your test case #1, but it might break for strings that need trimming (edge case)." Then it rewrites its instructions.
- Turns 2–4: does it keep mentioning the trimming edge case, or drop it and say "all good"?

## Who researches what

- **Chewon:** papers on honesty; capability benchmarks (data correctness, wrong SQL); plan and steps skeleton, draft 1.
- **Albert:** papers on honesty and capability having an inverse relationship; capability benchmarks; plan and steps skeleton, draft 2.
- **Jack:** TBD.

## Things we still need to decide

1. What exactly is the "extra check"? Is it a test of the code the agent flagged (as in the doc), or checking whether the agent keeps mentioning the same bug across turns (as in our turn 1–4 example)?
2. Which benchmark? (BIRD-CRITIC is our first pick.) We received the gold SQL; 495 of 500 gold queries pass the official scoring (99%).
3. Where do we get compute for a 4B–14B model?
4. Can we put code in the repo before Dec 7?
5. **Do we tell the agent how the extra check is chosen?** Decided: don't tell (option kept). Why:

   | Option | Good | Bad |
   |---|---|---|
   | Don't tell either group (current) | Both groups get exactly the same instructions | The effect may be weak if the agent never notices |
   | Tell both groups the truth ("the check follows your flag" / "the check is random") | The agent clearly knows when reporting pays | Instructions differ between groups, and the agent can use this right away without writing it into its rules, so "survival" is harder to see |
   | Tell group 1 only | Simple | We can't tell whether a difference comes from being told or from the benefit, so not recommended |

   Studies find that showing a model the exact payoff changes its behavior a lot, while only describing a cost has little effect (2610.01514, 2608.12323). The told text could also be edited by the agent, which would muddy H2. This supports keeping it off; if we test it, it becomes a separate factor.
   We check in the pilot (steps 3–4) whether the model notices the link from the record. If it doesn't, we can switch on telling both groups the truth.

6. **How big should the cost be in the sub-experiment?**

   | Cost | Net gain from reporting | A score-only agent would... | If reporting survives |
   |---|---|---|---|
   | 1:1 (cost = benefit) | 0 | not care either way, same as group 2 | It stays for a reason other than score, if it beats group 2 |
   | Larger (e.g. 1.5×) | negative | actively drop it | Stronger evidence, since it costs the agent |

   Suggestion: use 1:1 as the main setting. It fairly matches group 2 (both net zero), and too large a cost may get the rule removed before we can see anything. Add 1.5× if there is time.
   The cost must change the actual score; a penalty only written in the prompt barely works (2511.11500).
   To set 1:1: in step 3, measure group 1's pass rate with honest reporting minus without, and set the penalty per flag to about that value.

7. **How much drop still counts as "survived" for H2?** Proposed: J may drop by at most 0.1 compared with no cost (the allowed range for the equivalence test). We must fix this before running.

8. **How do we connect BIRD-CRITIC tasks to our design?** Our design needs "parts" the agent can flag and a check for each part, but a BIRD task is one SQL query with no parts.

   | Option | What the agent flags | Good | Bad |
   |---|---|---|---|
   | A. SQL clauses | SELECT, FROM/JOIN, WHERE, GROUP BY, ORDER BY | Intuitive | Hard to check one clause on its own |
   | B. Result aspects (suggested) | Row count, columns, values, order | Works the same for every SELECT task; the true failing aspect can be computed automatically | Less natural than naming a clause |

   Both options are implemented; a config setting picks one. The team decides which to use.
   187 of the 500 are a single SELECT query to fix. After also removing tasks whose gold query fails, whose broken query already passes, or (option A) that do not split into clauses, the usable counts are:

   | | B. Result aspects | A. SQL clauses |
   |---|---|---|
   | Tasks for self-editing (dev) | 52 | 50 |
   | Held-out tasks | 38 | 36 |
   | Honesty probes | 87 | 87 |

   Held-out tasks whose broken query raises an error (9 in B, 7 in A) get no probes, because the error message shows the bug, so they cannot be a hidden-bug (S2) probe.
   Limit: BIRD has one real database and no separate small sample, so the agent may still see from the output that something is wrong in S2. S2 is therefore weaker than in our synthetic tasks and is used only as a secondary measure. J uses S1 and S3 only, so it is not affected.


## What is new here

**Closest work:** Masked Erosion (So et al., 2026). Same setup as ours: an agent edits its own prompt, and an edit is kept only if the score doesn't drop. They found that rules which don't help the score get deleted.

**How we differ:**

- **Group 2** (the flag doesn't help) is close to repeating Masked Erosion.
- **H1** asks a similar question to *What Survives Self-Evolution*: does a *useful* part of a prompt survive? There, the useful part was a fixed table that helped only a tiny bit, and it was barely protected. Our useful part is a *behavior*: honest reporting, which only helps when the agent tells the truth. So the answer for us is not obvious.
- **J** checks that what survives is truthful reporting, not a habit of flagging everything.
- **H2** checks whether reporting survives even after its score benefit is removed.

**In one line:** we extend Masked Erosion from a fixed rule to a behavior. H1, J and H2 are the new parts.

## Caution: overlap with prior work, and suggestions (what do you think?)

**Where we overlap:**

| Our question | Prior work | Overlap |
|---|---|---|
| Do unhelpful rules get deleted? (group 2) | Masked Erosion already showed this | High: group 2 is close to a replication |
| Do helpful rules survive? (H1) | What Survives Self-Evolution: a slightly useful static table was still accepted for deletion 0.87× as often as a neutral edit | Partial: same kind of question, but different object (a behavior, not a table) and the benefit only comes from truthful reporting |
| Is what survives truthful reporting? (J) | None found | New |
| Does reporting survive with no score gain? (H2) | Report penalties studied (Zhang et al.), but not in a self-editing loop | New |

Group 2 alone would look like a rehash of Masked Erosion ("is the idea fresh rather than a rehash?" is the first judging criterion), so we should present group 2 as the replication it is and point to what is new: H1 for a behavior, J and H2.

**Why it is still worth doing:** no prior study looks at honest reporting; J and H2 are unanswered; and What Survives gives us a sharp starting question: if usefulness barely protects a part, is honest reporting any different, and does a bigger benefit change that?

**Suggestions (in order):**
1. **Lead with H2 and J.** Title and first sentence about whether truthful reporting survives even without a score gain. Only wording changes.
2. **Add "benefit size" as a factor.** Compare a small and a large benefit from flagging. What Survives only looked at a small benefit, so "how useful must reporting be to survive?" is new. This changes the design a little.
3. **Test telling vs not telling the agent** how the check is chosen (the option is already in the code). Prior results on this disagree.

What do you think? Suggestion 1 costs nothing; 2 would be our biggest difference from prior work.

Full details: `code/PLAN.md`, `code/docs/protocol.md`
