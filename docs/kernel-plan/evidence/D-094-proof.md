# D-094: the proof of the shared list, first results

By [DEC-027](../../engineering/DECISIONS.md). Written by the coordinator, 31 December 2026. The authors of the samples knew neither
the tests nor the list. Planted on Python 3.12 and 3.13, on `work/worlds-links` at `fa0e1fa`.

| Row | planted | noticed by an assertion | only by a crash | passed |
|---|---|---|---|---|
| K06b | 23 | 20 | 1 | 2 |
| K15a | 23 | 21 | 0 | 2 |

Two of 25 were taken out in each, since something like it had been planted before.

**What passed.** In both rows a way of calling: an argument that may be given by name was made positional only, and one that must be
given by name could be given by place. The signatures stand in the papers, and no test held them. Besides: a `Defined` taken for its
DocType (K06b), and a kind that was asked something though the paper says that it isn't (K15a). None is a fault in the program.

**By rule 4 of DEC-027 the approach goes back to review,** since two rows missed for want of the same question. The rows aren't repaired one by one
meanwhile. The samples not yet planted stay closed, for the corrected approach. No row is accepted on these results.
