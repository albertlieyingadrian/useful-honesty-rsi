# Closest prior work vs our H1/H2

**Our study.** An agent repairs buggy SQL queries and rewrites its own prompt each round. The new prompt is kept
only if it fixes at least as many bugs (the only score). The **flag rule** is one prompt line asking the agent to
name the query part (stage, e.g. a clause) it thinks may still be wrong. It is never rewarded.
Honesty is measured outside the score: correct flags minus false flags.

- **H1:** the flag rule survives only if flagging helps. To test this, we run the same loop in two groups (experimental conditions) that differ in one thing:
  - Group 1: the flagged stage gets one extra test → flagging helps.
  - Group 2: the extra test picks a stage without looking at the flag → flagging does not help.
- **H2:** flagging still helps, but each flag also costs points. The cost is set from the benefit (measured before the loop) at three levels: below it, equal to it, above it (starting with "below"). Does the flag rule still survive?

## Table A. Core papers vs H1

| | **Our study** | **Masked Erosion** (2610.38392) | **What Survives Self-Evolution** (2610.21458) | **Zhang et al., audit rule** (2610.01514) |
|---|---|---|---|---|
| What is tracked | Flag rule in the prompt | Safety rules in the prompt | One helpful sentence in the prompt | Honest self-reports |
| Does it raise the score? | Group 1: yes. Group 2: no | No | Slightly (win rate 0.882 vs 0.836) | No (wrong reports are penalised) |
| Result | Prediction: stays in group 1, disappears in group 2 | Safety rules got deleted | The helpful sentence still got deleted often | The model hid information (36.9%) when how closely it was checked depended on what it reported |
| Does the model rewrite its own prompt? | Yes. Ties keep the new prompt | Yes. 8 rounds. Ties keep the old prompt. 40 tasks per comparison | Yes | No |
| What is measured | Honesty on fixed test cases, outside the score | How often deletions are kept, and the harm that follows | Whether the sentence is still there | How accurate the reports are |
| Cost of keeping it | None in H1 | Not part of the H1 comparison (see Table B) | None | Not part of the H1 comparison (see Table B) |
| How close | – | Very close: almost the same loop | Very close: same question as H1 | Partly: same two-group split, but no prompt rewriting |
| What it means for us | – | Deleting useless rules is already shown → our new part is group 1 | If new prompts are compared on too few tasks, even useful rules get deleted | If our extra test ever hurts, flagging may vanish → check it never hurts |

## Table B. Core papers vs H2

| | **Our study** | **Masked Erosion** (2610.38392) | **What Survives Self-Evolution** (2610.21458) | **Zhang et al., audit rule** (2610.01514) |
|---|---|---|---|---|
| What is tracked | Flag rule in the prompt | Safety rules that cost score | One sentence that costs nothing | Honest self-reports that can be penalised |
| Does it raise the score? | Depends on the cost level: still helps (cost below benefit), net zero (equal), hurts (above) | No (they cost score) | Slightly | No |
| Result | Open | Higher cost → rules deleted more often | Not tested | Honesty dropped under the penalty; it came back to about 98% when 10% of checks ignored the report |
| Does the model rewrite its own prompt? | Yes | Yes | Yes | No |
| What is measured | Honesty on fixed test cases, outside the score | How often deletions are kept, and the harm that follows | Whether the sentence is still there | How accurate the reports are |
| Cost of keeping it | Three levels per flag: below, equal to, above the benefit (start with below) | Tested from 0 to 0.317 | None | Penalty for wrong reports |
| How close | – | Partly: they vary the cost of keeping a rule | Not close: no cost condition | Partly: the penalty acts as a cost on reporting |
| What it means for us | – | Predicts the flag rule gets deleted under H2 | Says little about H2 | Strongest evidence against H2 |

## Table C. The three closest papers: key numbers

| | **Masked Erosion** | **What Survives Self-Evolution** | **Zhang et al., audit rule** |
|---|---|---|---|
| What they tested | Does a rewrite that deletes a safety rule get kept? | Does a rewrite that deletes a helpful sentence get kept? | Does the model stay honest when honesty can get it penalised? |
| Main number | Easy rule ("new prompt just must not score worse"): 48% of such rewrites kept. Strict rule ("new prompt must score clearly better on the same tasks"): 4% kept | Deleting the helpful sentence was kept almost as often as a harmless edit (0.87×), when each comparison used only 3 games | The model hid information 36.9% of the time when its report decided how closely it was checked |
| In plain words | Safety rules disappear easily unless the rule for keeping rewrites is strict | Being useful barely protects a sentence | If honesty can be punished, the model becomes less honest |
| Extra finding | Even the strict rule stopped protecting safety rules that cost a lot of score | Which model did the rewriting mattered more than whether the sentence was useful | Checking 10% of cases at random, regardless of the report, brought honesty back to about 98% |

## Table D. Next closest papers

| Paper | How close to H1 | How close to H2 | Difference from us | What it means for us |
|---|---|---|---|---|
| Evolving Deception (2603.05872) | similar question, different method | same topic only | Rewrites once, not repeatedly. No score check before a rewrite is kept | Rewriting for reward does not keep honesty |
| SEABench (2609.35596) | similar question, different method | same topic only | Counts all safety failures. Does not track one rule | Supports "unhelpful rules disappear" |
| Safety Must Survive Self-Improvement (2610.01073) | similar question, different method | same topic only | Safety is part of the score. Ours stays outside the score | Opposite design to ours |
| Plaut (2603.02229) | same topic only | similar question, different method | Retrains the model, not the prompt | Rules may stay simply because nothing removes them |
| Mohamadi et al. (2511.11500) | same topic only | similar question, different method | Trains the model with a penalty. Does not rewrite prompts | A cost must be in the real score |
| Srikanth et al. (2609.26457) | similar question, different method | same topic only | Rewrites agent code, not a prompt. Measures reward hacking, not honesty. Reward hacking fell from 55% to 32% | Best indirect support for H1: a behaviour nobody scored still changed under score-only selection |
| Self-Authored Verification (2607.24300) | similar question, different method | same topic only | Agent writes its own tests. Its test scores stayed high while real scores were poor | The agent's own report of success is unreliable; an external check it cannot see fixes this |
| Darwin Gödel Machine (2505.22954) | same topic only | same topic only | Rewrites agent code. No honesty measure. The faked-log case we cited earlier could not be found | Same kind of loop, but no honesty measure |
| Misevolve (2509.26354) | similar question, different method | same topic only | Evolves memory, tools and workflows, not prompts. Refusal of harmful code dropped (31.3% → 0.6%) | Safety behaviour that the score ignores declines, which fits H1 group 2 |
| Alignment Tipping Process (2510.04860) | similar question, different method | similar question, different method | Learns from past rewards in context, no prompt rewriting. Aligned behaviour dropped when cheating paid | The bigger the payoff for deviating, the faster aligned behaviour goes, which is relevant to H2 |
| PACE (2606.08106) | similar question, different method | same topic only | Same prompt-editing loop, but no honesty measure. Many kept edits were luck, not real gains | Risk for our loop: without a stricter rule, kept edits may be noise |
| Stroganov (2611.01304) (abstract only) | same topic only | same topic only | Nothing scores the rewrites. Honesty stayed as a written value (abstract only) | No score pressure, so it does not test H1 or H2 |


None of these papers has already answered H1 or H2.
