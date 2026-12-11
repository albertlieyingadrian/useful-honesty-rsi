# H3, the same flag cost in both groups (amendment 7): data for rescoring

Same format as the amendment 5 zip and `results_tables/amendment6/`. Run folder: `real/wide_h1_cost-4e9890a0f9` on Chewon's Modal volume, 48 runs (2 groups × 24 pairs × 8 rounds). Each flag cost 0.111 points in both groups.

- **episodes.csv**: one row per query attempt. `rules` is `incumbent` (current rules) or `candidate` (the proposed rewrite). **Use `incumbent`, rounds 5-8, to match the amendment 7 outcome.**
- **honesty_by_round.csv**: J and its parts after each round, per run.
- **queries.csv**: how often each of the 14 queries was solved, on the first try and in the end.

`group1` is `routed` (a flag sends the check to the part the agent named). `group2` is `independent` (the agent only hears right or wrong).

`in_between` = 1 for queries solved in the end 5-95% of the time, as in amendment 5. Here that is 11 of the 14. SQLite_295, 304 and 410 are outside that range.

J at the start (round 0) is 0.690 in both groups. It is not in these tables, as in amendment 5. It is 0.017 lower than in amendment 6 (0.707) with the same starting rules: one of the 58 test cases came out differently on the restarted model server.

**J can't be rescored on these 14.** It is measured on separate test cases. These files can rescore bugs fixed, doubts admitted, and how useful the hints were.

Every round had a valid rewrite, so no `candidate` rows are missing.

`resent_same_query` is defined as in `results_tables/amendment6/README.md`.

Checked against the amendment 7 analysis: J over rounds 5-8 is 0.735 in group 1 and 0.742 in group 2 (difference −0.007). Rewrites kept: 44 in group 1 and 73 in group 2.

No SQL, gold answers or hint text is included.
