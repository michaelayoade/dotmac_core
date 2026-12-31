# K06b Identity and snapshot

A record holds values. Which record it is, and how often it was changed, stands
**beside** it: a `Ref` says which one, a `Snapshot` says which version of it.

    one = Ref(NODE, UUID(int=7))                     # Ref[Node], the same in every version
    first = one.at(NODE, 1, Node(name="a"))          # Snapshot[Node]
    second = first.next(Node(name="b"))              # version 2, the same one

    second.ref == first.ref                          # True
    second.record.name                               # str, for both type checkers

## Signatures

`src/dotmac_core/snapshot.py`

    ID: Final[Member]            # "id", a UuidField
    BESIDE: Final[Schema]        # "Snapshot": ID, and "version", an IntegerField(minimum=1)

    class Ref[R: Record]:        # final, frozen, slots
        target: str              # the key of the DocType
        id: UUID
        def __init__(self, doctype: DocType[R], identity: UUID) -> None: ...
        def expect(self, doctype: DocType[R]) -> DocType[R]: ...
        def at(self, doctype: DocType[R], version: int, record: R) -> Snapshot[R]: ...

    class Snapshot[R: Record]:   # final, frozen, slots
        doctype: DocType[R]
        ref: Ref[R]
        version: int
        record: R
        def next(self, record: R) -> Snapshot[R]: ...

`doctype.py` gets two names that later rows need as well: `check_key(key: object) -> None`,
which is there without its underscore, and `check_doctype(doctype: object) -> None`.

Where several of these are broken at once, which is told first isn't promised.

| Rule | Otherwise `DefinitionError` |
|---|---|
| a text between the brackets of `Ref[...]` is a `str`, of no class of its own (D-095) | `Ref: must be written with a record class or its name` |
| the first is a `DocType` | `doctype: must be a DocType` |
| a snapshot is made by `Ref.at`, not by its class | `snapshot: must be made by Ref.at` |
| `ID.validate` accepts the ID | `sample.node: must have a UUID as its ID` |
| `expect`, and a snapshot: the reference is of this DocType | `sample.tag: must be a reference to sample.node` |
| the version is one that its member of `BESIDE` accepts, after `next` too | `sample.node: must have a version from 1` |
| the record is of the class of the DocType, and `is_same` finds its schema that of the DocType | `sample.node: must have a record of this DocType` |

- **Refused alike is whatever else could equal a text,** as a `UserString` does: an
  object that compares by more than which one it is, unless it is a class or one of
  Python's own forms of a type.
- **Three known limits of that rule (D-095):** `Ref["X",]` with a comma, `Ref[T]["X"]`
  and a `Ref[ForwardRef("X")]` made by hand are forms that Python keeps for itself.
  Written first with a subclass of `str`, the later writer of the same form is refused
  by `Link`; nothing wrong is accepted, and
  `Ref["X"]` isn't touched. Both type checkers refuse the comma form; mypy lets
  `Ref[T][Word("X")]` pass where it is written as a value.
- Nothing changes afterwards: `next` gives a new snapshot, and the first one stays.
- Equal when they say the same: the DocType with its schema, the reference, the version
  and each value. Two records with equal values and another ID are two records.
  The values are compared by `is_same`: `Decimal("1.0")` isn't `Decimal("1.00")`.
  Whether a value was given doesn't count.
- A `Ref` holds the key and not the revision: it stays right after an upgrade. It can't
  change, so it may be a value in a record (K07a).
- `repr` shows no value of the record, and no default of its schema.
- **`BESIDE` is the only description of what stands beside a record.** `Ref` and
  `Snapshot` ask its members, and K06c shows them.

## From outside

An ID in data is judged by `ID.validate(given)`, with a typed answer; only then is a `Ref`
made. Not by `UuidField` alone: that takes a UUID with a list as `is_safe`, and the
member doesn't. So an accepted ID never makes `Ref` raise.

**What stands beside a record can't come from data.** No road leads from the values of a
record to a `Ref` or a `version`: `record_from(Node, {"name": "a", "version": 2})` gives
`UnknownField("version")`. And a DocType
refuses a record that declares a field `tenant` or `version` itself (K06a).

**A record may have a field called `id`.** Only `tenant` and `version` are kept free. Such
a field is an ordinary value of the program, `one.record.id`; which record it is, is said
by `one.ref.id` alone, and one is never read for the other.

## For the type checkers

`expect` takes and gives a `DocType[R]`. That keeps `R` exact, as `accepts` does for a
field: without it `load(TAG, one)` would pass for `load[R](DocType[R], Ref[R])`. A
snapshot is made by a method of the `Ref`, for the same reason: there the kind is known
already. `Ref[Record]` is no way round it, since a `DocType[Tag]` is no `DocType[Record]`.

**Where a program has lost the type itself**, for example by a mixed dictionary of record
classes, `checked` refuses the wrong record when it runs (G2 in
[DELIVERY.md](kernel-plan/DELIVERY.md)).

## Depends on

K06a, K05, K01.7, K01.2, and `is_same` of `same.py`. A `DocType` is exact about its record.

## Outside

- **Tenant:** a member of `BESIDE` and a part of `Snapshot`, added by K12a. Never in a
  `Ref`, which always stays within one tenant, and never in a record.
- Making IDs, the first save, stale versions (K09c, K14b), and rights (K13).

## Tests

`tests/units/test_snapshot.py`, `tests/typing_snapshot.py`, `tests/refused/snapshot_wrong.py`

| Must succeed | |
|---|---|
| S1 | two equal records with other IDs: `record ==`, `ref !=`, snapshot `!=` |
| S2 | `next` twice: versions 1, 2, 3, one `ref`, and the first snapshot as it was |
| S3 | the same ID under two DocTypes: two different references |
| S4 | a DocType of a later revision with the same key: `expect` gives it back |
| S5 | a DocType with an extended schema takes a record made by `record_from` with it |
| S6 | `assert_fixed` for both; `cannot_change(ref)` |

| Must refuse | |
|---|---|
| R1 | ID: text, a number, `None`, a UUID with a list as `is_safe`, one that Python made of `1.5` |
| R2 | version: 0, -1, `True`, `1.0`, `"1"`, `None`; `next` at the highest number |
| R3 | record: of another class, a dictionary, made without the extension, made with another one, or with one that is only equal: a default `Decimal("1.0")` for `Decimal("1.00")` |
| R4 | `Ref("sample.node", id)`, a `Snapshot` made directly, and a snapshot with a reference to another DocType |
| R5 | `id`, `version` and `tenant` in data for a record that has no such field: `UnknownField`; a record that declares `tenant` or `version` itself makes no DocType |
| R5a | an ID in data that is text, `None`, or a UUID with a list as `is_safe`: `Rejected` by `ID`, no exception |
| R6 | both type checkers: `load(TAG, one)`, `Ref[Record]` or `Ref[Tag]` for a `Ref[Node]`, a snapshot of `TAG` with a `Node`, also with the `Ref` made in the same line, `next(Tag(...))`, `Ref(NODE, "x")`, an assignment to `version` |

## Small world

`tests/units/test_world_snapshot.py` (DEC-023, D-094). No expected answer is made with a class or function of the program.

- **Items:** DocTypes `sample.node`, `sample.tag`, `other.node` and `sample.node2`; the
  IDs zero, one and the highest; the versions 1, 2 and the highest; eight triples of
  decimals, alike but in one value or in how it is written, first, middle or last.
- **Cases:** what stands in `BESIDE`, by value and type; 27 references, each asked of 9 DocTypes; each
  again as two equal references with an equal DocType made apart; per DocType 4 bad IDs,
  one equal to a good ID, 7 bad versions and 3 bad records; three records advanced in
  all 6 orders, two steps each, the same snapshot advanced twice at each step, every
  snapshot read again part by part; 9,216 pairs of 96 snapshots compared; a record with
  and without an extension.
- **Since the third review:** every refusal twice running and again after a good call;
  keys that begin alike (`crm.point`, `crm.points`, `crmplus.point`, `sample.seek`,
  `sample.seeker`); equality, hash and a set with exactly one part different.
- **In case and at the end:** keys, names and needs that differ only in case, or end alike,
  stand beside the others (DEC-024).

## Test impact

- New: `tests/units/test_snapshot.py`, `tests/typing_snapshot.py`,
  `tests/refused/snapshot_wrong.py`; `check_key` and `check_doctype` in `test_doctype.py`.
- Existing tests keep their expectations: `_check_key` only loses its underscore.
- Gates: one module in `tools/architecture.py`, one file in `TYPED`. Nothing is weakened.

## Accepted when

The row K06b of [the queue](kernel-plan/WORK.md) holds, the tests failed first, Gate B of
[DELIVERY.md](kernel-plan/DELIVERY.md) passes, and an independent review agrees.
