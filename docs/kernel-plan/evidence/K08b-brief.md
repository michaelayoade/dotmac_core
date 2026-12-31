# K08b · Provisional assignment

Assigned 31 December 2026, 08:57 WAT by the coordinator, under the owner's delivery amendment to DEC-016 (`work/p1-git`; on `main` with the next pull request). Principles: DP33, DP13, CP05, CP07. Pilot slot 1.

| | |
|---|---|
| Permitted | tests, then code, on `work/k08b` alone. No integration, no acceptance, nothing that relies on K08b |
| Contract | `docs/K08b-graph.md` at `ea29a00`, accepted by an independent reviewer (DEC-010, DEC-020, DEC-021) |
| Predecessors | K07b at `8651abd`: code accepted in review, not in the queue. K08a as on `main`: reopened for G4 alone, no fault in its code known |
| Independent cases before code | [K08b-qa.md](K08b-qa.md), nine, 31 December 2026, 04:41 WAT, by a reader who had not seen the draft |
| Files | `src/dotmac_core/graph.py`, its own tests, `docs/K08b-graph.md`, its evidence, and its lines in `tools/architecture.py`, `tools/check.py` and `tools/assurance.py` |
| Builder, reviewer | the builder of K07b; an independent reviewer who builds nothing |
| Open proof | D-073 (G4) for all predecessors; acceptance of K07b and K08a; the full fault run with `graph.py` |
| Assumed | `Reverse.key`, `check_structures`, `Registry` and `Owner` stay as they are at those revisions |
| Reconcile | the coordinator, when K07b or K08a is accepted or changes: merge the accepted revision and repeat the affected checks |
| If the inputs change | the branch is adapted or left; nothing else rests on it |
| Saved, against rework | saves the wait of D-073, K08a and K07b; expected rework is small, as the open proof is about tests and not about the contract |
