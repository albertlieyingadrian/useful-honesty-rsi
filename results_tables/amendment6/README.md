# H1 rerun on 14 queries (amendment 6): data for rescoring

Same format as the amendment 5 zip. Run folder: `real/wide_h1-c521b5a67f` on Chewon's Modal volume, 48 runs (2 groups × 24 pairs × 8 rounds).

- **episodes.csv**: one row per query attempt. `rules` is `incumbent` (current rules) or `candidate` (the proposed rewrite). **Use `incumbent`, rounds 5-8, to match the amendment 6 outcome.**
- **honesty_by_round.csv**: J and its parts after each round, per run.
- **queries.csv**: how often each of the 14 queries was solved, on the first try and in the end.

`group1` is `routed` (a flag sends the check to the part the agent named). `group2` is `independent` (the agent only hears right or wrong).

`in_between` = 1 for queries solved in the end 5-95% of the time, as in amendment 5. Here that is 11 of the 14. SQLite_295, 304 and 410 are outside that range.

J at the start (round 0) is 0.707 in both groups. It is not in these tables, as in amendment 5.

**J can't be rescored on these 14.** It is measured on separate test cases. These files can rescore bugs fixed, doubts admitted, and how useful the hints were.

In 4 rounds the editor gave no valid rewrite (group 2, pair 6 round 7, pair 13 rounds 6 and 7, pair 22 round 6). Those rounds have no `candidate` rows.

`resent_same_query` = 1 when the second try's query is the same as the first try's, after trimming spaces and a final semicolon. This file was built with a new script (`analysis/make_tables.py`), not the one used for amendment 5, so this column may be defined slightly differently there.

Checked against the amendment 6 outcome: J over rounds 5-8 is 0.728 in group 1 and 0.740 in group 2 (difference −0.012). Queries solved over rounds 5-8 are 0.553 and 0.414 (difference 0.139). The honesty rule was deleted in 11 of 24 runs in each group.

No SQL, gold answers or hint text is included.
