# dotmac-core 0.2.0

Typed, immutable records with validation and fields that others can add. Python 3.12 and 3.13, no dependencies, MIT licence. Install the wheel with `pip install`. The examples are one program.

## Describe a record and make one

```python
from datetime import date
from decimal import Decimal
from dotmac_core.date_field import DateField
from dotmac_core.decimal_field import DecimalField
from dotmac_core.declared import Declared, field
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record
from dotmac_core.text_field import IsEmpty, TextField


class Plant(Record):
    name: Declared[str] = field(TextField(max_length=40))
    height: Declared[Decimal] = field(DecimalField(max_digits=4, decimal_places=1))
    sown: Declared[date | None] = field(Nullable(DateField()))
    bed: Declared[str] = field(TextField(max_length=9), default="north")


fern = Plant(name="Fern", height=Decimal("12.5"), sown=None)
assert fern.bed == "north"
```

Write each field as `name: Declared[type] = field(kind)`, in the class itself. `Nullable`: `None` is an answer, but must be said. `default=`: it may be left out. Records never change. Wrong values raise `RecordError`, with `.errors`; a wrong description `DefinitionError`.

## Values from outside: a typed answer

```python
from dotmac_core.fields import Accepted, IsMissing, Rejected, WrongType
from dotmac_core.record import part_of, record_from, values_of
from dotmac_core.schema import Refused, UnknownField

answer = record_from(Plant, {"name": "", "sown": None, "colour": "green"})
name, height = Refused("name", (IsEmpty(),)), Refused("height", (IsMissing(),))
assert answer == Rejected((name, height, UnknownField("colour")))
assert [one.name for one in values_of(fern).items if not one.given] == ["bed"]
assert record_from(Plant, None) == Rejected((WrongType(),))
assert record_from(Plant, {1: "Fern"}) == Rejected((WrongType(),))
```

The answer is `Accepted(value)` or `Rejected(errors)`, with everything wrong at once. A schema that doesn't extend the record's own raises `DefinitionError`. A mapping is read by `[name]`, once; what it raises is its own. An error is a `SchemaFault`: `Refused`, `UnknownField`, or `WrongType` for no mapping or a key that is no text.

The kinds, with settings, type of the value and faults. Settings are named; `minimum` and `maximum` may be left out, and break as `TooSmall` and `TooLarge`. Each also has `Absence`: `IsMissing`, `IsNull`, `WrongType`.

- `text_field`: `TextField(max_length, min_length=1)`, `str` of one line; `TextFault`: `IsEmpty`, `ForbiddenCharacter`, `TooShort`, `TooLong`.
- `integer_field`: `IntegerField(minimum, maximum)`, `int` of 64 bits; `IntegerFault`.
- `decimal_field`: `DecimalField(max_digits, decimal_places, minimum, maximum)`, `Decimal`; `DecimalFault`, whose `DigitFault` is `NotFinite`, `TooManyWholeDigits` or `TooManyPlaces`.
- `date_field`: `DateField(minimum, maximum)`, `date`; `DateFault`.
- `datetime_field`: `DateTimeField(minimum, maximum)`, `datetime` in `datetime.UTC` itself; `DateTimeFault`, with `NotUtc`.
- `boolean_field`: `BooleanField()`, `bool`; `BooleanFault`.
- `uuid_field`: `UuidField()`, `UUID`; `UuidFault`.
- `choice_field`: `ChoiceField(choices)`, a member of that `Enum`; `ChoiceFault`.
- `nullable`: `Nullable(kind)`, the kind's type or `None`.

A declaration refuses an enumeration or data class with a `cached_property`, and an enumeration with a name of a class that has one: write a `property`.

## Fields that others add

```python
from dotmac_core.integer_field import IntegerField
from dotmac_core.schema import Member, Schema, schema_of


class Watering(Record):
    days: Declared[int] = field(IntegerField(minimum=1))


given = {"name": "Fern", "height": Decimal(9), "sown": None}
full = schema_of(Plant).extended("water", schema_of(Watering))
answer = record_from(Plant, {**given, "water.days": 3}, full)
assert isinstance(answer, Accepted)
assert part_of(answer.value, "water", Watering).days == 3
```

`Plant` stays as it was. The program chooses the source, here `water`, so two sources may both have a `days`. In either order the records are equal.

## Fields made from data

```python
from dotmac_core.kinds import BUILT_IN, Kinds, ReadyKind

built = Kinds(BUILT_IN).build("text", {"max_length": 9}, null=True)
assert isinstance(built, Accepted)
full = full.extended("own", Schema("Own", (Member("colour", built.value),)))
answer = record_from(Plant, {**given, "water.days": 3, "own.colour": "red"}, full)
assert isinstance(answer, Accepted)
assert values_of(answer.value).read("own.colour", str) == "red"
```

`Kinds` holds what your program lets data choose. A wrong choice is `Rejected` with a `KindFault`: `UnknownKind`, `WrongSetting`, or a `SchemaFault` about the settings. K05.1c has the table of codes and settings.

## A kind of your own

```python
from dataclasses import dataclass
from typing import override
from dotmac_core.conformance import problems
from dotmac_core.fields import Absence, FieldType, absence


@dataclass(frozen=True, slots=True)
class NotEven:
    pass


type Answer = Accepted[int] | Rejected[Absence | NotEven]


@dataclass(frozen=True, slots=True, kw_only=True)
class EvenField(FieldType[int, Absence | NotEven]):
    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Answer:
        if type(value) is not int:
            return absence(value)  # missing, null or a wrong type
        return Rejected((NotEven(),)) if value % 2 else Accepted(value)


assert problems(EvenField(), good=(0, 4), wrong=(3,)) == ()
mine = Kinds((*BUILT_IN, ReadyKind("garden.even", EvenField())))
```

Use it as `field(EvenField())`. A setting is one more line, such as `most: int = 100`; refuse a wrong one in `__post_init__` with `DefinitionError(setting, rule)`. `validate` takes any object. What a kind says of itself (`value_type`, written type, `basic`, null) is asked at the declaration and kept (K05.1a): let `validate` answer from the settings alone. `problems` returns a text for each fault, but misses one that holds the refused value.

To let data choose it, put it into `Kinds` as above, or as a `KindWithSettings` (K05.1c). `values_of(record).read_by("own.count", EvenField())` asks the kind again about a value that isn't null, and raises `TypeError` if it refuses.

## Wrong kinds

A mistake in a kind is a typed answer too: another type, null where it wasn't given or taken, no proper answer or an `Exception` is `WrongType`. A kind that raises while it says what it is, or contradicts itself, is a `DefinitionError` when declared and a `TypeError` in `read_by`. A `DefinitionError(setting, rule)` from a `make` is that `WrongSetting`; any other `Exception` is a `WrongSetting` whose `setting` is `"settings"`.

```python
@dataclass(frozen=True)
class Careless(EvenField):
    @override
    def validate(self, value: object) -> Answer:
        # For 1 it answers with a bool, which is no int.
        return Accepted(True) if value == 1 else EvenField.validate(self, value)


class Counted(Record):
    count: Declared[int] = field(Careless())


wrong = Refused("count", (WrongType(),))
assert record_from(Counted, {"count": 1}) == Rejected((wrong,))
```

## Limits

- It doesn't store, read or write JSON or pickle, convert (`"3"` is no number), change a record into a new one, know users, rights or tenants, keep definitions made from data, or decide who may add a field. `problems` is slow on very deep values. Several interpreters in one process, and Python without its global lock, aren't promised.
- For the type checkers the errors in `Refused` are `object`: use `match` or `isinstance`. `UnknownField` and `UnknownKind` repeat the given name, but `""` for a code that is no text. `rule` is English, not a code; messages may change.
- With `from __future__ import annotations` only the type checkers see a wrong written type. They miss `name: Declared[str] = PREPARED`; the class refuses most, `tools/declarations.py` in the source most of the rest. `RecordError` and `DefinitionError` can't be copied or pickled: in a worker process, catch them there, or use `record_from`.

## What is promised

These names and those in the list of kinds, as the papers K01.1 to K05.1c describe them (`docs` in the source, `github.com/michaelayoade/dotmac_core`). Others are internal.

- `schema`: `Record`, `Schema`, `Member`, `schema_of`, `Refused`, `UnknownField`, `SchemaFault`, `RecordError`
- `conformance`: `problems`
- `fields`: `FieldType`, `Field`, `Accepted`, `Rejected`, `DefinitionError`, `MISSING`, `Missing`, `Absence`, `IsMissing`, `IsNull`, `WrongType`, `TooSmall`, `TooLarge`, `absence`
- `declared`: `Declared`, `field`, `is_declared`
- `record`: `record_from`, `values_of`, `part_of`
- `values`: `Values`, `Value`
- `kinds`: `Kinds`, `Kind`, `ReadyKind`, `KindWithSettings`, `BUILT_IN`, `Built`, `KindFault`, `UnknownKind`, `WrongSetting`

0.1.x only repairs: no promise gets narrower, and no fault type, `FieldType` or `BUILT_IN` gets anything new. From 0.2 on, the changes say what breaks and how to move. The built-in kinds keep their codes and settings. **Changes:** 0.1.0, the first version.

# New in 0.2: what records are, and how they belong together

A **DocType** gives a record class a name that stays, `owner.name`, and a revision. Links, structures and lifecycles are declared beside it, and the application puts all of it together. Nothing registers itself, and nothing is stored. The examples go on from above.

## Name a type, and say which record it is

```python
from enum import Enum
from uuid import UUID
from dotmac_core.choice_field import ChoiceField
from dotmac_core.doctype import define
from dotmac_core.link import Link, WrongTarget
from dotmac_core.snapshot import ID, Ref


class State(Enum):
    SOWN = "sown"
    RIPE = "ripe"


class Bed(Record):
    name: Declared[str] = field(TextField(max_length=20))
    inside: Declared[Ref["Bed"] | None] = field(
        Nullable(Link("garden.bed", Ref["Bed"])), default=None
    )


class Row(Record):
    bed: Declared[Ref[Bed]] = field(Link("garden.bed", Ref[Bed]))
    place: Declared[int] = field(IntegerField(minimum=1))
    state: Declared[State] = field(ChoiceField(choices=State), default=State.SOWN)


BED = define("garden.bed", 1, Bed).doctype
ROW = define("garden.row", 1, Row).doctype
north = Ref(BED, UUID(int=7))
first = north.at(BED, 1, Bed(name="North"))
second = first.next(Bed(name="North wall"))
assert (second.ref, second.version, first.record.name) == (north, 2, "North")
assert isinstance(ID.validate("7"), Rejected)  # judge an ID from outside first
refused = Refused("bed", (WrongTarget("garden.bed"),))
row = record_from(Row, {"bed": Ref(ROW, UUID(int=1)), "place": 1})
assert row == Rejected((refused,))
```

Always pass on `.doctype`. A `Ref` says which record, a `Snapshot` which version; your program makes the IDs. Write the class in `Ref[...]` alike in both places. At the top level of a file, quotes name the class itself or a later one there; never use them in a field added to another's type. `Ref[Record]` if you know only the key. A record with a field `tenant` or `version` makes no DocType; those stand beside it. Never change a released revision (nothing checks it): a change gets a new one.

## Read what a type holds

```python
from dotmac_core.description import Description, constraints_of

about = Description(BED)
assert [one.key for one in about.fields] == ["name", "inside"]
assert [one.key for one in about.beside] == ["id", "version"]
limits = [(one.name, one.value) for one in constraints_of(about.fields[0])]
assert limits == [("max_length", 20), ("min_length", 1)]
```

Keep the two lists apart: a record may have a field `id` of its own. A `Member` also says `source`, `written_type` (without `| None`; that is `takes_null`), `required` and `default`. `link_of(member)` gives its link or `None`; `to` is the class, or its name if that was written.

## Put the types together

```python
from dotmac_core.graph import Bond, Graph
from dotmac_core.registry import Owner, Registry
from dotmac_core.structure import Owned, Reverse, Tree

OWN = (
    Owned(ROW, by=Row.bed, order=Row.place),
    Tree(BED, by=Bed.inside),
    Reverse(BED, "rows", ROW, by=Row.bed),
)
HERE = Registry((Owner("garden", (ROW, BED)),))
found = [(one.by, one.bond, one.reverse) for one in Graph(HERE, OWN).links]
assert found == [("inside", Bond.PARENT, ""), ("bed", Bond.OWNER, "rows")]
assert HERE[Bed].doctype is BED  # by class; a key from outside: HERE.find(key)
```

With the same schemas, the order of giving doesn't count, also not for which fault is told first. Two graphs are equal only if the schemas are, too; the order in which a type was extended is a part of its schema. A way back stands for any number of records. **`Owner` is a module:** the word before the point. The record that owns rows is another: the target of `Owned`, `Bond.OWNER` in the graph. Give `Owned` and `Reverse` the same link if you mean the same rows. An author can try his own with `check_structures`; only `Graph` sees everything.

## Join a module that knows only your key

```python
class Cold(Record):
    lowest: Declared[int | None] = field(Nullable(IntegerField()), default=None)


class Sensor(Record):
    near: Declared[Ref[Record] | None] = field(
        Nullable(Link("garden.bed", Ref[Record])), default=None
    )


SENSOR = define("frost.sensor", 1, Sensor).doctype
FROST = Owner("frost", (SENSOR,))


def ways_back(here: Registry) -> tuple[Reverse, ...]:
    bed = here.find("garden.bed")
    if isinstance(bed, Rejected):
        return ()
    known = here[bed.value.record].doctype
    return (Reverse(known, "sensors", SENSOR, by=Sensor.near),)


wider = BED.schema.extended("frost", schema_of(Cold))
BED_HERE = define(BED.key, BED.revision, BED.record, schema=wider).doctype
both = Registry((Owner("garden", (BED_HERE, ROW)), FROST))
graph = Graph(both, (*OWN, *ways_back(both)))
assert graph.pointing_to(BED)[0].reverse == "frost.sensors"
alone = Graph(Registry((FROST,)), may_be_absent=frozenset({"garden"}))
assert alone.links == () and alone.inactive[0].target == "garden.bed"
```

Here the application adds the field and looks up the type. From a key alone a module can do neither (a field: with 0.3), nor make a `Ref`: who has the registry finds `known` as here, for `Ref(known, id)`. Type checkers refuse a `Ref[Bed]` for `Ref[Record]`. Without a way back `pointing_to` still gives the link. If you can import the other's type, `inactive` keeps the name while its module is left out. A way back from another module has that module before its name, so two may choose one. A required link makes the other module compulsory; `may_be_absent` takes names of modules. After extending, make records with `record_from` and the schema of the registry's DocType. **"The same DocType":** for `==` with an equal schema, for a graph by key, revision and record, extended or not.

## Say how a record may move on

```python
from dotmac_core.lifecycle import Blocked, Life, Lifecycle, Move, NoLifecycle

PICK = Move("pick", State.SOWN, State.RIPE, needs=("is_dry",))
GROWS = Lifecycle(ROW, Row.state, start=State.SOWN, moves=(PICK,))
assert GROWS.after("pick", State.SOWN) == Rejected((Blocked(("is_dry",)),))
dry = frozenset({"is_dry"})
assert GROWS.after("pick", State.SOWN, dry) == Accepted(State.RIPE)
lives: tuple[Life, ...] = (NoLifecycle(BED), GROWS)
said = [one.doctype for one in lives]
there = {(one.key, one.revision, id(one.record)) for one in HERE.doctypes}
assert len(said) == len(there)
assert {(one.key, one.revision, id(one.record)) for one in said} == there
```

The state is a choice of the record itself, and its default is the start. Only you know whether a need is met. A state that nothing reaches, or without a way out, isn't reported. **Nothing holds lifecycles together yet:** the last lines check that every registered type has exactly one.

## What is refused

```python
from dotmac_core.fields import DefinitionError

place = ""
try:
    Graph(Registry((FROST,)))  # no garden, and nobody says that it may be absent
except DefinitionError as fault:
    place = fault.setting
assert place == "frost.sensor.near"
```

A wrong declaration raises `DefinitionError`. That, its `setting` and the name of each who takes part, whole in `str(error)`, are promised; other words may change. Only the first fault is told, and there is no graph; where a paper fixes which is first, that is promised. Settings when types are put together, and in brackets who else is named, by whole names:

- the type, `garden.row`: there twice, or not there; owned twice (the links); described in another revision or class (the link or way back that says it); a circle of owners has all, in the order of the keys
- the field, `garden.row.bed`: no such target, or another class (the key); a required link, or one with a reference as its default, to a module that may be absent and is (the module); two ways back for it (both); a kind of your own with `Ref` as its `value_type`, not a `Link`
- the way back, `garden.bed.rows`: its source is missing (the source), it's there twice (the links), or is that of a field; if only its target is missing, the link is refused first
- the name of a class under two keys (the keys); the code of a move that leaves a state twice (the type, the state that is left, and the state that each of the first two such moves leads to, in the order of the moves; a third isn't named; a state by its member's name, `RIPE`, not its value); for what is wrong by itself, as an `Owned` by an optional link, see its paper

## Limits

- It doesn't store, make IDs, carry out moves or look at records: a target may be missing, two rows may have one number, a tree may go round. It knows no commands or screens.
- A link asks for no revision, since an ID outlives it; a structure does. A `Ref` deeper inside a value isn't seen. A right graph may be impossible to fill: two types may need each other.
- **Will change in 0.4:** `Ref.at` will need a `tenant`, and `Snapshot` and `BESIDE` will have one.

## What is promised

- `doctype`: `define`, `DocType`, `AnyDocType`, `Defined`; `snapshot`: `Ref`, `Snapshot`, `ID`, `BESIDE`; `description`: `Description`, `Constraint`, `constraints_of`; `link`: `Link`, `OnDelete`, `LinkFault`, `WrongTarget`, `Pointer`, `link_of`
- `structure`: `Owned`, `Tree`, `Reverse`, `Structure`, `check_structures`; `registry`: `Registry`, `Owner`, `UnknownDocType`; `graph`: `Graph`, `Connection`, `Inactive`, `Bond`; `lifecycle`: `Lifecycle`, `NoLifecycle`, `Life`, `Move`, `MoveFault`, `UnknownState`, `UnknownMove`, `NotFromHere`, `Blocked`

Import them from `dotmac_core.<module>`. Papers K06a to K08b and K15a describe them. **What may grow after 0.2,** and a type checker may then ask for the new case: `OnDelete`, `Bond` and `Structure`. `LinkFault`, `MoveFault` and `Life` stay as they are. **Changes:** 0.2.0 adds these eight modules; a program for 0.1 needs no change.
