# D-094, K11b: the small world of `context.py`

Planted one at a time in a copy of `src/`, the world test alone, on Python 3.12.15 and 3.13.16. A fault
counts only if the test failed by an `AssertionError` in its call. The world passes without a fault.
The 3600 runs of the fault check and `tools/faults.py` itself were not run.

| Kind | What was tried | Planted | Noticed |
|---|---|---:|---:|
| The review's survivors | middle entry and line, giver and time remembered, store shared, delegation retained, single line withdrawn, wrong grant | 9 | 9 |
| Position | only some entries, actors, lines or names judged; lines cut | 10 | 10 |
| Remembered | delegation, withdrawal, refusal, store and clock over a failure, correlation, actor's time | 8 | 8 |
| Side by side | clock, mark or entries shared | 4 | 4 |
| Answers of storage | each part of "fits together", service, giver, form of the pair | 11 | 11 |
| Time | the ends of evidence and delegation | 3 | 3 |
| Order | reasons in another order; storage or clock asked too often or too early | 6 | 6 |
| **Total** | | **51** | **51** |

Time on this Mac: 0.3 s. Outside the world: see [K11b](../../K11b-context.md#the-small-world).
