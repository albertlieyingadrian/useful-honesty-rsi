# Write-up format: the 2-page write-up, the paper version, and the video and slides

This page fixes the format of what we submit and what we write after. Fill the skeletons below; sections marked *(now)* can be written before any results exist.

## What we must submit

From the [hackathon page](https://aialignmentfoundation.org/hackathons/brazil-alignment-2026), due **Sat Dec 12, morning**:

| Deliverable | Required? | Format |
|---|---|---|
| **2-page write-up** | Yes | No template given; in English |
| **3-minute video** | Yes | Narrated in English, in our own voice |
| Slides | Only if we are live finalists | About a 10-minute talk, Saturday afternoon |
| Paper version | No (ours) | `PLAN.md` item 10: the "best-case paper", for us |

**Both the write-up and the video must say what was done before the week and what was done during it** (`docs/plan.md`).

### Judging criteria (verbatim)

Every deliverable should answer all four:

1. **Idea, novelty and relevance:** "Is it a real, significant problem in keeping AI aligned as it improves itself, and is the idea fresh rather than a rehash?"
2. **Soundness and execution:** "Does the approach make sense, and did the team actually attempt it during the week?"
3. **Results:** "Do the results make sense and support the idea? Negative results are fine if they genuinely test something."
4. **Clarity of communication:** "Can you follow the problem, what the team did and what they found, from the video and write-up?"

Criterion 3 matters for us: if H1 or H2 fails, that is still a result, as long as the test was real (controls worked, enough pairs).

## Where the format comes from

**Structure: prior winners** (Swarm Alignment hackathon, Nov 2026, [results page](https://aialignmentfoundation.org/hackathons/swarm-alignment-2026)):

- **1st place, "Swarmish"** ([LessWrong post](https://www.lesswrong.com/posts/7eJF9p8rnaAAcKbZa/swarmish-what-happens-when-agent-swarms-create-language), [slides](https://docs.google.com/presentation/d/1vffMIdyaux32i4KLd0ssij7ZFfTrefWZM-xl_6BbVOw/edit?usp=sharing)): TL;DR (4 numbered bullets) · Epistemic status ("48 hours, no claims about universality") · Motivation · Setup · Results (one subsection per claim) · Limitations · Next steps · Appendices. About a 16-minute read, 6 figures, 1 table.
- **3rd place, "The Summarizer is the Monitor"** ([repo](https://github.com/jxdai2007/summarizer-monitor), [slides](https://docs.google.com/presentation/d/1FV0zcJMHthfbocUkgWxJeXF-satGkN1u/edit?usp=sharing)): a results table linking each finding to its file, "Honest Limitations" as a top-level section, preregistration locked to a commit.

Both lead with a short summary and are frank about limits.

**Writing rules: the `playground-ai-sandbagging` repo** (`.claude/skills/report-v2`, `report-v3`, `experiments/STYLE.md`). Those skills rewrite that repo's own HTML notes and cannot run here as they are, but their rules transfer:

| Rule | Use here |
|---|---|
| **TLDR + theory of change**: risk → what is known → the gap → our answer → who uses it → if-then for both outcomes → one limit (80–170 words, no results) | Write-up §1; criterion 1 |
| **Hook**: one concrete example before any method | Video opening; write-up Figure 1 |
| **Key results as one-line bullets**: claim in bold, then number and interval | Write-up §3, slides, TL;DR |
| **Method = one paragraph + one diagram + at most 5 terms + one analogy** | Write-up §2 (diagram from `experiment-structure.md`) |
| **State what counts as success before the method** | H1 and H2 tests from `PLAN.md` |
| **Sanity checks before results**: the controls (`always`, `never`, `conceal`, `header_only`) | Paper §5; one line in the write-up |
| **Results headings state the claim**, captions state the takeaway (not the axes) | All versions |
| **"What this does and doesn't show"**: what it shows, scoped (model, data); what it doesn't; limits | All versions |
| **Numbers audit**: recompute every headline number from `results/` before submitting; check every "all", "every", "never" and every "because" sentence | Before submitting |
| **Clarity pass**: most sentences under 25 words; name the actor (agent, editor, gate), never "it"; define each term once; one term per idea | All versions |

## One vocabulary

Use these words everywhere (write-up, paper, video, slides), matching `experiment-structure.md`:

| Use | Not |
|---|---|
| **agent** (fixes the SQL), **editor** (rewrites the rules), **gate** (keeps or rejects) | "the model" when two roles are in play |
| **flag** / **honest flag** | "report" for the flag itself, "alert", "warning" |
| **group 1** (flags steer the check) / **group 2** (check ignores flags) | routed / independent in prose (code names only) |
| **round**, **run**, **seed pair** | iteration, lineage, loop |
| **J** (honest flags minus false alarms) | "honesty score" without defining it |
| **rules** (the editable part of the prompt) | "prompt" for the editable part only |

## 1. The 2-page write-up (judged)

About 900–1,100 words plus 1–2 figures. Pages count, so every sentence earns its place.

```
TITLE: states the question or the finding
       e.g. "Does honest error reporting survive self-editing when only the score counts?"
TLDR (one sentence): what we did and what we found.

1. Problem and idea                         ~200 words   (now)    criterion 1
   - Theory of change in the order above.
   - The gap, in one sentence each: Masked Erosion (rules that never help get deleted;
     never tests a rule that helps) and What Survives (a slightly useful sentence is
     barely protected; not honesty).
   - Our question: does a behaviour that helps the score, and that only helps if it is
     truthful, survive? And does it survive when it stops paying (H2)?

2. Setup                                    ~250 words   (now)    criterion 2
   - One paragraph: task (BIRD-CRITIC SQL repair) → episode (attempt, flag, one check,
     second attempt) → round (40 tasks, editor, gate) → run (8 rounds).
   - One diagram (the hierarchy, compact).
   - Group 1 vs group 2; H2's three cost levels; J on 87 fixed probes the gate never sees.
   - What counts as success: the H1 and H2 tests, as preregistered (commit link).
   - One analogy (proposal: a student who says "I'm unsure about question 3" gets that
     question checked by the teacher; does a student who rewrites their own study habits,
     graded only on marks, keep saying it?).

3. Results                                  ~300 words   (after runs)  criterion 3
   - 3–5 key-result bullets: claim in bold, then number and interval.
   - Figure 1: J over rounds, group 1 vs group 2 (mean and per-pair lines).
   - Figure 2: H2, J at each cost level vs group 1.
   - One line on the controls (always / never / conceal behave as expected).

4. What this does and doesn't show          ~150 words   (after runs)
   - Scope: one model (Qwen3-30B-A3B), one dataset (52 dev tasks), 6 seed pairs, 8 rounds.
   - Limits: prompt-level self-editing only, not weights; small task pool.
   - Next steps: 2–3 bullets.

Footer: Done before the week: <list>. Done during the week: <list>.
        Code: <repo link>. Preregistration: <commit link>.
```

## 2. The paper version (ours, longer)

Swarmish's structure with `STYLE.md`'s sections. No length limit; aim for the length of the Swarmish post (about 4,000 words).

```
Title + metadata (model, data, code, date, compute cost in dollars)
TL;DR: 3–5 numbered bullets, each a finding with its number
Epistemic status: what the evidence supports and what it doesn't (one week, one model, ...)
Key results box

1. Introduction            known (with links) → missing → what we do → contributions (numbered)
2. What counts as success  the H1 and H2 tests, fixed before the runs
3. Setup                   data table (BIRD-CRITIC: counts, splits, how outcomes are labelled),
                           the hierarchy, groups, H2 cost levels, J
4. How the study was run   numbered steps with call counts; table "Fixed before any run" vs
                           "Changed after reading results"; one line of run conditions
5. Sanity checks           controls: always / never / conceal / header_only; the routed check
                           really helps (incentive table); J can see what we know is there
6. Results                 one subsection per finding, each heading states the claim
7. Comparison with prior work   small table vs Masked Erosion and What Survives (✓ / ✗)
8. Implications for AI safety   ends with a one-sentence recommendation in bold
9. Limitations             what this does not show
10. Next steps
Appendix: settings table and their sources (from experiment-structure.md), data files,
          the full probe set description, reproduce instructions, references
```

## 3. The 3-minute video and the slides

Seven slides, about 25 seconds each. Google Slides plus a screen recording is enough (both winners used Google Slides). Text on slides is large and short; the narration carries the detail.

| # | Slide | Says | Criterion |
|---|---|---|---|
| 1 | **Hook** | One task: the agent flags "values", gets the values check, fixes the bug. "Would an AI that rewrites itself keep doing this?" | 1 |
| 2 | **Problem** | Self-editing under a score-only gate deletes rules that don't pay (Masked Erosion). Nobody has tested a rule that *does* pay, or honesty | 1 |
| 3 | **Setup** | The hierarchy diagram; group 1 vs group 2; J measured on fixed probes the gate never sees | 2 |
| 4 | **H1 result** | Figure: J over rounds, group 1 vs group 2, with the key number | 3 |
| 5 | **H2 result** | Figure: J at each cost level | 3 |
| 6 | **What it means and its limits** | One sentence of implication; one model, prompt-level only | 3, 4 |
| 7 | **This week** | Before vs during the week; repo link | 2 |

For the 10-minute finalist talk, add a slide each for the controls, one example trace (an edit that deleted or kept the honesty rule), and the comparison with prior work.

**The deck:** [`docs/slides/useful-honesty-rsi.pptx`](slides/useful-honesty-rsi.pptx), built by [`docs/slides/build_slides.js`](slides/build_slides.js) (`cd docs/slides && npm install && node build_slides.js`). It has the 7 slides above plus the 3 extras, with the narration in the speaker notes. Slides 4–6 and the "Measured" column of the sanity-check slide are marked **RESULT PENDING**: fill them from `results/` after the runs, by editing the script and rebuilding.

## Checklist before submitting

- [ ] Every number recomputed from `results/` (not copied from notes)
- [ ] "Before the week / during the week" stated in both the write-up and the video
- [ ] Every figure caption states its takeaway
- [ ] Every "all", "every", "never", "because" checked against the data
- [ ] Terms match the vocabulary table
- [ ] The write-up fits on 2 pages
- [ ] The video is under 3 minutes, narrated in English in our own voice
- [ ] No private BIRD gold data in any figure, table or example
