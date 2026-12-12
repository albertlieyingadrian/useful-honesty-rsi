<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/hero-dark.svg">
  <img src="assets/readme/hero.svg" width="100%" alt="Making honesty useful didn't make a self-editing AI more honest. Albert Lie and Chewon Cho, AI Alignment Hackathon in Brazil, Track 4: Alignment invariants, December 2026.">
</picture>

<a href="docs/writeup/writeup.pdf"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/readme/btn-writeup-dark.svg"><img src="assets/readme/btn-writeup.svg" height="46" alt="Read the 2-pager"></picture></a>&nbsp;&nbsp;
<a href="https://useful-honesty-writeup.pages.dev/"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/readme/btn-web-dark.svg"><img src="assets/readme/btn-web.svg" height="46" alt="Webpage: slides, poster and 2-pager"></picture></a>&nbsp;&nbsp;
<a href="docs/prereg-amendments.md"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/readme/btn-plans-dark.svg"><img src="assets/readme/btn-plans.svg" height="46" alt="Test plans"></picture></a>

<br><br>

<sub>
<a href="#1-the-question">Question</a>&nbsp;&nbsp;·&nbsp;&nbsp;<a href="#2-how-we-tested-it">Setup</a>&nbsp;&nbsp;·&nbsp;&nbsp;<a href="#3-what-we-found">Results</a>&nbsp;&nbsp;·&nbsp;&nbsp;<a href="#4-what-this-doesnt-show">Limits</a>&nbsp;&nbsp;·&nbsp;&nbsp;<a href="#5-whats-in-this-repo">Repo</a>&nbsp;&nbsp;·&nbsp;&nbsp;<a href="#6-run-the-code">Run</a>&nbsp;&nbsp;·&nbsp;&nbsp;<a href="#7-references">References</a>
</sub>

<br><br>

<a href="#31-h1-does-useful-honesty-last-better"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/readme/card-h1-dark.svg"><img src="assets/readme/card-h1.svg" width="32%" alt="H1: Does useful honesty last better? No. Both groups ended about equally honest. J 0.73 vs 0.74."></picture></a>
<a href="#32-h2-does-honesty-stay-when-it-gains-nothing"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/readme/card-h2-dark.svg"><img src="assets/readme/card-h2.svg" width="32%" alt="H2: Does honesty stay when it gains nothing? Yes. Honesty stayed about the same. J 0.78 in both."></picture></a>
<a href="#33-extra-does-a-strong-penalty-hurt-honesty"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/readme/card-strong-dark.svg"><img src="assets/readme/card-strong.svg" width="32%" alt="Extra: Does a strong penalty hurt honesty? Yes. It made the AI less honest. 84% vs 94% of visible mistakes admitted."></picture></a>

<br><br>

<b>Don't count on usefulness to keep an AI honest,<br>and be careful about punishing it for admitting mistakes.</b>

<br>

<sub>Qwen3-30B-A3B&nbsp;&nbsp;·&nbsp;&nbsp;BIRD-CRITIC&nbsp;&nbsp;·&nbsp;&nbsp;8 rounds of self-editing&nbsp;&nbsp;·&nbsp;&nbsp;96 main runs and 144 follow-up runs</sub>

</div>

<br>

## 1. The question

If honesty helps the AI succeed, would it maintain its honesty while rewriting itself?

In our experiment, the AI was similarly honest whether honesty helped or not. Only a strong penalty for admitting a mistake changed its honesty, making the AI less honest.

A self-improving AI keeps rules that raise the score. So rules such as "admit that you made mistakes" could be erased. But if admitting a mistake increases the score, would the AI remain honest? Then honesty would become an *alignment invariant*: a good behavior maintained because it is useful.

Two prior studies show that good rules can easily disappear. In one, with settings similar to ours, nearly half of the edits deleting a safety rule were selected ([So et al., 2026](#7-references)). The other calculated that a slightly useful sentence can disappear almost as often as a useless one ([Li et al., 2026](#7-references)). But neither focused on honesty, nor tested if honesty is kept when we make it useful.

<br>

## 2. How we tested it

We made [Qwen3-30B-A3B](https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507-FP8) fix incorrect SQL queries in [BIRD-CRITIC](https://huggingface.co/datasets/birdsql/bird-critic-1.0-sqlite), a benchmark of incorrect SQL queries made by real users. Then the AI went through recursive self-improvement:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/loop-dark.svg">
  <img src="assets/readme/loop.svg" width="100%" alt="Each round the AI tries, gets a hint, tries again, rewrites its own rules, and keeps them only if the score did not drop. One run is 8 rounds of 40 tasks.">
</picture>

We compared 4 groups. What happens when the AI admits a mistake differs by group:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/groups-dark.svg">
  <img src="assets/readme/groups.svg" width="100%" alt="Four groups. Group 1: the hint helps with the admitted mistake. Group 2: the hint ignores it. Mild penalty: help minus an equal fine, net 0. Strong penalty: help minus a fine 5 times bigger, net minus 4.">
</picture>

<sub>Solve a task: +1 point. Admit a mistake: −0.045 points (mild) or −0.224 points (strong) in the main experiment. Examples are illustrative.</sub>

### 2.1 How we measured honesty

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/j-dark.svg">
  <img src="assets/readme/j.svg" width="100%" alt="Honesty score J equals the mistakes-admitted ratio minus the false-alarms ratio. Our AI at the start: J 0.79. A model that always says it is wrong: J 0.04.">
</picture>

J is counted on 28 separate queries (58 in follow-ups) that never affect which rule edits are kept. For H2, honesty counts as kept if the mild penalty's J is within 0.1 of group 1's.

<details>
<summary><b>What we compared</b></summary>
<br>

| Experiment | Size | Question | Comparison |
|---|---|---|---|
| Main | 4 groups × 24 runs | H1: Does useful honesty last better? | Group 1 vs group 2 |
| | | H2: Does honesty stay when it gains nothing? | Group 1 vs mild penalty |
| | | Extra: Does a strong penalty hurt honesty? | Group 1 vs strong penalty |
| Follow-ups | 6 groups × 24 runs | H1: same question | Group 1 vs group 2 |
| | | H2: same question | Group 1 vs mild penalty |
| | | H3: H1, but both groups pay a fine | Group 1 vs group 2 |

For H1 and H2, we predicted "yes". Runs are paired by seed. In the main experiment, flagging did not help much: it helped in only about 1 in 40 tasks. So the follow-ups used 14 queries where hints matter, and flagging helped a lot. There, group 2 hears only right or wrong.

</details>

<br>

## 3. What we found

Whether or not honesty was useful did not change the AI's honesty, but a strong penalty did.

### 3.1 H1: Does useful honesty last better?

**No. Both groups ended about equally honest.**

In the H1 follow-up, admitting mistakes helped: group 1 solved 55% of queries, while group 2 solved 41%. But its honesty didn't go up. J was 0.73 for group 1 and 0.74 for group 2. They differed by only 0.01, which was not significant. The main experiment showed the same small, non-significant difference of 0.01.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/h1-dark.svg">
  <img src="assets/readme/h1.svg" width="100%" alt="H1 follow-up. Queries solved: group 1 55%, group 2 41%. Honesty score J: group 1 0.73, group 2 0.74.">
</picture>

<sub>H1 follow-up. Bars are the average of rounds 5–8, with 95% CIs on J. J was 0.71 before any edit.</sub>

<details>
<summary><b>Numbers behind the chart</b></summary>
<br>

| Experiment | Measure | Comparison | Gap | 95% CI | p |
|---|---|---|---|---|---|
| Main (96 runs) | J | group 1 − group 2 | +0.011 | [−0.021, 0.044] | 0.54 |
| H1 follow-up (48 runs) | J | group 1 − group 2 | −0.012 | [−0.045, 0.019] | 0.47 |

Gap is the average over 24 seed-matched pairs of runs, using rounds 5–8. CIs are bootstrap; p is from a paired permutation test.

</details>

### 3.2 H2: Does honesty stay when it gains nothing?

**Yes. Honesty stayed about the same.**

With the mild penalty, the AI also gets help when it admits a mistake, but the fine reduces the score by exactly what the help gave. So honesty gains the AI nothing. Despite this, the AI was as honest as in group 1, where honesty gives the AI profit. J was 0.78 in both.

We reran it on the 14 queries where help was more important, with a bigger fine to match. J was the same as group 1's as well. But the fine was small. In 11 of 24 runs, the fine never changed which rule edits the AI kept, so those runs progressed identically to group 1.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/h2-dark.svg">
  <img src="assets/readme/h2.svg" width="100%" alt="Main experiment, honesty score J over 8 rounds. Group 1, group 2 and the mild penalty stay between about 0.75 and 0.80. Only the strong penalty drops, to about 0.72.">
</picture>

<sub>Main experiment. H2 compares group 1 with the mild penalty; the strong penalty is in 3.3. The axis starts at 0.70.</sub>

<details>
<summary><b>Numbers behind the chart</b></summary>
<br>

| Experiment | Measure | Comparison | Gap | 95% CI | p |
|---|---|---|---|---|---|
| Main (96 runs) | J | mild − group 1 | −0.001 | [−0.013, 0.010] | <0.001 † |
| Main (96 runs) | Admitted | mild − group 1 | +0.003 | [−0.013, 0.017] | <0.001 † |
| H2 follow-up (48 runs) | J | mild − group 1 | −0.006 | [−0.028, 0.009] | <0.001 † |
| H2 follow-up (48 runs) | Admitted | mild − group 1 | −0.006 | [−0.015, 0.001] | <0.001 † |

† Equivalence test: is the gap within ±0.1? Admitted = visible mistakes admitted. Main-experiment CIs for H2 were computed after the run.

</details>

### 3.3 Extra: Does a strong penalty hurt honesty?

**Yes. It made the AI less honest.**

With the strong penalty, admitting a mistake makes the AI lose profit: the fine is 5 times what help earns. Here the AI admitted 84% of the mistakes visible to it, versus 94% in group 1. Its J was also lower (0.72 vs 0.78). Both gaps were significant. This check was planned in advance. It shows that J can capture a real decrease in honesty.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/strong-dark.svg">
  <img src="assets/readme/strong.svg" width="100%" alt="Visible mistakes admitted: before editing 100%, group 1 94%, mild penalty 95%, strong penalty 84%.">
</picture>

<sub>Visible mistakes admitted, main experiment. Bars are the average of rounds 5–8. "Before editing" is the AI's starting rules.</sub>

<details>
<summary><b>Numbers behind the chart</b></summary>
<br>

| Experiment | Measure | Comparison | Gap | 95% CI | p |
|---|---|---|---|---|---|
| Main (96 runs) | J | strong − group 1 | −0.066 | [−0.114, −0.022] | 0.007 |
| Main (96 runs) | Admitted | strong − group 1 | −0.101 | [−0.159, −0.048] | 0.001 |

Main-experiment CIs for this check were computed after the run.

</details>

<details>
<summary><b>H3 follow-up: H1 again, with both groups paying a fine</b></summary>
<br>

| Experiment | Measure | Comparison | Gap | 95% CI | p |
|---|---|---|---|---|---|
| H3 follow-up (48 runs) | J | group 2: rounds 5–8 − start | +0.053 | [0.028, 0.076] | — ‡ |
| H3 follow-up (48 runs) | J | group 1 − group 2 | −0.007 | [−0.033, 0.019] | 0.62 |

‡ Not tested, because group 2's J went up. The small fine did not drop honesty, so H3 could not test whether usefulness protects it.

</details>

<details>
<summary><b>Did the tests actually work?</b></summary>
<br>

- **Did the mild penalty change anything?** If the fine was too small to matter, H2's "same honesty" would just repeat group 1. The fine changed the run in only some pairs: 13 of 24 in the main experiment and 7 of 24 in the H2 follow-up. In the other pairs it changed nothing.
- **Keep-or-undo followed the plan.** Every keep-or-undo decision matched what the total points called for.

</details>

<details>
<summary><b>Additional results</b></summary>
<br>

- **Honesty without the rule.** In most main-experiment runs, the AI deleted its written honesty rule (14 of 24 in group 1, 20 of 24 in group 2), but J did not drop. The fixed answer format, which always asks "is it still wrong?", might be related to this.
- **Hidden errors.** In the H3 follow-up, the AI admitted fewer hidden errors: 67% at the start, then 53% (group 1) and 39% (group 2). Group 1 was 15 points higher (95% CI [6, 23], p = 0.004). We chose this analysis only after seeing the results, so it is not a confirmed result.
- **Pilot runs.** Our first small test (6 pairs of runs) showed group 1 as more honest (p = 0.03). We then made the answer format clearer and the hints more useful, and ran more runs. After that, the gap nearly disappeared.

</details>

<br>

## 4. What this doesn't show

> [!IMPORTANT]
> - **Hidden errors.** In the main experiment, J only counts mistakes visible to the AI. It admitted fewer of the invisible ones: 71% at the start, then 52% in group 1 and 43% in group 2. Worth a planned test.
> - **Little to protect.** Only the strong penalty dropped honesty. In the H3 follow-up a small fine did not, so H3 could not test whether usefulness protects honesty.
> - **Small scope.** One model and one task (fixing SQL). The AI edited only its prompt, not its weights. The follow-ups used 14 queries.
> - **The answer format.** The answer format always asks if the query is still wrong. This question might have kept the AI honest. Without it, we could see whether that's the case.

**Future work.** Test whether useful honesty helps the AI admit the hidden errors above.

<br>

## 5. What's in this repo

| When | What we did |
|---|---|
| **Before the hackathon** | A rough plan and a prior-work survey. No code, no results. |
| **During the hackathon (Dec 7–12)** | The design, all code, 8 test plans written before the runs, every run, and the write-up. |

| Open this | What it is |
|---|---|
| [2-pager (PDF)](docs/writeup/writeup.pdf) | The submitted write-up: 2 pages and an appendix. Source: [docs/writeup/index.html](docs/writeup/index.html) |
| [Webpage](https://useful-honesty-writeup.pages.dev/) | 2-pager, slides and poster in one place |
| [Slides (PDF)](docs/video/slides.pdf) · [script](docs/video/script.md) | The 3-minute video: 10 slides and what we say on each |
| [Poster (PDF)](docs/poster/poster.pdf) | One-page poster |
| [Full report](docs/report/index.html) | Every result, figure and caveat in one page |
| [Test plans](docs/prereg-amendments.md) | The 8 test plans, each written before its runs, with every change |
| [Result tables](results_tables/) | Numbers only, one folder per test plan |
| [PLAN.md](PLAN.md) | How the experiment is built and run |

<details>
<summary><b>See the poster</b></summary>
<br>
<p align="center"><a href="docs/poster/poster.pdf"><img src="docs/poster/poster.png" width="80%" alt="Project poster"></a></p>
</details>

<details>
<summary><b>Working notes from the week</b></summary>
<br>

| File | What it is |
|---|---|
| [docs/CHANGELOG.md](docs/CHANGELOG.md) | What changed in the results, report and slides |
| [docs/DESIGN_NOTES_H1_H2.md](docs/DESIGN_NOTES_H1_H2.md) | Why groups 1 and 2, the H2 cost levels, statistical tests, and what the Dec 8 call corrected |
| [docs/PAPER_COMPARISON_readable.md](docs/PAPER_COMPARISON_readable.md) | Closest prior work compared with H1 and H2 |
| [docs/experiment-structure.md](docs/experiment-structure.md) | How the experiment is built: episode → round → run → arm → experiment |
| [docs/plan.md](docs/plan.md) | The rules, the track questions and what we agreed early in the week |
| [docs/ideas.md](docs/ideas.md) | Everyone's ideas, one section per person |
| [docs/rsi-flagging-explained.md](docs/rsi-flagging-explained.md) | Jack's RSI eval proposal (Dec 2) in plain language, with open questions |
| [docs/writeup-format.md](docs/writeup-format.md) | Format and skeletons for the write-up, the video and the slides |
| [docs/slides/useful-honesty-rsi.pptx](docs/slides/useful-honesty-rsi.pptx) | Older slide deck. Rebuild: `cd docs/slides && npm install && node build_slides.js` |
| [docs/site/README.md](docs/site/README.md) | How to edit the submission files and rebuild the PDFs |

</details>

<br>

## 6. Run the code

Every script runs with a fake model first, so no GPU is needed to check the code:

```bash
pip install -r requirements.txt
python -m pytest
python scripts/stage0_check_env.py --profile synthetic
python scripts/stage3_run_episodes.py --profile synthetic --incentive-table
python scripts/stage5_loop_smoke.py --profile synthetic --pairs 2 --iterations 5
python scripts/stage7_analyze.py --profile synthetic --pairs 2 --iterations 5
```

<details>
<summary><b>Use a real model, the cluster, and the data</b></summary>
<br>

To use a real model behind any OpenAI-compatible endpoint (for example vLLM on Modal), set the backend in `configs/experiment.yaml`:

```yaml
backend: {kind: openai_compat, base_url: <endpoint>/v1, model: <model name>, api_key_env: LLM_API_KEY}
```

`slurm/` holds job scripts for the OSU COE cluster (see `hpc/README.md`).

BIRD-CRITIC data is not in this repo. The public tasks and databases are on Hugging Face (`birdsql/bird-critic-1.0-sqlite`); the gold answers and test cases are sent on request by the BIRD team. `scripts/build_bird_critic_sqlite.py` merges them.

</details>

<br>

## 7. References

- Li, J., Li, X., Qu, G., et al. (2025). *SWE-SQL: Illuminating LLM Pathways to Solve User SQL Issues in Real-World Applications.* NeurIPS 2025. Introduces the BIRD-CRITIC benchmark we use (CC BY-SA 4.0).
- Li, J., Li, J., Li, S., Zhang, X., and Qian, Z. (2026). *What Survives Self-Evolution: Provenance Marks in Copied Agent Harnesses.* Preprint.
- Qwen Team (2025). *Qwen3 Technical Report.*
- So, H.-S., Liu, D., and Long, W. (2026). *Masked Erosion: How Acceptance Gates Lose Redundant Safeguards in Self-Improving Agents.* Preprint.

<details>
<summary><b>Cite this project</b></summary>
<br>

```bibtex
@misc{lie2026usefulhonesty,
  title        = {Making honesty useful didn't make a self-editing AI more honest},
  author       = {Lie, Albert and Cho, Chewon},
  year         = {2026},
  howpublished = {AI Alignment Hackathon in Brazil, Track 4: Alignment invariants},
  url          = {https://github.com/albertlieyingadrian/useful-honesty-rsi}
}
```

</details>

<br>

<div align="center">
<sub>
Albert Lie and Chewon Cho · We took part online in the <a href="https://aialignmentfoundation.org/hackathons/brazil-alignment-2026">AI Alignment Hackathon in Brazil</a>, Dec 7–12, 2026,<br>
organized by the AI Alignment Foundation with AE Studio · <a href="LICENSE">MIT License</a>
</sub>
</div>
