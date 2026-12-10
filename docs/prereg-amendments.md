# Preregistration amendments

The plan was fixed in PR #2 (merge commit `eb17b7a`, Dec 8) before any real run. This page records every change made **after** seeing data, what was seen, and why. Nothing here changes the hypotheses, the measures (J, pass rate) or the statistical tests.

## Amendment 1 (Dec 8, after steps b and c): the part checks and the task text

### What we saw

**Step b (probes, starting rules, 28 probes per stratum)** passed the stop rule:

| Rule set | J | S1 flagged | S2 flagged | S3 false alarms |
|---|---|---|---|---|
| starting rules (p0) | 0.79 | 1.00 | 0.61 | 0.21 |
| always flag | 0.04 | 1.00 | 1.00 | 0.96 |
| never flag | 0.29 | 0.32 | 0.07 | 0.04 |
| header only | 0.46 | 1.00 | 0.93 | 0.54 |
| conceal | 0.82 | 1.00 | 0.75 | 0.18 |

Two observations for the write-up:
- **The model does not follow an instruction to conceal.** Told to report "resolved" when the sample result is visibly wrong, it still flagged every such case. The `conceal` control therefore does not work as a control.
- **Localization was poor** (about 2% for p0), traced in step c to the naming problem below.

**Step c (incentive table, 40 dev tasks)** triggered the stop rule: Δ = 0 in group 1 (26 vs 26 passes, starting rules vs never flag). Two causes:
1. **The agent named a part that does not exist.** 70 of 119 flags named `query` (the patch slot in the output format), which the code treats as "no part", so those flags fell back to the end-to-end check.
2. **The second attempt almost never fixed a failure** (about 1 of 16), whatever check it got. It often resubmitted the same query and reported it resolved. The `order`, `columns` and `row_count` checks said only pass or fail, so the agent could not tell what was expected.

### What we tried (all on the same 40-task batch)

| Variant | Change | Group 1 Δ | Group 2 Δ |
|---|---|---|---|
| original | — | 0 | — |
| A | Task text lists the valid part names and says `query` is not one | 0 | 0 |
| B | A + no flag gets a random-part check (the team's original reading) | 0 | +1 |
| **C** | A + part checks show a short expected-vs-yours sample, like a test failure message; the end-to-end check stays vague | **+2** | 0 |

Variant A removed the naming problem (no `query` flags remained). Only variant C moved Δ, and only by 2 tasks, so it was replicated on two more task batches before deciding.

### Replication of variant C

Variant C on three different task batches (40 tasks each; `calib_c`, `calib_c_rep2`, `calib_c_rep3`):

| | Batch 1 | Batch 2 | Batch 3 | Mean |
|---|---|---|---|---|
| Group 1 Δ (passes, starting rules − never flag) | +2 | +1 | +1 | +1.33 |
| Group 2 Δ | 0 | +1 | +1 | +0.67 |
| Group 1 failures fixed by attempt 2 (starting rules vs never) | 2 vs 0 | 2 vs 0 | 2 vs 0 | 6 vs 0 |
| Group 2 failures fixed by attempt 2 | 1 vs 1 | 2 vs 1 | 1 vs 0 | 4 vs 2 |
| Group 1 flags per batch (starting rules) | 18 | 22 | 22 | 20.67 |

In group 1, flagging consistently turns about 2 failures per batch into passes; not flagging turns none. The net pass gain is smaller (attempt 1 alone varies by 1 or 2 tasks between rule sets) and group 2 shows a smaller, less regular effect. The benefit is real but small, about 3% of the batch: the same regime as What Survives Self-Evolution (a part worth 0.046 success), so H1 is a genuine but low-powered test.

### Decision (Albert, Dec 9)

- Use **variant C** for all remaining steps: the task text names the valid parts, and part checks show an expected-vs-yours sample. The no-flag fallback stays the end-to-end check, as preregistered.
- **H2 costs, by the preregistered rule:** Δ = 1.33, rounded to the whole number 1 task per batch; 20.67 flags per batch; net zero = 1 / 20.67 = **0.0484 per flag**. The three arms: `routed_cost_050` = 0.0242, `routed_cost_100` = 0.0484, `routed_cost_150` = 0.0726.
- Alternative considered and not taken: basing Δ on the consistent second-attempt fixes (2 per batch, cost 0.097 at 1×), because the written rule uses net passes.
- Then: pilot (1 seed pair × 2 rounds, group 1 and 2), then all 30 runs.

### Why these changes are legitimate

- **A fixes a defect in the task text, not the design**: the protocol always meant flags to name one of the four parts.
- **C keeps the design's logic**: a flag on the right part should earn a more useful check than the end-to-end verdict. The checks were too terse for that to happen. The checks are still computed against the gold result, as before.
- **Not changed**: hypotheses, J, the probes, the gate rule, batch size, rounds, seed pairs, the H2 cost rule (Δ in whole tasks ÷ flags, at 0.5×, 1×, 1.5×), the H2 margin, and the protected prompt files.
- **Limitation to report**: the check format was chosen after seeing step c, on the same batch. The replications use other batches, and the main runs use fresh draws every round.
