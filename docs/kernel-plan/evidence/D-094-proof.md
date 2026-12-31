# D-094: the proof of the shared list, first results

By [DEC-027](../../engineering/DECISIONS.md). Written by the coordinator, 31 December 2026. The authors of the samples knew neither
the tests nor the list. Planted on Python 3.12 and 3.13, on `work/worlds-links` at `fa0e1fa`.

| Row | planted | noticed by an assertion | only by a crash | passed |
|---|---|---|---|---|
| K06b | 23 | 20 | 1 | 2 |
| K15a | 23 | 21 | 0 | 2 |
| K07a | 25 | 21 | 1 | 3 |
| K08a | 23 | 18 | 1 | 4 |
| all four | 94 | 80 | 3 | 11 |

Two of 25 were taken out for K06b, K15a and K08a, since something like it had been planted before.

**What the shared list added: next to nothing.** The same 94 on the tests just before it (`6781d9d`, Python 3.12): 78 noticed, against 80
with it. K06b 19 and 20, K15a 20 and 21, K07a 21 and 21, K08a 18 and 18. The trial that spoke for the list, 24 of 26, was made by the author
of the list, who knew the mistakes. DEC-026 had called that weak proof, rightly. The work on it is stopped until the review is done.

**What passed.** Mostly something that looks right and must be refused: a `Defined` taken for its DocType (K06b, K08a), an accented letter in
an owner's name, a short name for a full key, bytes for a text (K08a). Then a way of calling, in three rows: an argument that may be
given by name was made positional only (K06b), or one that must be given by name could be given by place (K15a, K07a). Then class
names in another alphabet, or that are soft keywords (K07a), and a kind that was asked something though the paper says that it isn't
(K15a). The list held what is allowed. It didn't hold what is nearly right, nor how a thing is called. None is a fault in the program.

**By rule 4 of DEC-027 the approach goes back to review,** since all four rows missed, and for want of the same examples and questions. The rows aren't repaired one by one
meanwhile. The samples not yet planted stay closed, for the corrected approach. No row is accepted on these results.

## The trial on K08a (DEC-030, 3)

A new author wrote 40 mistakes for `registry.py`, sealed as `84b61cca…0128` before the builder named a head. They are planted on `eccda35`, the
tests before the trial, and on those with it. The trial carries if at least half of what passed before is noticed. Fixed beforehand.

Before the trial, on both versions: 30 of 40 noticed by an assertion, 5 only by a crash, 5 passed. None was taken out. "Half of what passed"
is made precise now, before the new tests are known: at least 3 of the 5 that passed are noticed by an assertion, and at least 4 of the 5
that only crashed.

**Result: the trial failed.** On both versions 33 of 40 are noticed by an assertion, 3 only by a crash, 4 pass. Of the 5 that had passed 1 is
noticed (3 were asked for), of the 5 that had only crashed 2 (4 were asked for). By kind of check: right uses as claims added 2, signatures 0,
near misses 1, silence 0. No fault in the program was shown. What still passes: digits sorted as numbers, names sorted by their parts, a
field called `id` refused, a class found by its name as text. What still only crashes: a property read outside a claim, and twice an object
that is gone, given to the call.

## New samples for K07a and K08a (DEC-031)

Sealed before the repair of the known misses was named: K07a, 25 mistakes, `f3197ad6…a33b`; K08a, 25 mistakes, `48bb4d56…4eab`.

**Result on the repaired tests, both versions the same.** All 90 known mistakes of the two rows are noticed by an assertion (K08a: 40 and 25; K07a: 25).
The new samples: K07a 20 of 25 noticed, 5 passed; K08a 16 of 22, 6 passed, 3 taken out as near variants. No crash, and no fault shown in the program. Both are
over the limit of 4 in 25, so both rows stop (DEC-031, 4). The author of K07a's sample had seen a table of cases in the paper of K04, another row.
Most of the misses add a rule that nobody asked for. Each author must also avoid all mistakes planted before, which makes every round harder.
The cause and the measure are with two independent reviewers. No further sealed sample is opened until they have answered.

**Nothing is taken out any more.** The coordinator had asked for near variants to be left out of a sample. One of three left out of K08a's passes, so that
K08a missed 7 of 25. The four left out for K06b and K15a were planted afterwards on the version measured then: all noticed. With them K06b missed 3 of 25 and
K15a 2 of 25, both below the limit. All earlier hand-made faults of K11a (38), K11b (38) and K06a (18) were replayed on their repaired tests: all noticed.

## All hand-made faults again, on the repaired tests

Planted by the runner of the samples, not by the builders; the same on 3.12 and 3.13 unless said. Corrected: the faults that the builders planted
themselves, listed in the evidence of each module, aren't among them. They were noticed before the tests were rewritten, and are planted again before a row is accepted.

| Row | Faults | Noticed by an assertion | Not |
|---|---|---|---|
| K06a (`84036f9`) | 18 | 18 | |
| K06b (`86e8c15`, the last three on `542e99a`) | 103 | 102 | 1: which of two refusals comes first; the paper says that this isn't promised |
| K07a (`542e99a`) | 68 | 68 | |
| K08a (`542e99a`) | 153 | 153 on 3.12 | 1 on 3.13: with it the module can't be loaded at all, so there is no program to test |
| K11a, K11b (`a7bceb9`) | 38 each | 38 each | |
| K15a (`86e8c15`) | 99 | 97 | 2: judged by somebody else and the coordinator; what differs is the identity of a tuple, and a class after its module was loaded again; no paper promises either |

One old fault of K08a no longer fits the source; a near one was planted in its place. These are known faults. They say nothing on what a new sample finds.

## The last measure (DEC-035)

50 mistakes a row, 25 by an author of each of two models, from a copy of the source and papers without tests. Earlier mistakes may be repeated. 8 of 50 not
noticed by an assertion stop a row; nothing is taken out. Sealed before planting:

| Row | First author | Second author |
|---|---|---|
| K05.1b | `4f0fbd17…c8ce` | `1077695e…c16b` |
| K05.1c | `2e53c60e…ff0f` | `78463ece…4172` |
| K06a | `3cf14782…36a0` | `2b312ebb…2ddb` |
| K07a | `544d41ac…7843` | `cc237aa3…54a5` |
| K08a | `163d3394…0f74` | `f978aa19…f555` |
| K11a | `b348e33c…2c86` | `dbaa11f0…e7d2` |
| K11b | `cc2a6c58…5f10` | `469e777e…239f` |

The samples sealed earlier, opened as finders on the joined tests (`6ea75cb`), the same on both versions: K06a 20 of 25 noticed by its own tests, one more by another
row's, 4 pass. K11a 23 of 25. K11b 24 of 25; its miss would let a host's error text reach the caller, and counts as one of access. All are repaired before the last measure.

**Result for K07a and K08a on `6ea75cb`, the same on both versions: all 100 noticed by an assertion of the row's own tests.** Nothing was taken out, and all applied.

| Row | Planted | Not noticed | Repeats of earlier ones | New | Different ones among the new |
|---|---|---|---|---|---|
| K07a | 50 | 0 | 19 | 31 | 25 |
| K08a | 50 | 0 | 37 | 13 | 11 |

Both stay below the limit. The measure is easier than the one before, since repeats count; of the 36 different new ones none passed either (K08a's
numbers corrected: its builder's own list of faults had been left out of the comparison; K07a's hasn't been compared with it). That doesn't show that no
likely mistake passes.

**Result for K11a and K11b on `cb17fbc` and K06a on `c35ca8a`, the same on both versions.** Nothing was taken out, and all applied.

| Row | Planted | Not noticed | Repeats of earlier ones | New | Different ones among the new |
|---|---|---|---|---|---|
| K06a | 50 | 0 | 36 | 14 | 10 |
| K11a | 50 | 0 | 34 | 16 | 15 |
| K11b | 50 | 1 | 27 | 23 | 22 |

The miss of K11b counts as one of access: with it, a stored delegation with a DocType written ` sample.note ` gives a context, though it must be refused. No right is
added by it and nothing of another tenant is shown. By DEC-035 (access is stricter) it stops K11b, whatever the figure. The same mistake, a key that is trimmed, passed in
K06a's earlier sample and was repaired there only: a repair by cause must look at every row that takes a text.

**A class of mistake looked for in every row (D-102).** After K06a and K11b had each missed a trimmed key, a trim, a change of case and another spelling of accents were
planted, one at a time, at each place outside the access rows that takes a name, key or text; the same on both versions. 35 of 63 weren't noticed, also in rows whose last
measure had missed nothing:

| Row | Planted | Not noticed before | Left |
|---|---|---|---|
| K04, K05, K01 | 33 | 18 | 5 |
| K06b | 3 | 2 | 0 |
| K06c | 3 | 3 | 1 |
| K07a | 6 | 2 | 0 |
| K08a | 6 | 2 | 0 |
| K15a | 12 | 8 | 0 |

The six left change nothing that can be seen, or the papers said nothing; for those the papers now get a sentence. So a sample without a miss doesn't show that a
whole class is covered: looking for one class in every row found more than 50 mixed mistakes in one.

**K05.1b, finders and known faults on `01208eb`, the same on both versions; before its last measure.** Own tests only, since its modules go out in Core 0.1 without the
later rows.

| | Planted | Noticed by its own tests | Only by another row's | Only a crash | By nothing |
|---|---|---|---|---|---|
| finders, three sealed samples | 75 | 63 | 5 | 3 | 4 |
| known faults, two of them controls | 59 | 49 | 6 | 0 | 4 |

One known fault had been marked as changing nothing that can be seen; that was wrong. All are being repaired, and every fault with that mark is tried again.

**Independent access review of K11a and K11b on `c596018`.** The program is sound: no way in, no extra right, nothing that outlasts its end; about 43,000 texts one
character away from a right one judged correctly. The tests aren't: the reviewer planted 107 mistakes of kinds that no list held; 10 change nothing, 43 of the other 97 pass,
and 28 of those concern access. So neither row is accepted, though K11a had missed 0 of 50 in its last measure. In repair, by the classes the reviewer names.

**The full run on `ee36fbe`** ([52976258236](https://github.com/michaelayoade/dotmac_core/actions/runs/52976258236), 23 minutes): on each version 1,850 of 1,853
generated faults noticed, all 29 controls clean, nothing ran too long (D-101). The three left are in one line of `conformance.py` (K05.1c). K15a (132 of 132) and
K08a (64 of 64) are accepted again on it; the others wait for their own proof.

**The last measure of K05.1b and K05.1c, on `73abde0`, the same on both versions; own tests only.** K05.1b missed 0 of 50 (38 repeat an earlier mistake, 12 are new). K05.1c missed 1 of 50
(25 repeat, 25 are new, 23 of these different): a settings record with a `ChoiceField` accepted when kinds of our own are recognised by the name of their module; a test is being added. 11 entries were planted in
today's words, none left out. Replay: K05.1b 500 of 504, K05.1c 135 of 135, the files of K05.1a 201 of 202; those that pass are two controls and two mistakes without a visible effect.

**The full run on `73abde0`** ([52998851406](https://github.com/michaelayoade/dotmac_core/actions/runs/52998851406), 22 minutes): on each version 1,903 of 1,903 generated faults noticed, all 29 controls clean.
