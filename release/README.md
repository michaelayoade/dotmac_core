# dotmac-core 0.1.0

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

- It doesn't store, read or write JSON or pickle, convert (`"3"` is no number), change a record into a new one, link records, know users, rights or tenants, keep definitions made from data, or decide who may add a field. `problems` is slow on very deep values. Several interpreters in one process, and Python without its global lock, aren't promised.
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
