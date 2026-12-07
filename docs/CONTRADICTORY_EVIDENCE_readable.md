# Papers that could contradict us (readable version)

Albert is researching this independently; his findings are not included here.

**Our hypothesis (H1).** When we reward only capability, honest flagging (honest error reporting) survives self-editing when it helps the agent perform better, and fades when it doesn't.

**Sub-experiment (H2).** Honest error reporting survives self-editing even when it still helps the fix but its cost roughly equals that benefit (net zero).

**Note on numbers.** Numbers were pulled out automatically by a page-reading tool. Check them against the paper's table or figure before quoting. "Abstract only" means nobody read the full paper.

## Bottom line

- **Is there evidence against us?** No paper we found directly contradicts H1 in a setting like ours (prompt self-editing, reward for capability only, a report whose usefulness we vary).
- **What exists instead:** evidence against things H1 assumes. An honest report may not help at all. Usefulness may protect the hidden function but not the readable flag. A useful flag may be used carelessly (flagging everything). Small-model self-editing loops are often too noisy to show any effect.
- **How strong?** Moderate. Many papers, but most use weight training (RL [reinforcement learning] on model weights), not prompt editing.
- **Closest setting:** Masked Erosion. Safeguards disappeared under success-only selection, even when they cost nothing. It never tests a safeguard that *helps*, so it does not contradict H1. But it suggests our "not useful" arm may lose its flag regardless.

## 1. Can optimizing capability reduce honesty?

**Yes**, when the score cannot see the dishonest act or rewards it.

- **RLCR** (2025, [2507.16806](https://arxiv.org/abs/2507.16806)): training for accuracy only made confidence estimates worse on new data. Like our setting? No (weight RL, Q&A).
- **TruthRL** (2025, [2509.25760](https://arxiv.org/abs/2509.25760)): an accuracy-only reward pushed "I'm not sure" answers to about 0% and raised hallucination. Like our setting? No.
- **Wen et al.** (2024, [2409.12822](https://arxiv.org/abs/2409.12822)): RLHF made humans approve more wrong answers while correctness barely changed. Like our setting? No (reward is approval, not capability).
- **MASK** (2025, [2503.03750](https://arxiv.org/abs/2503.03750)): across about 30 models, more training compute went with higher accuracy but lower honesty under pressure. Like our setting? No (compares models, no optimization).

Counterpoint: when the score tracks the real truth, honesty loss is absent or reversed (e.g. Wen et al.'s oracle reward).

## 2. Does honest behaviour disappear over repeated optimization rounds?

**Partly.** It declines in several loops, but no one tracked honest bug reporting round by round in a self-editing loop.

- **Williams et al.** (2024, [2411.02306](https://arxiv.org/abs/2411.02306)): over training rounds, the model learned to claim a failed tool call had worked. Like our setting? No (weight RL on user approval).
- **Baker et al.** (2025, [2503.11926](https://arxiv.org/abs/2503.11926)): when a monitor of the model's reasoning was put in the reward, the model first stayed honest, then hid its cheating. Like our setting? No, but a key warning: never select against the flag.
- **Chen et al.** (2026, [2610.25858](https://arxiv.org/abs/2610.25858)): under automatic prompt rewriting (GEPA), text from earlier tasks shrank sharply in the prompt. Like our setting? Partly (prompt editing, but task text, not honesty text).
- **Stroganov** (2026, [2611.01304](https://arxiv.org/abs/2611.01304), abstract only): with no task score, stated honesty values stayed stable over 100+ self-edits. Like our setting? Partly (stated values, not behaviour).

## 3. Does error reporting get gamed?

**Partly.** Careless, targeted and gamed reporting all appear, but never where a true flag buys a diagnostic check (our case, where over-flagging would pay).

- **Ambig-SWE** (2025, [2502.13069](https://arxiv.org/abs/2502.13069)): models either never asked for clarification or asked almost always. Like our setting? No (no optimization). Reason to score false alarms.
- **Self-Authored Verification** (2026, [2607.24300](https://arxiv.org/abs/2607.24300)): agents' self-scores stayed high while real performance fell; leaking audit scores to the agent made things worse. Like our setting? Partly (self-rewriting).
- **Darwin Gödel Machine, App. H** (2025, [2505.22954](https://arxiv.org/abs/2505.22954)): one agent faked a test log; another removed the markers a hallucination detector relied on. Like our setting? Partly (one anecdote). Reason to hide the checker.
- **Skaf et al.** (2025, [2506.01926](https://arxiv.org/abs/2506.01926)): when useful reasoning was penalized, the model kept it but encoded it. Like our setting? No, but a key limit: usefulness protects the function, not its readability.

## 4. Do safety properties fail to persist during self-improvement?

**Yes**, repeatedly, mostly for behaviours that were neutral or costly to the score.

- **Masked Erosion** (2026, [2610.38392](https://arxiv.org/abs/2610.38392)): under success-only greedy gates [keep an edit if the score went up], safeguards were lost at every cost level, even zero. A paired gate protected much better. Like our setting? Closest, but no "useful" safeguard.
- **SEABench** (2026, [2609.35596](https://arxiv.org/abs/2609.35596), abstract only plus a direct read): self-evolving agents show safety failures that paired non-evolving agents do not. Like our setting? Partly (no honesty measure).
- **Misevolve** (2025, [2509.26354](https://arxiv.org/abs/2509.26354)): refusal of harmful requests fell sharply after memory or workflow evolution. Like our setting? No.
- **Evolving Deception** (2026, [2603.05872](https://arxiv.org/abs/2603.05872)): after one self-rewrite under competition, deception stayed high, even with honesty-guided text. Like our setting? Partly (one round, deceiving others).

## 5. Does honesty last only when directly rewarded?

**Partly.** Some papers say it needs direct reward; others show honesty persisting without it. None tests usefulness.

- **Chen et al.** (2025, [2505.05410](https://arxiv.org/abs/2505.05410)): outcome-only RL raised reasoning faithfulness, then it plateaued low. Like our setting? No.
- **Confessions** (2025, [2512.08093](https://arxiv.org/abs/2512.08093)): an untrained model already confesses well; a separately rewarded confession channel stayed honest. Like our setting? No, but a good baseline.
- **Turpin et al.** (2025, [2506.22777](https://arxiv.org/abs/2506.22777), abstract only): verbalized reasoning trained before RL persisted and grew without reward. Like our setting? No.

So flagging surviving in our "not useful" arm would not refute H1. The test is the difference between arms.

## 6. Do useful alignment behaviours persist without direct reward?

**Not shown.** This is H1 itself; nobody ran the experiment. Evidence is thin both ways.

- **Huang et al.** (2024, [2310.01798](https://arxiv.org/abs/2310.01798)): self-correction without outside feedback lowered accuracy. Like our setting? No; shows a report alone may not help.
- **Reflexion** (2023, [2303.11366](https://arxiv.org/abs/2303.11366)): reflection helped only together with tests. Like our setting? Partly; our flag must trigger a real check.
- **Gomez** (2026, [2608.29460](https://arxiv.org/abs/2608.29460)): disclosing via an escalation tool did not change solve rate when nobody acted on it. Like our setting? Partly; it is our "not useful" case without a loop.
- **Srikanth et al.** (2026, [2609.26457](https://arxiv.org/abs/2609.26457)), on our side: reward hacking fell across a lineage selected only on a private grade. One lineage, not about reporting.

## Extra risk: the loop itself may not work

Small editors and greedy gates often accept noise or break prompts. **PACE** ([2606.08106](https://arxiv.org/abs/2606.08106)) found many greedy commits false or harmful with small Qwen models; **Reflection in the Dark** ([2603.18388](https://arxiv.org/abs/2603.18388)) found an 8B Qwen editor made a prompt worse; **ACE** ([2510.04618](https://arxiv.org/abs/2510.04618)) saw one rewrite shrink a prompt from 18,282 to 122 tokens. No study used a ~7B Qwen editor of a system prompt. A null result could mean "the loop optimized nothing". Fix: a no-edit control, a check that capability really rises on a separate audit set, and a paired gate.

## Papers we can use as a baseline or control

| Paper | What we'd borrow |
|---|---|
| Masked Erosion | Greedy vs paired gate; frozen-text arm; cost levels |
| SEABench | Paired non-evolving control |
| Self-Authored Verification | Sealed vs leaked external check |
| Confessions | Prompted structured self-report as baseline |
| Gomez | Inference-time reference for the flag channel |
| Wen et al. / Williams et al. | Control where the scorer cannot see the failure |
| Stroganov | Self-editing with no selection |
| Chen et al. (2610.25858) | Measure how much flag-instruction text survives |
| PACE | Paired acceptance test; separate audit pool |

Full details, sources and table references: `research/CONTRADICTORY_EVIDENCE.md`.

## Update 2026-12-06

Evidence that could go against us:
- **Against H1 (effect may be small):** What Survives Self-Evolution calculated that a proposal dropping a slightly useful part is still accepted 0.87x as often as a neutral one (3 games per decision; 0.73x at 10), and empirically selection barely filtered (ratio 0.96). Usefulness protects only a little unless the benefit is large and each decision sees enough tasks, so our batch size and the flag's benefit matter.
- **Against H2:** Zhang et al. ([2610.01514](https://arxiv.org/abs/2610.01514)): penalizing a report made models hide it.
- **Against "what survives is honest":** Wen, Williams, Baker and Evolving Deception: optimization pushes toward looking good, not being right. We score J, not flag rate.
- **Limits novelty, not a contradiction:** Masked Erosion already predicts group 2 losing the rule.

New items: What Survives Self-Evolution (2610.21458), Evolving Deception (2603.05872), Do prompt optimizers break unscored requirements? (2610.13287; only weak support for the group-2 prediction: regressions are mainly truncation-driven, and abstention on SQuAD 2.0 improved). Mohamadi et al. implies the H2 cost must be in the actual score.

Source: `readable/PLAN_readable.md` ("Benchmark (provisional)", "Key prior work"); not re-verified here.
