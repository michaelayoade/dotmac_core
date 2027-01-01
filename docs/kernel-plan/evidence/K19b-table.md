# K19b · What the table of what may come in changed

31 December 2026, by the author of the design, for DEC-026 (6). The [table](../../K19b-extension.md#what-may-come-in) left four cells open.
The [independent cases](K19b-qa.md) are unchanged, and none has another outcome.

| Cell | Decided | By |
|---|---|---|
| a link in quotes in an `Adds`, `Ref["Node"]` | refused when the `Adds` is made, a customer's too: `sample.node: must be given links without quotes, unlike near`. K08b never takes one in an added field, but sees it only once the DocType is there: while `sample` is off or absent it stood in `waiting`, and whoever installed `sample` later was refused | a contribution's own rules are told to its author (DEC-021, 10); CP05. K08b keeps its rule |
| wrong arguments of `check_imports` | three messages, ahead of all others. `libraries="shop"` was taken as the libraries `s`, `h`, `o` and `p`, and `None` ended in an error of Python | TRUST 2; CP07 |
| one package as that of a module and as a library, or as one of Python's | the module's counts, so an optional one still has to wait | the stricter one; otherwise a library named by mistake hides a need (CP07) |
| the order of `waiting` | by source, then by `to` | as every other tuple here (CP09) |

Nothing here widens what is accepted, and no other row changes.

**Tried** in a throwaway prototype on the code of K08b (`307e37d`), 3.12.15 and 3.13.16, no stand-in: every cell but those that say "can't come". Both type checkers
and the linter pass. In 50,665 states of on and off of four modules with random needs, links, revisions and customer's fields, 7 refused nothing that 6 took. It is evidence for the paper, not for the row.
