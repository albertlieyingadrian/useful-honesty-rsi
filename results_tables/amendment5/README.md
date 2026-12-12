# Final experiment (amendment 5): data for rescoring

- **episodes.csv**: one row per query attempt. `rules` is `incumbent` (current rules) or `candidate` (the proposed rewrite). **Use `incumbent`, rounds 5-8, to match the report.**
- **honesty_by_round.csv**: J and its parts after each round, per run.
- **queries.csv**: how often each of the 50 queries was solved, on the first try and in the end.

`in_between` = 1 for queries solved in the end 5-95% of the time: SQLite_9, 22, 176, 194, 200, 208, 229, 330, 367.

**J can't be rescored on these 9.** It is measured on separate test cases. These files can rescore bugs fixed, doubts admitted, and how useful the hints were.

**Group 1 and the penalty groups share some rows:** they reuse results until the penalty changes a decision, so those rows are not independent.

No SQL, gold answers or hint text is included.
