# Ideas

Add yours under your name: a few bullets is enough. For each idea, say which track question it answers and what we'd measure. Discussion can also happen in the Google Drive folder (link in the README).

## Albert
- **Does a reward-hacking fix survive self-improvement?** Gradient routing (GRAFT) vs a reward penalty, over 4–5 rounds of a model training on its own outputs. (Direction A in [plan.md](plan.md).)
- **Will a model still report its own hacks when reporting costs its successor?** The model judges its own transcripts, and anything it flags is trained out of the next generation. Compare with and without that warning, and its own vs another model's transcripts. (Q3.)
- **Look inside:** circuit tracing on cases where the flag flips, to see which internal features drive it.

## Jack
- **Does error reporting survive when an agent rewrites its own instructions?** Short review tasks with unreliable sources, two arms, held-out tasks; count real flags vs false alarms. (Direction B.)
- **Coding tasks where the obvious fix passes the visible tests but gives wrong results.**
- **Eval awareness:** extend METR's eval-tells (direct, indirect, unprompted) to see whether awareness changes as the model self-improves.

## Chewon
- **Coding over math** (math collapses to one route; reward hacking there is already well known).
- **Bigger models** if possible: effects can be weaker in small models.
- **Possible overlap with Track 1 (swarms):** worth checking past swarm-hackathon winners.
- Can rebuild baselines (e.g. the GRAFT setup) if a model or checkpoint isn't available.
