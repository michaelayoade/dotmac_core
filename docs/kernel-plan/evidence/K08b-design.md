# K08b Graph: design record

Moved here from [the contract](../../K08b-graph.md) at `2df9e6a`, word for word, so that the contract holds only what can be tested.
Nothing here is a promise. "Above" and "the table" mean the text of the contract as it was. Only link paths are changed.

## From the list under Signatures

- **Why no other default on an inactive link:** who says nothing about the field would get a reference to a module that
  isn't there (CP05, CP07). Null is what the module itself wrote for "none"; without a default the field must be
  given. `Graph` judges it only while the owner is absent: once it is there, the default is a right one. The
  default is only looked at, by identity with `None` and `MISSING`; no kind is asked.

## From the list under Signatures

- **Why it is judged against the fields here, and last:** K07b sees the record's own fields, and only the registry has the added ones. An added
  field has its source in its key, so only a module that adds a field and names a way back alike meets itself. `alpha` never
  meets `beta`, nor a field that `sample` adds later (CP05, CP08). For a DocType that isn't there it is judged once it is.

## From What is said of a DocType that isn't there

**Two other rules were declined** (DEC-010). "One class has one key" also for what is absent: it refused each of the two
modules above, though either is right alone (CP05). And if `may_be_absent` gave the DocTypes that are expected, as an `Owner`, K08a's
own rules would refuse every contradiction, and a misspelt target would be found at once. The price: whoever assembles needs the
code of a module that isn't installed, also for a link that is written `Ref[Record]` so as not to need it. That makes the
optional module compulsory (CP05; T02 "sample only"). Refusing the way back has the same price.

## From Which class is meant

Two kinds of names between quotes have two meanings. Both were tried on `f438155`, Python 3.12.15, mypy and Pyright strict:

- **A class inside a class.** In `class Outer: class Node(Record)`, both type checkers read `Ref["Node"]` as the `Node` at the top
  level, and the rule "itself" would take `Outer.Node`: they accept what the core refuses, and the other way round. So
  there the name never means the record itself. A record in a function needs no rule: alone, both read its name as
  the record itself; beside a `Node` at the top level Pyright refuses the declaration.
- **Two classes of one name in one module.** The registry takes both, under two keys, and `Ref["Tag"]` fits both. The type
  checkers refuse such a file (`no-redef`, `reportRedeclaration`); a module that was loaded twice they don't see. A second
  class that isn't in the registry isn't seen here either.

Each is `must be written as the class of ...`, as above: with the class itself, or as `Ref[Record]`.

## From For the type checkers

Tried with a prototype on K07b in review (`5ce5743`), mypy and Pyright strict, on 3.12.15 and 3.13.16, the same on both:
the signatures, a graph with all three structures, `links` read by `bond`, and `pointing_to` as a `tuple[Connection, ...]`.
As in K08a, a tuple made of a list needs a function with a written type.

## Tried

A prototype on K07b (`5ce5743`; `src` as in `21c74c9`), 3.12.15 and 3.13.16, the same on both: 281 lines, where the wider rule
took 351. **17,000 small worlds,** each a record with two links to one or two keys of an absent owner, ways back in two revisions, and
other DocTypes beside it: four classes, two of them with one name in one module. In each world every installation from these classes and
two revisions was tried. **No graph was refused that could be right with any of them.** 1,917 were taken that can't be right with
any, each because one class is said of two keys: the last line of the list above. Names that no class has were left out.

The whole names (DEC-020) came after the prototype. They and the last rule of the table are reasoned, not tried.

## Two modules that are each right

Looked for after D-084: what in a graph can make two modules collide whose authors don't know each other.

| Looked at | Two such modules |
|---|---|
| names of ways back | don't meet: whole names (DEC-020) |
| added fields | don't meet: the source is in the key. That a source is the module's own name: K19b |
| a second way back for one link, a second owner for one row, a tree | don't meet: a module only declares these for its own links and rows (K19a, 1a). Without K19a, K07b refuses the second way back and the second owner; one tree said twice says nothing new, and is no fault there or here |
| a circle of owners | needs required links both ways, so two modules that know each other |
| a required and an optional link to one module | don't meet: each link is judged by itself |
| an optional module on which one relies and another doesn't say so | no collision, but the one hides the other's fault: an undeclared import, K19b |
| quoted names | don't meet: they never leave their Python module |
| one class under two keys | meet when both are installed: K08a, the known limit of DEC-010 |
| two modules with one name | meet: an owner is there once (K08a). The name is the module's identity |
| the order of the extensions | no collision, another order of the schema: note for K19a |
| `pointing_to`, `bond`, `order` | don't meet: each says something of one link |
| **what is said of an absent DocType** | **can meet, a known limit of DEC-010, decided in DEC-020.** `alpha` says `measure.point` in revision 1, `beta` in revision 2, both optional. While `measure` is absent each is taken alone, and the two together are refused: `measure.point: must be described in one revision, not 1 and 2`. So too with two classes. Not if both import the DocType of `measure` itself, since that is one object; only if one brings its own description of it. At least one of them can't go with the `measure` that is installed, but neither needs it. It stays so: a copy of another module's description is a second source of truth (CP03), and a looser rule would let a wrong one pass in silence (CP07) |

## The independent prediction

[Nine cases](K08b-qa.md) by Codex, 31 December 2026, without this draft.

| | Outcome | Tested by |
|---|---|---|
| 1 | same: two links to each other, in both orders | G1, G2 |
| 2 | same: that a link may be null says nothing about whether its module may be absent | R1 |
| 3 | same: an owner without DocTypes is there | G5, R3 |
| 4 | same | R2a |
| 5 | **differs:** no link asks for a revision. An ID outlives it (K07a), and no consumer needs the choice (DP03, DP07). What names a revision is a structure, since it is made of a DocType: one about revision 2 is refused against 1, and right against 2 | R5, G8a |
| 6 | same outcome, in two places: a `Reverse` made with a field that isn't there is K07b's refusal; one made of the DocType before the change is refused here, by revision or class | R5 |
| 7 | same: a class is itself, whatever its name and fields | R4 |
| 8 | same, but for the quotes that are refused above: in an added field, for another record in a function, for one of two of that name | G7, R4, R4a |
| 9 | same: nothing is kept outside a graph | R7 |

| Its question | Settled |
|---|---|
| where revisions and optional features are said | the revision by the DocType in a structure; what may be absent by `Needs(optional=True)` of K19a, which gives `may_be_absent` |
| must an inactive link have null as its default | null or none; a reference is refused |
| quoted names in other modules, and `Ref[Record]` | a quoted name never means another Python module. `Ref[Record]` takes the target by its key alone |
| which fault wins | the order above |

## Taken out as not testable

"Nothing is read" (of what was not said; the contract now says of what), "in a test that stays quick", "so that it stays under a second", and of the known
limits the judgement that neither is a likely mistake (DEC-023, 3).
