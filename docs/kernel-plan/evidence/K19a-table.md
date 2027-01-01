# K19a · What the table of what may come in changed

31 December 2026, by the author of the design, for DEC-026 (6). The [table](../../K19a-assembly.md#what-may-come-in) left two cells open.
The [independent cases](K19a-qa.md) are unchanged, and none has another outcome.

| Cell | Decided | By |
|---|---|---|
| a text that is no name in `enabled`: `""`, `"a b"` | `enabled: must be a frozen set of names`. Before, it was `: must be installed to be enabled`, a message without a subject | "names" means K04's; K08b judges `may_be_absent` so, in the same words. CP07, DP03 |
| faults that a module shows alone, but that 1a doesn't have: a link to a missing key of its own, a class written wrongly, a row owned twice | they stay in 6. The sentence that said only faults between modules are left for 6 was wrong, and is corrected | every application with that module shows them, on or off, so its author can't miss them. A second judge in `Module` would repeat K08b (CP03, DP07) |

**Tried** in a throwaway prototype on the code of K08b (`307e37d`), 3.12.15 and 3.13.16, no stand-in: every cell but those that say "can't come". Both type checkers and the linter pass.
So Q24, N1 and what is said of revisions no longer rest on the stand-in alone. It is evidence for the paper, not for the row.
