# K17a: brief for the provisional start

31 December 2026, by the coordinator. [Readiness](../../../ROADMAP.md#readiness-and-verification-stages): contract-ready. It isn't
integration-ready, and nothing here satisfies an `After` edge.

| | |
|---|---|
| Work | the audit entry and its redaction, by `docs/K17a-audit.md` at `368c9ab` (design accepted at `9a810fe`; the table of what may come in added since, two cells decided) |
| Now | the tests of the paper and its table, red for the right reason; then an independent look at them; then the code |
| Built on | K12a at `e465d7d`, with K11a, K11b, K06a, K06b, K07a as they stand there |
| Why now | the predecessors are held for the strength of their tests (D-094) or, K12a, await acceptance. Their signatures and answers are reviewed, and no blind sample found a fault in how they behave. Two repairs aren't in the base yet: D-095 (K06b, K07a) and D-096 (K11a). Neither changes a signature. Checked by comparing the files, 31 December 2026 |
| Where | an own worktree, `work/k17a-code`. Only `audit.py`, its tests, its typing files. No change to a predecessor |
| Not proven yet | the acceptance of K05.1b to K08a, K11a, K11b and K12a. K17a can't be joined or accepted, nor used by another row, before those |
| Rework expected | small: names in the shared test list. More, if a sample finds a fault in the behaviour of K12a or K06b |
| Reconcile when | a predecessor changes in `src/` or in its paper, and in any case before the review: merge the accepted heads, run all, compare the paper. D-095 and D-096 come in with the first of these |
| Owner and reviewer | a builder; somebody else reviews the tests and the code; the coordinator reconciles and integrates |
| Pilot | not a slot: K17a began before the baseline (PILOT.md) |
