# K07a Link

A field that points to a record of another kind, or of its own kind. It is a kind of
field like every other: its value is a `Ref` (K06b), the schema judges it, and
nothing of the other side has to be there yet.

    class Node(Record):
        parent: Declared[Ref["Node"] | None] = field(
            Nullable(Link("sample.node", Ref["Node"])), default=None
        )

    class Item(Record):
        node: Declared[Ref[Node]] = field(Link("sample.node", Ref[Node]))

    Item(node=Ref(NODE, UUID(int=7))).node       # Ref[Node], for both type checkers

## Signatures

`src/dotmac_core/link.py`

    class WrongTarget:                   # final, frozen, slots
        target: str                      # the key that is asked for

    type LinkFault = Absence | WrongTarget

    class Link[R: Record](FieldType[Ref[R], LinkFault]):   # final, frozen, slots
        target: str                      # the key of the other DocType
        to: type[object] | str           # what stood in Ref[...]: a class, or its name
        def __init__(self, target: str, written: type[Ref[R]]) -> None: ...
        # value_type is Ref; written_type is Ref[...], as it was written

    class Pointer(Protocol):             # what can be read of every link
        @property
        def target(self) -> str: ...
        @property
        def to(self) -> type[object] | str: ...

    def link_of(member: Member) -> Pointer | None: ...        # also inside Nullable

## How many

| At the other side | Written as |
|---|---|
| exactly one | `Link(...)` |
| one or none | `Nullable(Link(...))` |
| many | the other way round: they point here. For many to many, a DocType with two links |

It is said once, so "required, but may be null" can't be said. There is no setting for
deleting either: what is pointed to may not be deleted. Only K07b knows an exception.

| Rule | Otherwise `DefinitionError` |
|---|---|
| the target is a key as in K06a | `node: must be an owner and a name` |
| the second is `Ref[...]` with a record class or its name | `sample.node: must be written as Ref[...]` |
| the declaration says the same `Ref[...]`, with `| None` for `Nullable` | K04's `must have its type written as ...` |

| Value | Answer |
|---|---|
| a reference to the target | accepted, unchanged |
| a reference to another DocType | `WrongTarget("sample.node")`: it holds nothing of the value |
| left out, null, a bare UUID, a snapshot | `IsMissing`, `IsNull`, `WrongType` |

- **Between quotes** is for a class that comes later in the same file, or the class itself.
  Nothing is looked up here; K08b holds the class to it. Write both places alike:
  `Ref[Node]` isn't `Ref["Node"]`.
- `Ref[Record]` says that the class shows only when the program runs. An application
  offers a link to data that way: `ReadyKind("sample.node_link", Link("sample.node",
  Ref[Record]))`.
- That the target exists, and has this class, is K08b. That the record exists is K07c.

## For the type checkers

Tried with both, strict, on Python 3.12, and run on 3.12 and 3.13: self-reference, a later
class, null, defaults, and the wrong ones below. `Ref["Node"]` as an argument is what
gives `R`; a bare `Link("sample.node")` would believe any declaration. Two traps:
`operator.getitem` and `ForwardRef` bring an `Any`; read `__class_getitem__` and
`__forward_arg__` by `getattr` with a written type, as `unchangeable.py` does.
`link_of` can't promise a `Link[Record]`: a `Link[Node]` isn't one. Every link is a
`Pointer`, which only reads; both checkers take it.

They see the class of a record, not its key. So they refuse a reference to **another
record class** in the constructor and as a default. What comes from data, and two
DocTypes of one class, are refused when the program runs.

## Depends on

K06b (`Ref`, `check_key`), K05.1a, K05.1b. Shares no file with K08a or K15a.

## Outside

Ownership, order and trees (K07b); whether somebody may see the other side (K13b).
A link never leaves its tenant: K12b and K07c see to that, the link says nothing of it.

## Tests

`tests/units/test_link.py`, `tests/typing_link.py`, `tests/refused/link_wrong.py`

| Must succeed | |
|---|---|
| L1 | to itself, optional: left out, null, and a reference |
| L2 | required, to a class that comes later in the file, and two classes that point to each other |
| L3 | the same through `record_from`, in an extension, and for a member made from data |
| L4 | `conformance.problems(...)` finds nothing, with `Ref["Node"]`, `Ref[Node]` and `Ref[Record]` |
| L5 | equal when target and `Ref[...]` are; `assert_fixed`; `link_of` for plain, `Nullable` and text |
| L6 | the target has another revision or an extended schema: the reference is still right |
| L7 | an unknown key is fine here |

| Must refuse | |
|---|---|
| R1 | when it runs, a reference to another DocType: in the constructor, in data, as a default; also if that one has the same record class |
| R2 | null and nothing for a required link; a bare UUID, text, a snapshot, a record |
| R3 | target `node`, `a.b.c`, `""`, `None`; second argument `Ref`, `Node`, `Ref[int]`, `None` |
| R4 | `Declared[Ref[Node]]` with a `Nullable`, with another class, with other quotes |
| R5 | both type checkers: a reference to another record class in the constructor and as a default; R4 but for the quotes; `Link("sample.node", Node)`; `on_delete="cascade"` |

## Accepted when

The row K07a of [the queue](kernel-plan/WORK.md) holds, the tests failed first, Gate B of
[DELIVERY.md](kernel-plan/DELIVERY.md) passes, and an independent review agrees.
