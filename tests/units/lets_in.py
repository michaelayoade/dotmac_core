"""What may be handed to the core, each with a paper and line that allows it (DEC-026).

A world asks each operation and rule with every example of a type it is given, at
every place, and on both sides where two are compared. The expected answer is still
worked out in the test. An example that is missing is added here and asked in every
row. The paper names are those in ``docs``; the line numbers are those of the papers
on the newest branch, ``work/worlds-links``. What needs actors, contexts or tenants
is in ``lets_in_access.py``.
"""

import dataclasses
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from enum import Enum, Flag
from functools import cache
from types import MappingProxyType
from typing import Final, Optional, final, override
from uuid import UUID

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import AnyDocType, define
from dotmac_core.fields import Absence, Accepted, FieldType, Rejected, absence
from dotmac_core.integer_field import IntegerField
from dotmac_core.kinds import KindWithSettings, ReadyKind
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Member, Record, Schema, schema_of
from dotmac_core.snapshot import Ref
from dotmac_core.text_field import TextField

#: How many of a thing: none, one, two, three (K08a line 33: "which may be empty";
#: K04 line 21; DEC-026 (1)).
HOW_MANY: Final = (0, 1, 2, 3)


# Values of a field. Python calls several of them equal; they are different values.


@dataclass(frozen=True)
class Point:
    """A frozen data class as a value (K05.1a line 24); ``repr`` hides one part."""

    x: object
    hidden: object = dataclasses.field(default=0, repr=False)


_ONES: Final[dict[str, object]] = {
    "one": 1,  # K01.2 line 33
    "true": True,  # K01.4 line 13
    "decimal 1.0": Decimal("1.0"),  # K06b line 57
    "decimal 1.00": Decimal("1.00"),  # K06b line 57; K01.3 line 39
}

_POINT: Final = Point(1)

#: Some are one value built otherwise: a part that stands twice, or two equal parts.
_VALUES: Final[dict[str, object]] = {
    "null": None,  # K01.9 line 14; K05.1a line 39
    "the text None": "None",  # K01.1 line 36
    "empty text": "",  # K05.1a line 26; K05.1c line 43: of its own class
    "empty bytes": b"",  # K05.1a line 26
    "zero": 0,  # K01.2 line 33
    "false": False,  # K01.4 line 15
    "fraction one": 1.0,  # K05.1a line 26: a number
    "day": date(2026, 1, 1),  # K01.5 line 19
    "no time passed": timedelta(0),  # K05.1a line 26: a length of time
    "moment in UTC": datetime(2026, 1, 1, tzinfo=UTC),  # K01.6 line 19
    "moment without a zone": datetime(2026, 1, 1),  # K05.1a line 27
    "time of day": time(0, 0),  # K05.1a line 27
    "a UUID of zeros": UUID(int=0),  # K01.7 line 14
    "a tuple of a class": (str,),  # K05.1a lines 26 and 28
    "empty tuple": (),  # K05.1a line 28
    "empty set": frozenset(),  # K05.1a line 28
    **_ONES,
    **{f"a tuple of {name}": (one,) for name, one in _ONES.items()},  # K05.1a line 28
    **{f"a set of {name}": frozenset({one}) for name, one in _ONES.items()},  # same
    **{f"a point of {name}": Point(one) for name, one in _ONES.items()},  # line 24
    "a point with a hidden part": Point(1, 2),  # K05.1a line 29: all it carries counts
    "a point with a hidden zero": Point(1, Decimal("0.0")),  # K05.1a line 29
    "a tuple of one twice": (1, 1),  # K05.1c lines 45-46: in the place of a part
    "a tuple of one point twice": (_POINT, _POINT),  # K05.1b line 67: a shared object
    "a tuple of two equal points": (Point(1), Point(1)),  # K05.1b line 67
}
VALUES: Final[Mapping[str, object]] = MappingProxyType(_VALUES)


@final
@dataclass(frozen=True, slots=True)
class Taking(FieldType[object, Absence]):
    """Carry values of one class in a test (K05.1a line 3).

    No example of an honest kind: it takes whatever is inside (K05.1c lines 45-52).
    """

    of: type[object]

    @property
    @override
    def value_type(self) -> type[object]:
        return self.of

    @property
    @override
    def written_type(self) -> type[object]:  # K05.1b line 22: brackets where needed
        if self.of is tuple:
            return tuple[object, ...]
        return frozenset[object] if self.of is frozenset else self.of

    @override
    def validate(self, value: object) -> Accepted[object] | Rejected[Absence]:
        return Accepted(value) if type(value) is self.of else absence(value)


def holding(value: object) -> Nullable[object, Absence]:
    """Give a field that takes this value, null too (K01.9 line 14)."""
    return Nullable(Taking(str if value is None else type(value)))


# States: each a few choices of one enumeration, the first a start (K15a line 54).


def states() -> Mapping[str, tuple[Enum, ...]]:
    """Give each group of choices, its enumeration made anew at every call."""

    class Plain(Enum):  # K01.8 lines 6-8
        NEW = "new"
        READY = "ready"

    class Unhashable(Enum):  # K15a lines 150-152: states that can't be hashed
        NEW = "new"
        READY = "ready"
        __hash__ = None  # type: ignore[assignment]

    class AllEqual(Enum):  # K01.8 lines 21 and 33: the choices themselves
        NEW = "new"
        READY = "ready"

        def __eq__(self, other: object) -> bool:
            return True

        __hash__ = Enum.__hash__

    class Bits(Flag):
        OFF = 0  # K01.8 line 45: a named zero
        READ = 1
        WRITE = 2
        BOTH = 3  # K01.8 lines 21 and 45: a combination with a name

    class Aliased(Enum):  # K01.8 line 3: an ordinary enumeration
        NEW = "new"
        FIRST = "new"  # noqa: PIE796  # the second name of NEW
        READY = "ready"

    class CountsAsFalse(Enum):  # K01.8 line 33: methods are welcome
        NEW = "new"
        READY = "ready"

        def __bool__(self) -> bool:
            return False

    class Only(Enum):  # K01.8 line 15: at least one choice
        DONE = "done"

    class Order:
        class State(Enum):  # K01.8 line 3: an ordinary enumeration, inside a class
            NEW = "new"
            READY = "ready"

    class Three(Enum):  # K15a line 139: three states
        NEW = "new"
        READY = "ready"
        DONE = "done"

    return MappingProxyType(
        {
            "plain": (Plain.NEW, Plain.READY),
            "unhashable": (Unhashable.NEW, Unhashable.READY),
            "equal to each other": (AllEqual.NEW, AllEqual.READY),
            "zero": (Bits.OFF, Bits.READ),
            "a second name": (Aliased.FIRST, Aliased.READY),
            "a combination with a name": (Bits.BOTH, Bits.WRITE),
            "counted as false": (CountsAsFalse.NEW, CountsAsFalse.READY),
            "only one": (Only.DONE,),
            "inside a class": (Order.State.NEW, Order.State.READY),
            "three": (Three.NEW, Three.READY, Three.DONE),  # each may be the start
        }
    )


#: Moves between three states, by place: one code from two states, two codes between
#: the same two, and a move to where it began (K15a lines 81 and 139-144).
MOVES: Final = (("go", 0, 1), ("go", 1, 2), ("skip", 0, 1), ("stay", 2, 2))


# Fields, names and keys.

#: A field of the record, or one that is added: ``id`` (K06b lines 76-78), an underscore
#: inside and a digit (K04 line 119), a Python keyword (K04 line 119; only from data).
FIELD_NAMES: Final = ("name", "id", "a_b", "a1", "class")
#: K04 line 119. ``name`` of the record and ``hr.name`` added stand side by side
#: (K04 line 117).
SOURCES: Final = ("hr", "custom", "a_b", "x1", "class")
#: K06a line 48: ASCII letters, digits and ``_``, starting with a letter.
KEYS: Final = ("sample.node", "a_b.c_d", "a1.b2", "class.def")
#: Only added: a record's own field may not have these names (K06a line 51).
ADDED_ONLY: Final = ("tenant", "version")
#: The first of each, then one that begins with it, ends with it, and differs in case
#: (K05.1b lines 88-94; K08a lines 132-135).
LIKE_NAMES: Final = ("a", "ab", "ba", "A")
LIKE_SOURCES: Final = ("hr", "hrplus", "xhr", "HR")
LIKE_KEYS: Final = ("crm.point", "crm.points", "xcrm.point", "Crm.point")


# A DocType, beside another of its key.


@cache
def node() -> type[Record]:
    """Give the record class of the DocTypes (K06a line 50)."""

    class Node(Record):
        name: Declared[str] = field(TextField(max_length=20), default="n")

    return Node


@cache
def other_node() -> type[Record]:
    """Give another class of the same name, with the same field (K06a line 67)."""

    class Node(Record):
        name: Declared[str] = field(TextField(max_length=20), default="n")

    return Node


def extended(
    record: type[Record],
    source: str,
    name: str,
    *,
    default: int = 1,
    lowest: int = 0,
) -> Schema:
    """Give the schema of a record with one added number (K06a lines 13-17)."""
    added = Member(name, IntegerField(minimum=lowest), default=default)
    return schema_of(record).extended(source, Schema("Added", (added,)))


def schemas() -> Mapping[str, Schema]:
    """Give ``name`` of its own beside ``hr.name`` and ``custom.name``, both orders.

    K04 lines 117-125. A record takes either order (K05 lines 39-41), though the two
    schemas list their members differently.
    """
    added = Schema("Added", (Member("name", TextField(max_length=20), default="n"),))
    own = schema_of(node())
    return MappingProxyType(
        {
            "own": own,
            "hr then custom": own.extended("hr", added).extended("custom", added),
            "custom then hr": own.extended("custom", added).extended("hr", added),
        }
    )


def doctypes(key: str = "sample.node") -> Mapping[str, AnyDocType]:
    """Give DocTypes of one key, each made anew at every call.

    Ask also the same object on both sides. A second call gives each one equal but
    made apart (K06a line 54). The extensions differ from "extended" in one part
    each (K06a lines 91-94).
    """
    record = node()
    with_more = {
        "extended": extended(record, "hr", "notes"),  # K06a line 16
        "extended otherwise": extended(record, "hr", "x"),  # K06a line 52
        "other source": extended(record, "custom", "notes"),
        "other default": extended(record, "hr", "notes", default=2),
        "other setting": extended(record, "hr", "notes", lowest=1),
    }
    found = {
        name: define(key, 1, record, schema=schema).doctype
        for name, schema in with_more.items()
    }
    found["plain"] = define(key, 1, record).doctype  # K06a line 6
    for revision in (2, 9, 10):  # K06a line 49
        found[f"revision {revision}"] = define(key, revision, record).doctype
    found["another class"] = define(key, 1, other_node()).doctype  # K06a line 67
    return MappingProxyType(found)


def links(key: str = "sample.node") -> Mapping[str, Link[Record]]:
    """Give a link written with a class, its quoted name and ``Record``.

    K07a line 138 (L4).
    """
    return MappingProxyType(
        {
            "class": Link(key, Ref[node()]),
            "quoted": Link(key, Ref["Node"]),
            "record": Link(key, Ref[Record]),
        }
    )


def refs() -> Mapping[str, Ref[Record]]:
    """Give a reference for every ID, to the plain DocType (K07a line 135)."""
    plain = doctypes()["plain"]
    return MappingProxyType({name: Ref(plain, one) for name, one in IDS.items()})


# Kinds.


@dataclass(frozen=True, slots=True)
class Pair(FieldType[tuple[int, int], Absence]):
    """A kind that stands on ``FieldType`` itself, written with brackets."""

    @property
    @override
    def value_type(self) -> type[object]:
        return tuple

    @override
    def validate(self, value: object) -> Accepted[tuple[int, int]] | Rejected[Absence]:
        if type(value) is tuple and len(value) == 2:
            first, second = value
            if type(first) is int and type(second) is int:
                return Accepted((first, second))
        return absence(value)


@final
@dataclass(frozen=True, slots=True)
class BuiltOnPair(Pair):
    """A kind built on another kind (K05.1b lines 11-13)."""


# K05.1b line 23: ``Optional[str]`` is the same union as ``str | None``.
@final
@dataclass(frozen=True, slots=True)
class WritesOptional(FieldType[Optional[str], Absence]):  # noqa: UP045
    @property
    @override
    def value_type(self) -> type[object]:
        return str

    @override
    def validate(self, value: object) -> Accepted[str | None] | Rejected[Absence]:
        return Accepted(value) if type(value) is str else absence(value)


@final
@dataclass(frozen=True, slots=True)
class Fault:
    number: int


@final
@dataclass(frozen=True, slots=True)
class TwoFaults(FieldType[str, Absence | Fault]):
    """A kind that tells two faults at once (K05.1a lines 45-46; K05.1c line 44)."""

    @property
    @override
    def value_type(self) -> type[object]:
        return str

    @override
    def validate(
        self, value: object
    ) -> Accepted[str] | Rejected[Absence] | Rejected[Fault]:
        if type(value) is not str:
            return absence(value)
        return Rejected((Fault(1), Fault(2))) if value == "two" else Accepted(value)


#: Each kind with a value that it takes and one that it refuses.
KINDS: Final[
    Mapping[str, tuple[Callable[[], FieldType[object, object]], object, object]]
] = MappingProxyType(
    {
        "direct": (lambda: TextField(max_length=3), "a", "long"),  # K05.1a line 22
        "direct with brackets": (Pair, (1, 2), (1,)),  # K05.1b lines 7-9
        "built on another": (BuiltOnPair, (1, 2), (1, True)),  # K05.1b line 12
        "writes Optional": (WritesOptional, "a", 1),  # K05.1b line 23
        "two faults": (TwoFaults, "one", "two"),  # K05.1a lines 45-46
    }
)


@cache
def settings_record() -> type[Record]:
    """Give the record of what data may say about a text (K05.1c line 14)."""

    class Settings(Record):
        most: Declared[int] = field(IntegerField(minimum=1), default=3)

    return Settings


def _text(settings: Record) -> TextField:
    return TextField(max_length=getattr(settings, "most"))  # noqa: B009


def allowed_kinds() -> tuple[object, ...]:
    """Give both ways to allow a kind, with qualified codes (K05.1c lines 13-14)."""
    return (
        ReadyKind("map.home", TextField(max_length=3)),  # K05.1c line 5
        KindWithSettings("map.point", settings_record(), _text),  # K05.1c line 6
    )


# IDs: every version is an identifier (K01.7 line 14; K06b lines 44 and 67-69).

IDS: Final[Mapping[str, UUID]] = MappingProxyType(
    {
        "zero": UUID(int=0),  # K06b line 129
        "one": UUID(int=1),  # K06b line 129
        "differs at the start": UUID(int=2**127 + 1),  # from "one" only at its start
        "highest": UUID(int=2**128 - 1),  # K06b line 129
        "version 1": UUID("c232ab00-9414-11ec-b3c8-9f6bdeced846"),
        "version 4": UUID("919108f7-52d1-4320-9bac-f847db4148a8"),
    }
)
