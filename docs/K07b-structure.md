# K07b Structure

Three things that a link alone doesn't say: that a row **belongs** to one record and
stands there in an order, that records of one kind stand **under** each other, and what
a link is called from the other side.

    from dotmac_core.declared import Declared, field
    from dotmac_core.doctype import define
    from dotmac_core.integer_field import IntegerField
    from dotmac_core.link import Link
    from dotmac_core.nullable import Nullable
    from dotmac_core.schema import Record
    from dotmac_core.snapshot import Ref
    from dotmac_core.structure import Owned, Reverse, Tree, check_structures


    class Node(Record):
        parent: Declared[Ref["Node"] | None] = field(
            Nullable(Link("sample.node", Ref["Node"])), default=None
        )


    class Item(Record):
        node: Declared[Ref[Node]] = field(Link("sample.node", Ref[Node]))
        position: Declared[int] = field(IntegerField())


    NODE = define("sample.node", 1, Node).doctype
    ITEM = define("sample.item", 1, Item).doctype

    OWNED = Owned(ITEM, by=Item.node, order=Item.position)
    TREE = Tree(NODE, by=Node.parent)
    ITEMS = Reverse(NODE, "items", ITEM, by=Item.node)

    check_structures((OWNED, TREE, ITEMS))

They stand beside the DocTypes, which don't change and know nothing of them.

A way back has a **whole name** (DEC-020), its `key`: the plain name if its link belongs to
the module of the DocType it points to, otherwise `module.name`, as `Member.key` of an added
field. The module is the first part of the key of the DocType with the link; nobody types it.
`ITEMS.key` is `items`. From a DocType `alpha.thing` it would be `alpha.items`, in the whole
`sample.node.alpha.items`, so two modules may each call their way back `items`.

## Signatures

`src/dotmac_core/structure.py`

    class Owned:                  # final, frozen, slots
        doctype: AnyDocType       # the rows
        by: str                   # the name of the link to the owner
        order: str                # the name of the number that gives the order
        owner: str                # the key of the owner; not given: the target of the link
        def __init__[P: Record](self, doctype: AnyDocType, *,
                                by: Declared[Ref[P]], order: Declared[int]) -> None: ...

    class Tree:                   # final, frozen, slots
        doctype: AnyDocType
        by: str                   # the name of the link to the parent
        def __init__[R: Record](self, doctype: DocType[R], *,
                                by: Declared[Ref[R] | None]) -> None: ...

    class Reverse:                # final, frozen, slots
        doctype: AnyDocType       # the side that is pointed to
        name: str                 # the plain name its author wrote
        source: AnyDocType        # the side that points
        by: str                   # the name of the link
        def __init__[P: Record](self, doctype: DocType[P], name: str, source: AnyDocType, *,
                                by: Declared[Ref[P]] | Declared[Ref[P] | None]) -> None: ...
        @property
        def key(self) -> str: ... # the whole name; `schema.whole_name` makes it

    type Structure = Owned | Tree | Reverse

    def check_structures(structures: tuple[Structure, ...]) -> None: ...

## Who judges what

| | What it knows | What it refuses |
|---|---|---|
| one declaration | its DocTypes and their own fields | a wrong link, order or name; a DocType that owns itself |
| `check_structures` | the structures it is given | two owners, a circle of owners, a name or a link used twice |
| K08b | the whole application | a target or an end that isn't there, another class or revision |
| K07c | the rows | two rows with one number, a tree that goes round, a move, a delete |

Two owners, or a circle, can be declared by different modules, so no declaration can see
them. They need all structures, but no registry: each names its owner by key. So the rule
is here, and K08b gives it all structures of an application. No row of the queue changes.
**What isn't given isn't judged:** half a circle passes.

## Rules

A field is **its own** when the record of the DocType declares it itself, not another
record and not an extension.

| One declaration, in this order | Otherwise `DefinitionError` |
|---|---|
| `doctype`, and then `source`, is a `DocType` | `doctype: must be a DocType`; `source: must be a DocType` |
| `Owned`: the link is its own, never null, without a default | `sample.item: by must be a required link of its own` |
| it points to another DocType | `sample.item: must not own itself` |
| the order is its own `IntegerField`, never null, without a default | `sample.item: order must be a required whole number of its own` |
| `Tree`: the link is its own, `Nullable`, and points to its own DocType | `sample.node: by must be an optional link of its own to itself` |
| `Reverse`: the name is a name (K04) | `a b: must be ASCII letters, digits and _, starting with a letter` |
| and its whole name is no field of `doctype`'s own record | `sample.node.items: must not be a field too` |
| the link is `source`'s own, and points to `doctype` | `sample.node.items: by must be a link of its own from sample.item to sample.node`; from another module `sample.node.alpha.items: by must be a link of its own from alpha.thing to sample.node` |

| All together, in this order | Otherwise `DefinitionError` |
|---|---|
| a tuple of these three, which may be empty | `structures: must be a tuple of structures` |
| a DocType is owned once: by one link, in one order | `sample.item: must be owned once, not by sample.item.node to sample.node and sample.item.point to sample.point` |
| owners don't go round | `sample.item, sample.node: must not own each other` |
| a whole name back is there once | `sample.node.items: must be there once, not for sample.case.node and sample.item.node`, or with `sample.node.alpha.items` |
| a link has one way back | `sample.item.node: must have one way back, not sample.node.items and sample.node.others` |

- **What counts as the same** here is the key, never the DocType: a DocType is its
  `doctype.key`, a name back is `(doctype.key, key)`, a link is `(source.key, by)`. Two
  revisions of `sample.item` aren't equal (K06a), and still are one DocType owned twice. One
  name back at two DocTypes is two names. Which revision is right is K08b's.
- **A conflict names every side,** each once, in the order of texts, revisions in
  the order of their numbers (2, 10): `a and b`, `a, b and c`. The old texts ended at `once` and at `back`.
  - Owned once: every link that owns it, by its whole name `doctype.key.field` and the key it
    points to. One link with two or more orders: `must be owned once, not by sample.item.node to
    sample.node in the orders sample.item.position and sample.item.weight`.
    One link and order in two or more revisions: `must be owned once, not by sample.item.node to
    sample.node in revisions 1 and 2`. The same once more:
    `must be owned once, not again by sample.item.node to sample.node`.
  - There once: every link that claims the name, as `source.key` and field; one link alone:
    `must be there once, not again for sample.item.node`.
  - One way back: every whole name, with its DocType, that the link is given.
  - A circle names its members already. The other refusals are of one declaration.
- Lowest is Python's order of texts, so upper case comes before lower case.
- In each rule the lowest key, for a way back the lowest whole name, is told first, so the order of the tuple changes no message.
  A circle names those in it, in the order of their keys, and not who only leads to it.
- **Why no default:** rows that leave it out would all get the same owner or number.
- **A tree isn't ownership.** A root has no parent, and a parent may be deleted only when
  nothing stands under it. A DocType can be a tree by two links, and be owned as well. The
  same tree said twice says nothing new, and is no fault.
- **The parent may have a default.** `Tree` asks only that the link may be null. A record made
  without a parent then stands under the default one, not at the top; one for the top says
  `None` itself.
- **`Owned` is the word for deleting** that K07a leaves to a structure: the rows go with
  their owner. Whether an owner may be deleted is K14d's, doing it is K07c's.
- Ordinary links that point to each other are fine, with or without a way back, and also
  beside an owner: node to item and item to node is right. Only what `Owned` says is
  followed when a circle is looked for, never a plain link, a `Tree` or a `Reverse`.
- A way back is a name for reading, and stands for any number of records: none, one or many. It holds no value, so `id`, `version` and `tenant` are
  names like any other here. A link without one is right too.
- A field that the target gets later can't take the whole name of another module's way back,
  so it breaks no such module (CP08). That doesn't hold for a way back that another module
  names on a link of the target's module (`base.item.node`): a field that the target gets later
  can take its whole name, and breaks it.
- `==`, `hash` and `repr` are those that a data class gets: DocTypes compare as in K06a and
  show no default (D-030).
- `replace` makes a new one, so it needs `by` and `order` again, as declarations; without
  them the name that is kept is refused as `by must be ...`. mypy knows `by` as a text and
  refuses a declaration there; Pyright takes it. So in a program one is made anew instead. `owner` can't be given:
  Python raises `ValueError` on 3.12 and `TypeError` on 3.13, before this code runs.
- Nothing is asked of a kind, and nothing is read.

## What a pass doesn't say

`check_structures` raises nothing: then the structures don't contradict each other. It
doesn't say that they are what was meant, or that they fit the application.

| Passes | Why, and who judges it |
|---|---|
| a row owned by one link, and a way back named for **another** link to the same DocType: the rows that `items` gives need not be those that are owned. So too a tree by `parent`, with a `children` named for `mentor` | both are right, so nothing can tell which was meant. For the rows that are owned, give `Reverse` the same link as `Owned`; for what stands under a record, the same as `Tree` |
| any required whole number as `order`, such as minutes for the place in a list | the core knows the kind, not the meaning. The program's own |
| a whole name that is that of a field of an extension, the target's own or an added one | K08b, against the fields of the DocType in the registry |
| half a circle; a target or an end that isn't there; another revision; `Ref[Order]` written for the key of another DocType | K08b, with the whole application |
| two rows with one number, a tree of rows that goes round | K07c, with the rows |

## For the type checkers

Tried with a trial module on `f16ee72`, mypy and Pyright strict, on Python 3.12.15 and
3.13.16, with the same answers on both: the example, also with the DocTypes made in the call
and inside the tuple of `check_structures`, and the lines below. `Tree` and `Reverse` take a
`DocType[R]`, so the link must be one to that very record.

| Must be refused by both | mypy | Pyright |
|---|---|---|
| `Owned`: `by` an optional link, a number, text; `order` optional, a boolean, a link, text; `Item` for `ITEM` | `arg-type` | `reportArgumentType` |
| `Owned(ITEM, by=Item.node)` | `call-arg` | `reportCallIssue` |
| `Tree`: `by` a required link to itself, or a number | `arg-type` | `reportArgumentType` |
| `Tree(TAG, by=Tag.node)`, where `Tag.node` is an optional link to a node; also made in the call, as a `Structure`, and in the tuple | `misc` | `reportArgumentType` |
| `Reverse(TAG, "items", ITEM, by=Item.node)`, and by an optional link to a node; also made in the call, as a `Structure`, and in the tuple | `misc` | `reportArgumentType` |
| `Reverse`: `by` a number, text; `7` as a name | `arg-type` | `reportArgumentType` |
| `check_structures`: a list, one structure, a tuple with a DocType | `arg-type` | `reportArgumentType` |
| a change of `by`, `owner`, `name` or `key` | `misc` | `reportAttributeAccessIssue` |

**Limits**

- They don't see whose field it is: `Owned(ITEM, by=Tag.owner, order=Tag.place)` passes when
  the types fit, and is refused when it runs. So are a default and a number of another kind.
- A link written as `Ref[Record]` can be that to an owner. For a `Tree` or a `Reverse` of a
  known record both refuse it: it says nothing about its class. Where the DocType itself is only
  known as one of `Record`, such as one that was looked up, they accept it.
- Whether the class in `Ref[...]` has the key of the link is K08b's, for every link alike.
  Here the key counts.
- A field of an extension gives no owner, order, parent or way back. An assembly adds an
  extension, and another may lack it; a structure says how the DocType of its author is built,
  so nothing of it may rest on what one assembly added (CP05, DEC-043 5).
- A way back needs the DocType it is given to, so its class or a look-up in a registry. An author who knows only the key, as with `Ref[Record]`, can't say one alone.
- `Reverse.key` is a `str` to both.
- The module is taken from the key of a DocType. It doesn't say who wrote the declaration.

## For the builder

1. **Which class it is** is asked by `type(x) is ...`, one by one: `isinstance` asks ABC,
   and `in` asks `==`, and a class may answer both in its own way (D-042, D-055, D-064).
   `check_structures` judges the class of each part again (D-047).
2. **One place finds the own field:** over `schema_of(doctype.record).members`, where
   `held[name] is by`, with `held: Mapping[str, object] = vars(doctype.record)` first:
   without it mypy sees an `Any`. Nothing is asked of `by` itself, so what is gone,
   lies or can't be shown gives the message of the rule (D-020, D-024, D-066, D-068).
3. From the member only `link_of`, `may_be_null`, `required` and `type(member.field)`.
4. Keep the names, not the declarations: a `Declared` in a data class is read as its value
   by Pyright. Hence the written `__init__`, and `owner` with `init=False`.
5. A walk along owners ends at one it has met: a chain can lead into a circle.
6. Test data are all distinct: each record has two links and two numbers, and no name, key or
   revision stands for two things, so a swapped value shows (D-061, D-062). Equal texts are also
   given as objects of their own (`anew`).
7. No protection without a sentence here or in [TRUST.md](TRUST.md), and no change to an
   accepted module.

## Depends on

K07a (`link_of`, `may_be_null`), K06b (`Ref`), K06a (`AnyDocType`, `DocType`, `check_doctype`),
K05 (`Declared`, `check_name`, `schema_of`), K01.2 (`IntegerField`).

## Outside

What the table above gives to K08b and K07c; whether a parent must have the same owner, a
rule of the program; rights on an owned row (K13b); how any of it is shown.

## Tests

`tests/units/test_structure.py`, `tests/units/test_structure_first_use.py`,
`tests/units/test_world_structure.py`,
`tests/typing_structure.py`, `tests/refused/structure_wrong.py`

| Must succeed | |
|---|---|
| S1 | an item with owner and order: all four parts are right; an owner that is written as `Ref[Record]` |
| S2 | a tree; two trees of one DocType by two links; one of them twice |
| S3 | owned three deep: a point by an item, an item by a node; an item that is a tree as well |
| S4 | node and item with ordinary links to each other, both with a way back, and the item owned by the node |
| S5 | the same name back at two DocTypes; a way back for a required link, an optional one and a tree; two ways back at one DocType for two links; all of the target's module, so `key` is `name` |
| S6 | DocTypes with an extension: the same names; a way back with the local name of an extension's field (K08b judges the whole name) |
| S7 | `check_structures`: `()`, and every order of the same structures; half a circle |
| S8 | made of DocTypes made apart: equal, with equal hashes. Not with another revision, a default `1.0` for `1.00`, another link, order or name |
| S9 | a kind that counts its calls: none by a structure or by `check_structures` |
| S10 | `assert_fixed` for all three; `repr` holds keys and names, and not the default `"secret"` |
| S11 | `key`: the plain name in the target's module, `module.name` from another |
| S12 | one plain name from three modules, in both orders |
| S13 | from another module, the name of a field of the target |
| S14 | two that differ only in module are unequal |
| S15 | modules with alike names (`crm`, `crmplus`, `Crm`, `rm`): only the very same one gives the plain name |

| Must refuse | |
|---|---|
| R1 | `Owned`, `by`: a number, an optional link, a link with a default, one of another record with the same name, one of an extension; text; a link to itself |
| R2 | `Owned`, `order`: text, a boolean, an optional number, one with a default, one of another record with the same name, one of an extension; a kind of `int` from outside |
| R3 | `Tree`: a required link to itself, an optional link to another DocType, a link of another record |
| R4 | `Reverse`: a link to another DocType, of a third record, of the wrong side; a number; the name of a field, from the target's module; `""`, `a.b`, `_a`, `None` |
| R5 | a DocType owned by two links, in two orders, by the same `Owned` twice, and in two revisions with one key |
| R6 | a circle of two and of three; one that a third only leads into; two circles: the exact message in every order |
| R7 | one whole name for two links, and two names for one link; the exact message in every order |
| R8 | two faults of different rules: the first of the table is told |
| R9 | a list, a structure, a DocType, a class built on `Owned`, and one whose metaclass calls it equal to `Owned` |
| R10 | something gone, something that lies about its class, and a number of 5,000 digits, in every place |
| R11 | `replace` with another `doctype` alone: `DefinitionError`; with `owner`: Python's own error, on each version; with fresh declarations it is one like a new one |
| R12 | both type checkers: each line of their table |
| R13 | one name twice from another module: `sample.node.alpha.notes: must be there once, not for alpha.case.node and alpha.thing.node` |
| R14 | from the target's module, the name of a field |
| R15 | a refused link of another module: the message holds the whole name |
| R16 | two faults of the name rule: the lowest whole name is told |
| R17 | the same wrong tuple or call again, also after a valid one: the same refusal |

## The small world

`check_structures` judges several structures together, so its proof against combined faults
is bounded by a world (DEC-023). `tests/units/test_world_structure.py` goes through it and
works out each refusal's setting and rule from the table above, and from what is written by
hand beside each structure; it calls no function of the program to do so. It looks at the
answer of the first call, at the class and the two words of a refusal by value and type, and at
the class, the DocTypes and the texts of each structure.

| In the world: 21 | |
|---|---|
| 8 `Owned` | item by node; node by item; node by point; item by point; point by node; point by tag; tag by point; another revision of item by node |
| 2 `Tree` | node, item |
| 10 `Reverse` | at node: `items` from item, `items` from case, `others` by the link of the first, `items` from `alpha.item`, `beta.item` and `alpha.case`, who don't know each other, and to itself `Below` by two links and `under` by the link of one. At item: `items` to itself |
| 1 other | a DocType, which is no structure |

The two that own one DocType from another owner differ in the link and in the order.

**Which tuples: 67,693,** some more than once, by these rules.

- Every tuple of up to three, in every order: 9,724.
- Of four, every choice with repeats, as listed above, with every one of them first once:
  42,441, so each two of the four also stand both ways round.
- A **clash** is two or three of the world that are refused though no part of them is. The
  other rules take each clash, 15,528 tuples in all:
  - (a) four in every order: two with one of each other kind, every such two; three with one
    of another kind;
  - (b) five of three modules in every order, for a clash of two, so it stands in every pair
    of places. The three others are the first of the list: for owned rows a tree and ways
    back of `alpha` and `beta`; for ways back of `sample` an owned row and those two; for
    ways back of another module an owned row, a tree and a way back of the third module;
  - (c) a circle of three with one of each other kind, every such two, in every order.

**Outside it:** other tuples of five, and six or more; a circle of four; and every other order
of every four that is none of the listed rotations nor one of (a). Some of these do hold a
clash: (0, 8, 9, 1), counted from 0 in the order of the table's rows, is a circle of two with
both trees between, and (a) takes one of each other kind, not two of one. A rule that knows a
particular name or key is not looked for: the
world has one of each case, not every name. Every order of four alone would be 204,205 tuples
and 1.6 s, where the file may take about 0.5 s, since the fault run repeats it.

## Test impact

- New: one module and its test files. No existing test, fixture, typing case or
  refused example changes. One accepted module does: `schema.py` gives `whole_name`, which
  `Member.key` calls, with the same answers.
- Gates: one entry in `UNITS` of `tools/architecture.py`, one file in `TYPED` of
  `tools/check.py`. Nothing is weakened. The new examples are found by
  `tests/test_enforcement.py` by itself.
- Later: K08b calls `check_structures`, and its tests need no second proof of these rules.
- **D-073:** `test_structure.py` declares while it loads, so a fault that refuses a valid
  declaration fails no test. `test_structure_first_use.py` declares inside its tests and
  states the rules above again: the parts of the three, each rule of one declaration and of
  all together, `replace`, and that nothing changes them. A valid call is made through
  `gives`, so that it raises is a failed claim (DEC-022). No existing test, helper, source file or gate changes. This note was written after the cases
  (`5ce5743`), not before them, and nobody predicted the cases before the code.

**DEC-020 (D-084), written before its cases and code.** A way back gets a whole name: the plain
name for a link of the target's module, otherwise `module.name`.

- Existing tests: the note first said that none changes. Wrong: `test_structure.py` gives some
  ways back from module `from`, so three expected messages of the order rules now show
  `from.`. They refuse the same things. Nothing is stubbed or faked.
- New cases, in `test_structure_first_use.py`: two modules with one name, both orders; one name
  twice in a module; the name of a field from another module and from the same; the whole name
  in a message; two that differ only in module; which fault is told first. Expected to fail
  before the code, but for the field of the same module and the inequality.
- New lines in `typing_structure.py` and `refused/structure_wrong.py` for the whole name.
- Dependent: `schema.py`, where `Member.key` and the way back then share one function, so the
  tests of schemas must pass unchanged; K08b, which judges the whole name against the fields in
  the registry. The fault counts of K07b no longer describe the module.
- Stay: one name once, no name of a field, one way back to a link.

**The join with `62c2654` (D-073), written after the trial merge showed the conflicts and before
they were resolved or anything was run.**

- `schema.py`: `whole_name` joins today's file; D-103 to D-105 and D-111 changed other lines.
  `Member.key` answers as before: the tests of schemas, descriptions and conformance must pass
  unchanged.
- Shared test files (`fixed.py`, `calls_inside.py`, `test_calls_inside.py`, `test_rows.py`,
  `rows.py`): the branch holds older copies. Those of `62c2654` are taken, with `row_k07b` and
  the files of K07b added. The call check is stricter than when the tests of K07b were written
  (`copy`, `deepcopy`), so it may refuse lines of them.
- `test_rows.py` asks that every public module has a table: `structure` has one.
  It also asks for every public name: `whole_name` is new, so the table of `schema`
  (`row_k05_data.py`) gets it, by hand. The names that 0.1 promises don't change.
- Gates: `tools/architecture.py`, `assurance.py` and `check.py` gain the entries of the module.
  `tools/release.py` built 0.1 then, which does not hold it; it builds 0.2 now, which does.
- Later: K08b calls `check_structures`, and is built on an older copy of this module.

**A conflict names both sides (TESTS.md, DEC-043 4), written before its cases and code.**

- Existing tests that expect the three old texts: `test_structure.py` (R5, R6 to R8, R13 to R16,
  the order rules), `test_structure_first_use.py`, and `reckoned` of `test_world_structure.py`,
  which works the words out from the table below. All refuse the same things with the same
  subject; only the rule gets longer. Nothing is stubbed or faked; no fixture changes.
- New cases: two and three parties, the same declaration twice, one link with two orders and
  with three, every order of what is given. Expected to fail before the code.
- Dependent: K08b calls `check_structures` and may copy a text. No caller in `src/`.
- Missing before: no case asked who the other side is.
- Stay: which rule is told first, the lowest key first, the subject, no use of anything given.

**Links and orders by their whole names (DEC-043 4), before the cases and code.** The owned-once
text named a link by its field alone. Now `sample.item.node`, as the other two texts do, and the
orders likewise. Existing expectations of that one text change in `test_structure.py`,
`test_structure_first_use.py` and `reckoned` of `test_world_structure.py`; the same refusals, the
same subject. No caller in `src/`, no fixture or stand-in.

**Six points of the review, before the cases and code.** Two change words of refusals: a link
that is not `source`'s own, and one link owned in two revisions. Existing expectations change in
`test_structure.py`, `test_structure_first_use.py` and `reckoned` of `test_world_structure.py`,
whose small world holds `sample.item` in two revisions. New cases: those revisions, and a way
back with the whole name of an extension's field. No caller in `src/`, no fixture or stand-in.

## Accepted when

The row K07b of [the queue](kernel-plan/WORK.md) holds, the tests failed first, Gate B of
[DELIVERY.md](kernel-plan/DELIVERY.md) passes, and an independent review agrees.
