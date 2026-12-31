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

    class OnDelete(Enum):                # final
        RESTRICT = "restrict"            # what is pointed to can't be deleted

    class WrongTarget:                   # final, frozen, slots
        target: str                      # the key that is asked for

    type LinkFault = Absence | WrongTarget

    class Link[R: Record](FieldType[Ref[R], LinkFault]):   # final, frozen, slots
        target: str                      # the key of the other DocType
        to: type[object] | str           # what stood in Ref[...]: a class, or its name
        on_delete: OnDelete
        def __init__(self, target: str, written: type[Ref[R]], *,
                     on_delete: OnDelete = OnDelete.RESTRICT) -> None: ...
        # value_type is Ref; written_type is Ref[...], as it was written

    class Pointer(Protocol):             # what can be read of every link
        @property
        def target(self) -> str: ...
        @property
        def to(self) -> type[object] | str: ...
        @property
        def on_delete(self) -> OnDelete: ...

    def link_of(member: Member) -> Pointer | None: ...        # also inside Nullable
    def may_be_null(member: Member) -> bool: ...              # whether it is a Nullable

## How many

| At the other side | Written as |
|---|---|
| exactly one | `Link(...)` |
| one or none | `Nullable(Link(...))` |
| many | the other way round: they point here. For many to many, a DocType with two links |

It is said once: a required target that may be null, `Declared[Ref[Node]]` around a
`Nullable(Link(...))`, is refused by both type checkers and when the class is made.

**The rule for deleting is said, and there is one:** `RESTRICT`. Any other is refused, also
its text. What an owner does with its rows is a structure (K07b); a further rule comes
with the row that can carry it out.

A target's owner and name may be any that K04 allows, a Python keyword too; a name between
quotes is a class name, so never a keyword. Where several rules are broken at once, which
is told first isn't promised.

| Rule | Otherwise `DefinitionError` |
|---|---|
| the target is a key as in K06a | `node: must be an owner and a name` |
| the second is `Ref[...]` with a record class or its name | `sample.node: must be written as Ref[...]` |
| the rule is an `OnDelete` | `sample.node: must have a supported rule for deleting` |
| the declaration says the same `Ref[...]`, with `| None` for `Nullable` | K04's `must have its type written as ...` |
| `link_of` and `may_be_null` take a `Member` | `member: must be a Member` |

`written_type` is the very `Ref[...]` that was given: it is kept, not built again.

| Value | Answer |
|---|---|
| a reference to the target | accepted, unchanged |
| a reference to another DocType | `WrongTarget("sample.node")`: it holds nothing of the value |
| left out, null, a bare UUID, a snapshot | `IsMissing`, `IsNull`, `WrongType` |

- **A name is a plain `str`.** `Ref[...]` itself refuses a subclass (D-095, K06b): Python
  keeps one `Ref["Node"]` for the whole program, by equality, and would hand one
  module's way of writing to every other. Three forms aren't judged there, `Ref["Node",]`
  with a comma, `Ref[T]["Node"]` and a `Ref[ForwardRef("Node")]` made by hand: written
  first with a subclass, the later writer of the same form is refused by `Link`, and
  nothing wrong is accepted (K06b).
- **Between quotes** is for a class that comes later in the same file, or the class itself.
  Nothing is looked up here; K08b holds the class to it. Write both places alike:
  `Ref[Node]` isn't `Ref["Node"]`.
- `Ref[Record]` says that the class shows only when the program runs. An application
  offers a link to data that way: `ReadyKind("sample.node_link", Link("sample.node",
  Ref[Record]))`. It is filled by `record_from`. In a constructor both type checkers
  refuse a `Ref[Node]`, since a `Ref` is exact: one that was named before, and a
  `Ref(define(..., Node).doctype, ...)` made in that same call. When it runs, a reference
  to another key is refused (`WrongTarget`).
- `link_of` and `may_be_null` look at the class of the field, `type(member.field)`, and ask
  no kind anything: not `validate`, and not `basic` of a kind from outside.
- **Known limit:** a link to a record class without a hash has no hash itself, as everywhere
  in Python. No call of the program hashes a link by itself.
- That the target exists, and has this class, is K08b. That the record exists is K07c.

## For the type checkers

Tried with both, strict, on K06b as built (`c295b2e`), and run on 3.12 and 3.13:
self-reference, a later class, null, defaults, `Ref(NODE, ...)` and
`Ref(define(...).doctype, ...)` made inside the call, and the wrong ones below. `Ref["Node"]` as an argument is what
gives `R`; a bare `Link("sample.node")` would believe any declaration. Two traps:
`operator.getitem` and `ForwardRef` bring an `Any`; read `__class_getitem__` and
`__forward_arg__` by `getattr` with a written type, as `unchangeable.py` does.
`link_of` can't promise a `Link[Record]`: a `Link[Node]` isn't one. Every link is a
`Pointer`, which only reads; both checkers take it.

They see the class of a record, not its key. So where the class is named, as in
`Ref[Node]`, both refuse a reference to **another record class** in the constructor and
as a default, also one made in the same line. The wide `Ref[Record]` that the author wrote
takes no `Ref` of a named class either. What comes from data, and two DocTypes of one
class, are refused when the program runs, and so is any reference to another key.

## Depends on

K06b (`Ref`, `check_key`), K05.1a, K05.1b, `shown` of `fields.py`. Shares no file with K08a or K15a.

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
| L5 | equal when target, `Ref[...]` and rule are; `assert_fixed`; `link_of` for plain, `Nullable` and text |
| L6 | the target has another revision or an extended schema: the reference is still right |
| L7 | an unknown key is fine here |
| L8 | a kind from outside that counts its calls: `link_of` and `may_be_null` ask it nothing |

| Must refuse | |
|---|---|
| R1 | when it runs, a reference to another DocType: in the constructor, in data, as a default; also if that one has the same record class |
| R2 | null and nothing for a required link; a bare UUID, text, a snapshot, a record |
| R3 | target `node`, `a.b.c`, `""`, `None`; second argument `Ref`, `Node`, `Ref[int]`, `None` |
| R4 | `Declared[Ref[Node]]` with a `Nullable`, with another class, with other quotes |
| R4a | a rule: `"restrict"`, `"cascade"`, `None`, a choice of another enumeration |
| R4b | target, `Ref[...]`, rule and value that can't be shown, such as a number of 5000 digits, or that are a reference to something gone: `DefinitionError`, and `WrongType` for a value |
| R5 | both type checkers: a reference to another record class in the constructor and as a default, also with the `Ref` and its DocType made in the same line; a `Ref` of a named class for `Ref[Record]`; R4 but for the quotes; `Link("sample.node", Node)`; `on_delete="cascade"` |

## Small world

`tests/units/test_world_link.py` (DEC-023, D-094). No expected answer is made with a class or function of the program.

- **Items:** eight targets, `sample.node`, `legacy.node` and `sample.tag` among them,
  each as `Ref[Node]`, `Ref["Node"]` and `Ref[Record]`, the rule left out and said: 48
  links, plain and in `Nullable`; two IDs under each key, each as two equal references.
- **Cases:** 168 wrong rules, 88 wrong second arguments and 20 wrong targets; every
  reference and every other value for every link, one link after another, there and
  back, and after each what was handed in holds the very same parts; `link_of` and
  `may_be_null` for members named `parent`, `node`, `name` and `maybe`; every link
  compared with every link.
- **Since the third review:** eight targets, with owners and names that begin alike;
  48 links; every refusal twice running and again after a good call, every answer of
  `validate` twice running; values that can't be hashed; names beside Python's words;
  equality, hash and a set with exactly one part different.
- **In case and at the end:** keys, names and needs that differ only in case, or end alike,
  stand beside the others (DEC-024).
- **Outside:** declarations on a class (K05.1a, K05.1b), values through a record, kinds
  from outside, and `Ref[...]` with something that can't be shown.

## Test impact

- New: `tests/units/test_link.py`, `tests/typing_link.py`, `tests/refused/link_wrong.py`.
- One expectation of an existing test changes with D-095: `Ref` itself now refuses the
  subclass of `str` that `test_a_name_between_quotes_is_exactly_a_text` wrote.
- D-095 changes `snapshot.py` (K06b) and `fields.py` (K05).
- Gates: one module in `tools/architecture.py`, one file in `TYPED`. Nothing is weakened.

## Accepted when

The row K07a of [the queue](kernel-plan/WORK.md) holds, the tests failed first, Gate B of
[DELIVERY.md](kernel-plan/DELIVERY.md) passes, and an independent review agrees.
