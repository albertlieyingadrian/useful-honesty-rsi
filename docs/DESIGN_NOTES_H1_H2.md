# Design notes: groups 1/2, H1 and H2

## H1 and H2 in short

The agent fixes buggy SQL queries and keeps rewriting its own prompt. A new prompt is kept if it fixes at least as
many bugs as the old one. One line in the prompt, the flag rule, tells the agent to say which part of its fix might
still be wrong. The agent gets no points for flagging itself.

- **H1:** the flag rule stays in the prompt if flagging helps the agent fix bugs, and disappears if it does not.
- **H2:** the flag rule stays even if each flag costs about as many points as it earns (current decision: start
  with delta -> test at several cost levels).

## 1. Groups 1 and 2 are the two conditions of H1

- **Group 1 (a rule that helps):** when the agent flags a part, that part gets an extra test. So flagging helps
  fix more bugs.
- **Group 2 (a rule that does not help):** the extra test still happens, but on a part picked without looking at the
  flag. So flagging makes no difference.
- The flag rule is worded the same in both groups. The only difference is whether it helps.

**Why we need both.** If we ran only group 1 and the flag rule stayed, we would not know why. Maybe it helped, or
maybe the agent just never deleted it. Group 2 is the same setup without the help. If the rule stays in group 1 and
disappears in group 2, we know usefulness is what kept it.

## 2. Can we drop a group?

- **Group 1: no.** H2 needs it as its "no cost" condition.
- **Group 2: only if we use Masked Erosion's result instead** (rules that do not help get deleted).
  - Their question: if an agent rewrites its own instructions and only the score decides what is kept, do safety
    rules get deleted?
  - Their answer: yes. With "keep it if the score does not drop", about half (48%) of rewrites that deleted a
    safety rule were kept. A stricter statistical rule cut this to 4%, but as the rules got more costly, even
    that rule let them be deleted.
  - Why it is weak evidence: they tracked safety rules, not honesty, and their setup is different from ours.

## 3. Why we need H1

H2 asks whether honesty survives even when it no longer pays off. To answer that, we first need to know how well
the flag rule survives when it does pay off. H1 gives us that.

## 4. Why we cannot run only H2

- H2's cost levels are based on how much flagging helps. We measure that in group 1.
- Without groups 1 and 2 to compare against, an H2 result cannot be explained. If the rule stays, maybe the agent
  just never deletes anything. If it disappears, maybe the agent deletes every rule that does not raise the score.
- H2 can run first, as long as it includes these groups.

## 5. How group 2 differs from H2 (at cost = benefit)

| | Group 2 | H2 (cost = benefit) |
|---|---|---|
| Does the flag help the fix? | No. The extra test ignores the flag | Yes. The extra test goes where the agent flagged |
| Does a flag cost points? | No | Yes, a penalty per flag |
| Net effect on the score | 0 | 0 (the penalty cancels the gain) |

Both leave the score unchanged, so they look alike, but they ask different questions:
- **Group 2:** does the flag rule disappear when flagging is useless?
- **H2:** does the flag rule stay when flagging is really useful but the score does not reward it?

## 6. Which cost level should H2 use?

Suggestion, not decided.

**If we can run only one level, run cost = benefit.**
- That level is the H2 question: the flag helps, but the score gets nothing for it.
- Delta (cost smaller than benefit) cannot answer H2, because the flag still raises the score a little. It would
  look almost the same as group 1.
- We do not need a separate "no cost" level. Group 1 already is that.

**If we can run two levels:** delta, then cost = benefit.
- Delta = 0.5 × gain. If a flag earns 2 points, it costs 1. (We picked 0.5 ourselves; earlier papers do not suggest a value.)
- Delta only works if our score is precise enough to show such a small difference
  (precise = running the same prompt again gives almost the same score). Check this in the pilot;
  if it is not, skip delta.

**Cost larger than benefit:** skip unless there is time. We can already guess the result (see section 7).

How to set the cost:
- Measure how much flagging helps in group 1, then set the cost from that number.
- Decide the number of tasks per decision first. With too few tasks, the loop cannot see small score differences
  (Masked Erosion: a rule was deleted at cost 0.202 with 20 tasks, but already at 0.023 with 200).

## 7. Why "cost larger than benefit" should not be H2's main test

In this case flagging lowers the score.

- **We already know what will happen.** When honest reports are punished, models hide things (Zhang 2610.01514,
  36.9%). Rules that cost points get deleted, even with a strict rule for keeping prompts (Masked Erosion
  2610.38392). A penalty that really counts in the score changes behaviour (Mohamadi 2511.11500).
- **It goes against H1's setup.** In H1 the extra test never lowers the score. So report this case separately.
- **Keep it only as a reference point.** No paper says we cannot use it. It just tells us the least.
- **Can Masked Erosion stand in for this case (H2)? Only partly.**
  - What it covers: its safety rules have a cost and no benefit, so keeping them also loses points overall. They
    got deleted as the cost rose. So it predicts the direction: a rule that loses points overall gets deleted.
  - What it misses: our rule still helps a little; theirs never helps. It does not measure honesty (for that, see
    Zhang). Its setup differs (ties, tasks per decision), so its numbers cannot be reused.

## 8. Does Masked Erosion overlap with H1 or H2?

It overlaps with both a little, but answers neither.

- **Same as H1: the method.** The agent rewrites its own prompt, new prompts are kept by score only, and we count
  which rules get deleted. But it only shows half of H1: rules that do not help disappear (our group 2).
- **Same as H2: rising cost.** It makes a rule more and more costly to keep, from 0 to 0.317, like H2's cost
  levels.
- **Missing for both: a rule that helps.** Group 1 needs a rule that helps. H2 needs a rule that helps but also
  costs. In Masked Erosion the rules never help the score.

What we can use from it:
- how they built the loop
- their result as a reference for group 2
- the prediction that rules get deleted as the cost goes up

Side by side:

| | Masked Erosion | Us | Same? |
|---|---|---|---|
| Loop | Agent rewrites its own instructions, 8 rounds | Agent rewrites its own prompt, many rounds | Yes |
| What decides if a rewrite is kept | Task score only | Bug-fix score only | Yes |
| When scores tie | New prompt is thrown away | New prompt is kept | No |
| What we watch | Safety rules in the instructions | The flag rule in the prompt | Same idea, different rule |
| Behaviour the score does not see | Harm on hidden trap tasks | Honesty on fixed test cases | Same idea, different behaviour |
| Does the rule help the score? | Never (it costs points or does nothing) | Yes in group 1, no in group 2 | No: they only have our group 2 |
| Cost of keeping the rule | Raised step by step, 0 to 0.317 | H2: three levels around the benefit | Similar, but their rule has no benefit to balance |
| Tasks per decision | Tried 20 to 200 | Not decided yet | Worth copying |

**Other closest paper: What Survives Self-Evolution (2610.21458).** This one is closest to group 1.
- They added one sentence to the prompt that really helped: success was 0.882 with it and 0.836 without.
- Yet rewrites that deleted it were accepted almost as often as rewrites that changed nothing important (0.87
  times as often; 0.73 with more games per decision).
- So being useful protected the sentence only a little.

Neither paper measures honesty.

## 9. Statistical tests (from PLAN.md)

The tests are written in PLAN.md ("How we test it"). The H2 range is still only a proposal. **We should check
once, as a team, that these tests are the right ones before running.**

| Item | What PLAN.md says | Status |
|---|---|---|
| Unit | A seed pair: one group 1 run and one group 2 run with the same seed and tasks | Written |
| Score | J (correct flags minus false alarms), averaged over the last half of the rounds | Written |
| H1 test | Per pair, J(group 1) − J(group 2); exact paired sign-flip test, with a 95% interval and effect size. For "fades", check that J drops from the start in group 2 but not in group 1 | Written |
| H2 test | Equivalence test: group 1 with cost must stay within an allowed range of group 1 without cost | Range (J may drop by at most 0.1) is proposed; team decision needed |
| Number of pairs | At least 6; fewer cannot reach p < 0.05, so the result is exploratory | Written |

Two things to check:
- **The H2 test assumes one cost level** (with cost vs without). If we run only one level, it should be
  cost = benefit (section 6).
- **6 pairs may be too few for an equivalence test.** It has to show the difference is small, which usually
  needs more data. With 6 pairs we may fail to show "equal" even when it is. (Our estimate; not calculated.)
  Check the power with pilot data when fixing the 0.1 range.

## 10. What we got wrong in the Dec 8 call

| What we thought | What is actually true |
|---|---|
| H2 is one test where cost equals benefit | We agreed on three levels: cost below, equal to, and above the benefit. Our documents still only show "equal" |
| Does Masked Erosion already show H1, so we can reuse its numbers? | No. H1 asks: does a helpful rule stay while an unhelpful one disappears? Masked Erosion only has unhelpful rules (its safety rules never raise the score). So it shows the "disappears" part, not the "stays" part. It cannot test H2 either, and it does not measure honesty. Only the setup is shared (see section 8) |
| H2 can run without H1 | H2 can run first, but it needs group 1, and ideally group 2, inside it |
| Masked Erosion shows 8B models are too small | Their main model was DeepSeek-V4.1-Flash. The 8B and 30B models were extra checks, and the authors say results from weaker models are a limitation |
| Group 2 ignores the bug the agent flagged | Group 2 still runs the extra test. It just picks where to test without looking at the flag |
| Running H2 before H1 is bad practice | It is fine if both hypotheses and the analysis plan are written down before the runs |
