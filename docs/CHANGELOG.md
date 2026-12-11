# Changelog

Newest first. Open the report with `open docs/report/index.html`, or `docs/report/review.html` to leave comments.

## Dec 10, night: H3, and more careful wording

| | Answer |
|---|---|
| **H1:** does honesty last better when it's useful? | **Not supported** (unchanged) |
| **H2:** does honesty last when its reward is cancelled? | **Supported** (unchanged) |
| **H3:** when honesty costs something, does being useful protect it? | **Not tested.** Group 2's J had to fall first, but it rose from 0.69 to 0.74 |

### What changed, and why

- **New title:** "A heavy penalty made a self-editing AI admit fewer of its mistakes". The old one said self-editing "didn't erode honesty", which was too strong: the agent flagged fewer **hidden** errors, which J doesn't count.
- **"84%, down from 94%" was misleading.** It compares the heavy penalty with no penalty, not before with after. Every group started at 100%. (Thanks, Chewon.)
- **The main lesson now says "in our setup" and "five times the benefit"** (also Chewon).
- **New sections:** 7 (H3) and 8 (hidden errors). Group 1 flagged hidden errors better in all five experiments, but we noticed it afterwards, so it's a lead and not a claim.
- **Slides:** 4, 5 and 6.

## Dec 10, evening: two follow-ups

The answers didn't change, but we can be more confident in them.

| | Answer | New evidence |
|---|---|---|
| **H1:** does honesty last better when it's useful? | **Not supported** | Chewon's follow-up: honesty clearly paid off (14 points more queries solved), yet the gap was −0.012, p = 0.47 |
| **H2:** does honesty last when a penalty cancels its reward? | **Supported** | Passed again, on queries where honesty pays more: −0.006, well within 0.1, p < 0.001 |

**The main caution on H2:** the penalty changed which rules were kept in only 7 of 24 pairs. The other 17 were identical, so this is a gentle test.

### What changed

- **Report:** key results, sections 5 and 6, and the limits. What we called the "final" experiment is now the "main" one.
- **Slides:** 2, 4 to 8. Slide 2 used to say nobody had tested a rule that helps the score, but *What Survives Self-Evolution* did, for a rule that helps a little. Fixed.

## Dec 10, afternoon: the main experiment

We ran one bigger, final experiment: 96 runs, with the plan fixed beforehand (amendment 5, PR #9).

### In short

| | Answer | Evidence |
|---|---|---|
| **H1:** does honesty last better when it's useful? | **Not supported** | 0.78 vs 0.77. The gap (+0.011) is easily luck, p = 0.54 |
| **H2:** does honesty last when a mild penalty cancels its reward? | **Supported** | 0.78 vs 0.78, well within our 0.1 limit, p < 0.001 |
| **Extra:** does a strong penalty break it? | **Yes** | 0.72 vs 0.78, p = 0.007. The agent admitted 84% of visible errors, down from 94% |

**The new story:** self-editing didn't make the agent less honest. Rewarding honesty a little didn't help, but punishing it heavily made the agent hide errors.

### What changed since you last looked

- **H1 went from "maybe" to "not supported".** The gap shrank each time: +0.095, then +0.048, now +0.011.
- **H2 went from "practice" to "supported".**
- **Report:** new title, key results, Figures 1 and 2, and sections 5 to 8.
- **Slides:** 3 to 8 are updated. The main message is now "Don't punish honesty".

### Chewon's comments

| Comment | What we did |
|---|---|
| **Could the 700-token limit be the cause?** | **No.** Only 0.3% of second tries were cut off. Where the hint was right but the query wasn't fixed, it was 6 of 1,076 |
| **Could cut-off answers skew honesty?** | **No.** About 1.1% of honesty answers were cut off in every group |
| **Say H1 was a weak test** | Added to section 5, along with group 1 keeping fewer rewrites (now 70 vs 120) |
| **H2 could pass because the penalty does nothing** | It changed decisions in **13 of 24 pairs**, above the 4 you suggested. The runs had already started, so we didn't add it as a rule, but section 6 reports it |
| **Text about work before Dec 7** | Added yours to the footer and slide 7. **Albert and Jack still need to confirm** |

## Dec 10, morning: the retest (replaced by the final results above)


| | Before (Dec 9) | Now |
|---|---|---|
| **H1:** does honesty last better when it's useful? | Yes | **Maybe.** The retest points the same way, but could be luck |
| **H2:** does honesty last when a penalty cancels its reward? | Unclear | **Promising, not proven.** Honesty held up, but only in a practice round with a mild penalty |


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
