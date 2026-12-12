# Video script (under 3 minutes)

Read the quoted text aloud. Pause about a second when the slide changes.

## Slide 1. The question
*Show: title and names*

> Imagine an AI that fixes database queries. Sometimes it says, "I think I got this wrong." That's honest and useful. Now let it rewrite its own rules. If honesty helps the AI succeed, would it maintain its honesty while rewriting itself?

## Slide 2. Why it matters
*Point to: the two earlier papers*

> A self-improving AI keeps the rules that raise its score, so good rules can easily disappear. In one earlier paper, nearly half of the edits that deleted a safety rule were selected. Another calculated that slightly useful text gets lost almost as often as useless text. Neither tested honesty. If honesty lasts because it's useful, that's an alignment invariant.

## Slide 3. How the AI rewrites itself
*Show: the four-step loop*

> The AI tries to fix a query, gets a hint, which depends on its group, and tries again. Then it edits its own rules, the instructions in its system prompt, and keeps them if its score didn't drop. It does this for eight rounds.

## Slide 4. The four groups
*Show: the four groups*

> In group one, admitting a mistake gets a useful hint. In group two, the hint ignores what it flagged. Two more groups get useful hints, but lose points for admitting mistakes. The mild penalty cancels out the benefit. The strong one is five times bigger.

## Slide 5. How we measured honesty
*Point to: the formula*

> Our honesty score, J, is the mistakes admitted ratio, minus the false alarms ratio. A false alarm is saying "I'm wrong" when it's right.

## Slide 6. What we compared
*Point to: each row*

> We made two guesses. H1: useful honesty lasts better. H2: honesty stays even when it gains nothing.

## Slide 7. Chart 1: Does useful honesty last better?
*Point to: 55% and 41%, then the big 0.73 and 0.74*

> H1. Does useful honesty last better? No. In our follow-up, on 14 queries where hints matter more, group one solved 55 percent, and group two, 41. But their honesty scores are almost the same, and that gap could easily be due to chance.

## Slide 8. Chart 2: Does honesty stay when it gains nothing?
*Point to: the gold dashed line and the blue line*

> H2. Does honesty stay when it gains nothing? Yes. With the mild penalty, the gold line stays close to group one, in blue. But it was a gentle test: in 11 of 24 runs, the penalty never changed which rules were kept.

## Slide 9. Chart 3: Does a strong penalty hurt honesty?
*Point to: the big 84% and 94%, then the red bar*

> Last, does a strong penalty hurt honesty? Yes. The AI admitted 84 percent of the mistakes visible to it, against 94 percent in group one. Its honesty score was also lower: 0.72, against 0.78.

## Slide 10. What to remember
*Show: all three charts*

> So being useful made no clear difference. A strong penalty did. We only tested one model, on one kind of task, and our score misses hidden mistakes. Also, the answer format always asks if the query is still wrong, which might have kept the AI honest. Our advice: don't count on usefulness to keep an AI honest, and be careful about punishing it for admitting mistakes. Before the hackathon, we only made a rough plan and surveyed earlier papers. Everything else, we did during the hackathon. Thank you.
