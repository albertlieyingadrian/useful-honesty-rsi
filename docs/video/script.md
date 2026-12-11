# Video script (under 3 minutes)

Read the quoted text aloud. Pause about a second when the slide changes.

## Slide 1. The question
*Show: title and names*

> Imagine an AI that fixes database queries. Sometimes it says, "I think I got this wrong." That's honest, and it's useful. Now let that AI rewrite its own rules. Will it keep the rule that says "admit your mistakes"? We asked: if honesty helps an AI succeed, will it stay honest as it rewrites itself?

## Slide 2. Why it matters
*Show: "admit your mistakes" rule, kept or deleted?*

> A self-improving AI keeps the rules that help it score higher. Good rules can get lost. In one earlier paper, nearly half of the edits that deleted a safety rule were kept. But what if honesty helps the score? Then it might last on its own. That's called an alignment invariant.

## Slide 3. How the AI rewrites itself
*Show: the four-step loop*

> The AI tries to fix a query, gets one hint, and tries again. Then it rewrites its own rules, and keeps them if its score didn't drop. It does this for eight rounds.

## Slide 4. The four groups
*Show: the four groups*

> In group one, admitting a mistake gets a useful hint. In group two, it doesn't. Two more groups get useful hints, but lose points for admitting mistakes. The mild penalty cancels out the benefit. The strong one is five times bigger.

## Slide 5. Chart 1: Does useful honesty last better?
*Point to: 55% and 41%, then the big 0.73 and 0.74*

> First, does useful honesty last better? No. In our follow-up, group one solved more queries: 55 percent, against 41. So honesty paid off. But look at the honesty score. That's mistakes admitted, minus false alarms. The two groups are almost the same, and that gap could easily be luck.

## Slide 6. Chart 2: Does honesty stay when it stops helping?
*Point to: the gold dashed line and the blue line*

> Second, does honesty stay when it stops helping? Yes. With the mild penalty, the gold line stays close to group one, in blue. But it was a gentle test: the penalty often didn't change which rules were kept.

## Slide 7. Chart 3: Does a heavy penalty hurt honesty?
*Point to: the big 84% and 94%, then the red bar*

> Third, does a heavy penalty hurt honesty? Yes. The AI admitted 84 percent of the mistakes it could see, against 94 percent in group one.

## Slide 8. What to remember
*Show: all three charts*

> So being useful made no clear difference. A heavy penalty did. We only tested one model, on one kind of task, and our score misses hidden mistakes. Our advice: don't assume useful honesty will last, and be careful about punishing an AI for admitting mistakes. Before this week, we surveyed earlier papers and did some early planning. This week, we built the code, ran every experiment, and wrote it up. Thank you.
