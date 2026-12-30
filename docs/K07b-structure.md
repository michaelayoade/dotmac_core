# K07b Structure

Two things that a link alone doesn't say: that a row **belongs** to one record and
stands there in an order, and that records of one kind stand **under** each other.

    OWNED = Owned(ITEM, by=Item.node, order=Item.position)   # each item belongs to one node
    TREE = Tree(NODE, by=Node.parent)                        # a node stands under a node

    check_structures((OWNED, TREE))                          # they go together

They are said about the child, which knows its owner. So a module can add owned rows
to a DocType of another module, and that one needn't know.

## Signatures

`src/dotmac_core/structure.py`

    class Owned:                  # final, frozen, slots
        doctype: DocType[Record]
        by: str                   # the name of the link to the owner
        order: str                # the name of the number that gives the order
        def __init__[P: Record](self, doctype: DocType[Record], *,
                                by: Declared[Ref[P]], order: Declared[int]) -> None: ...

    class Tree:                   # final, frozen, slots
        doctype: DocType[Record]
        by: str
        def __init__[R: Record](self, doctype: DocType[R], *,
                                by: Declared[Ref[R] | None]) -> None: ...

    type Structure = Owned | Tree

    def check_structures(structures: tuple[Structure, ...]) -> None: ...

| Rule | Otherwise `DefinitionError` |
|---|---|
| the first is a `DocType` | `doctype: must be a DocType` |
| `by` and `order` are declared in the record itself, not in another one or an extension | `sample.item: by must be a field of Item` |
| the owner's link must be given, and is never null | `sample.item: by must be a required link` |
| the order is a whole number that must be given, never null | `sample.item: order must be a required whole number` |
| the link of a tree is one to its own DocType that may be null | `sample.node: by must be an optional link to sample.node` |
| all together: a tuple of these two | `structures: must be a tuple of Owned and Tree` |
| a DocType has one owner | `sample.item: must have one owner, not node and other` |
| the same tree once | `sample.node: must be a tree by parent once` |
| owners don't go round | `sample.a, sample.b: must not own each other` |

- A DocType that owns itself goes round as well. A tree isn't ownership: a root has no
  parent, and a parent isn't deleted together with what stands under it.
- The other way, from a node to its items, is never written down, so it can't be
  wrong: K08b derives it. Therefore `by` that isn't the right link is the only
  invalid inverse there is.
- Ordinary links that point to each other are fine, also next to an owner.
- The names in a circle stand in alphabetical order, so the message is always the same.

## For the type checkers

Tried with both, strict. `Item.node` is a `Declared[Ref[Node]]`, so an optional owner, a
number as owner, an optional order and a tree of another DocType are refused before
the program runs. **Keep the names, not the declarations:** a `Declared` as a part of a
data class is read as its value by Pyright. Hence the written `__init__`.
Whether a declaration is the record's own is asked by identity: `vars(Item)[name] is by`.

## Depends on

K07a (`link_of`), K06b (`check_doctype`).

## Outside

- Real rows: two with the same number, a tree that goes round, a move, a delete (K07c).
- Whether the owner is there: K08b. Whether a parent has the same owner: a rule of the
  program that declares both.
- Rights on an owned row: K13b asks at this place.

## Tests

`tests/units/test_structure.py`, `tests/typing_structure.py`,
`tests/refused/structure_wrong.py`

| Must succeed | |
|---|---|
| S1 | an item with owner and order; the names are kept; `assert_fixed` |
| S2 | a tree; two trees of one DocType by two links |
| S3 | owned three deep; an owned DocType that is a tree as well |
| S4 | two DocTypes with ordinary links to each other, one of them owned by a third |
| S5 | about a DocType with an extended schema |
| S6 | `check_structures(())`; any order of the same structures |

| Must refuse | |
|---|---|
| R1 | two owners by two links |
| R2 | order: text, yes or no, optional, with a default, of another record |
| R3 | `by`: no link, optional, with a default, of another record with the same name, of an extension |
| R4 | a tree by a required link, or by a link to another DocType |
| R5 | a circle of one, two and three owners; the same message in every order |
| R6 | a list, a DocType and `None` instead of structures |
| R7 | both type checkers: optional owner, number as owner, optional order, tree of another DocType |

## Accepted when

The row K07b of [the queue](kernel-plan/WORK.md) holds, the tests failed first, Gate B of
[DELIVERY.md](kernel-plan/DELIVERY.md) passes, and an independent review agrees.
