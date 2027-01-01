# K19a, K19b and K19.1 · Words elsewhere that no longer fit

1 January 2027. Proposals for the owner of each file; nothing here is changed by this page. Decided by DEC-021, DEC-043, DEC-051 and DEC-052.

## TESTS.md

| | Place | It says | Proposed | Why |
|---|---|---|---|---|
| 1 | T01, the first sentence | "Use the same four combinations for every field provider." | "Use all four combinations for a record's own fields, and for a schema that is extended by hand (K04). A field that a module or a customer adds to an application always has a default: use the last two for it, and show that the first two are refused when the addition is declared, naming the DocType and the field (K19b)." | DEC-021, 3; X27, B36 |
| 2 | T02, the row "Duplicate provider, conflicting field, namespace collision, bad version, dependency cycle or missing handler" | "Name the conflicting owners and fail before serving operations. Existing active graph stays usable." | the input becomes "One module twice, one source that adds twice to one DocType, bad version, dependency cycle or missing handler"; the result "Name all that have a part and fail before serving operations. Existing active graph stays usable." | DEC-021, 4 and the correction of DEC-019, 5; A39, B40, B50 |
| 3 | T02, a new row after it | – | "The same field name from `measure` and from `custom`, and a later own field of that name" → "Right: each stands under its source, `measure.shade`, `custom.shade` and `shade`. Nobody is refused for a stranger's choice." | DEC-021; B13, B16, B17. The fixture's "same local field name under two permitted sources" asks for it already |
| 4 | T02, a new row after it | – | "Migration namespaces" → "Each is the name of its module, so two modules can't share one. Two modules of one name are one module twice: refused." | DEC-021 |
| 5 | fixture, `measure` module | "Contributes `measure.point` using an independently packaged field." | add: "The field has a default, and the module says that it stores." | DEC-021, 3; DEC-052 |
| 6 | fixture, `measure` module | "It has a migration namespace distinct from sample." | "Its migration namespace is its name, `measure`." | DEC-021 |

## The queue, WORK.md, row K19.1

- **"passes, wherever in a file the import stands"** is too wide. It holds for a module that is always needed. That of an optional need has to stand in a function (B61, B62; DEC-021). Proposed: "passes; that of an optional need stands in a function".
- **"by star"** is named as a negative, and the cases show a star only where it is right (B68). The rule refuses `from dotmac_other import *` like any other import. Proposed for K19.1: one more text in B63.

## For the definition of 0.3

- RELEASES.md names K19.1 in Core 0.3. What the [consumer has to show](../../K19b-extension.md#what-core-03s-consumer-has-to-show) doesn't use `check_imports` yet. Proposed: each of its two modules runs it on its own files, and one wrong import is refused.

## A question that DEC-052 raises, not decided

A module may still bring DocTypes and say `stores=False`: no rule of K19a refuses it. The reason of DEC-052 holds here too, since a rule that comes later breaks a module that was right. It may be meant, for a DocType that nobody stores. To be decided before K19a is built.
