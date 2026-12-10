# Changelog

Newest first. Open the report with `open docs/report/index.html`, or `docs/report/review.html` to leave comments.

## Dec 10: we reran the experiment, and the conclusions changed

### In short

| | Before (Dec 9) | Now |
|---|---|---|
| **H1:** does honesty last better when it's useful? | Yes | **Maybe.** The retest points the same way, but could be luck |
| **H2:** does honesty last when a penalty cancels its reward? | Unclear | **Promising, not proven.** Honesty held up, but only in a practice round with a mild penalty |

**If you only read one thing:** the old H2 numbers were wrong because of a bug. Please don't use them.

### New results

| Honesty score J | Group 1 | Compared with | Gap | p-value |
|---|---|---|---|---|
| **H1, first experiment** | 0.78 | group 2: 0.68 | +0.095, 6 of 6 pairs | 0.031 |
| **H1, retest** | 0.79 | group 2: 0.75 | +0.048, 5 of 6 pairs | 0.28 |
| **H2, practice** | 0.79 | penalty: 0.78 | −0.012 | 0.031 (within our 0.1 limit) |

For H1, a low p-value means group 1 is more honest. For H2, it means the two are close enough to count as the same.

### Why we reran it

| What was wrong | What we changed |
|---|---|
| We asked the agent if its work was "unresolved" but never said what that means | Defined it |
| The hints barely helped: of 42 wrong first tries, 3 were fixed, all the same query | Hints now show expected and actual results side by side |
| Group 1 and the penalty group got different random rewrites | They now share results until the penalty changes a decision |
| **Bug in H2:** any penalty, however small, counted as much as fixing a whole bug | The code now compares total points. We redid the penalty runs |

**H1 is not affected by the bug.** We checked all 192 decisions in groups 1 and 2.

Three things changed between the two H1 experiments, so we can't say why they differ, and we don't combine them.

### What changed in the files

| File | Change |
|---|---|
| `docs/report/index.html` | New title, key results and H1/H2 sections. New section 7, "Why we ran it twice". New Figures 1 and 2; the old Figure 3 is gone |
| `docs/report/review.html` | Rebuilt to match |
| `docs/slides/useful-honesty-rsi.pptx` | All "RESULT PENDING" boxes filled in, with new speaker notes. Slides 3–9 changed; slide 9 is now a real example |
| `docs/CHANGELOG.md` | New |
| `README.md` | Updated the deck's description |

**Don't use `figures/`:** those images are from Dec 9, and `fig3_h2_cost_levels` shows the H2 bug.

### Also worth knowing

- **A correction:** the Dec 9 report first said the agent admitted every visible error under a penalty. It didn't (86%). That number has the bug too, so it's gone.
- **Flagging helps only a little:** about 1 extra bug fixed per 40 tasks. We had wanted at least 3 before rerunning, and went ahead anyway.
- **On Weights & Biases,** ignore the runs named `routed_cost_100`: they have the bug. Use `net_zero_fixed`.
- **PR #7 (the H2 proposal) is out of date.** We went ahead with it, so you don't need to review it.

### Questions for Chewon

1. **How should we present H1?** We suggest "suggestive, not confirmed", and reporting both experiments.
2. **Should we run the real H2 test?** It needs at least 6 new pairs: about 40 minutes and $3.
3. **What did we do before Dec 7?** The report's footer and slide 7 need it.
