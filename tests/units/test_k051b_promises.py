"""Promises of K01, K04, K05 and K05.1, each beside the neighbour it is mistaken for.

The modules go out without the other rows, so each promise is held here or in another
test of this row, not only where a later row happens to meet it.
"""

import os
import subprocess
import sys
from collections.abc import Iterator, Mapping
from dataclasses import InitVar, dataclass, field
from datetime import datetime, time, timedelta, timezone
from decimal import Decimal
from enum import Enum
from operator import eq
from pathlib import Path
from typing import Annotated, List, Literal, Optional, override  # noqa: UP035  # asked

import pytest
from fixed import anew, gives, read, refuses, said

import dotmac_core
from dotmac_core.choice_field import ChoiceField
from dotmac_core.decimal_field import DecimalField
from dotmac_core.declared import Declared
from dotmac_core.declared import field as declare
from dotmac_core.fields import (
    Accepted,
    DefinitionError,
    FieldType,
    Rejected,
    WrongType,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.nullable import Nullable
from dotmac_core.record import part_of, record_from, values_of
from dotmac_core.same import is_same
from dotmac_core.schema import (
    Member,
    Record,
    RecordError,
    Schema,
    UnknownField,
    schema_of,
)
from dotmac_core.text_field import (
    ForbiddenCharacter,
    TextField,
    TooLong,
    TooShort,
)
from dotmac_core.unchangeable import cannot_change, makes_unchangeable
from dotmac_core.values import Value, Values


def test_a_longer_tuple_is_another_also_when_the_rest_is_null() -> None:
    for one, other in (((1,), (1, None)), ((1, None), (1,)), (((),), ((), None))):
        answer = gives(is_same, one, other)
        assert answer is False


def test_a_part_kept_outside_the_constructor_is_compared_too() -> None:
    @dataclass(frozen=True)
    class Kept:
        given: InitVar[Decimal]
        kept: Decimal = field(init=False)

        def __post_init__(self, given: Decimal) -> None:
            object.__setattr__(self, "kept", given)

    answer = gives(is_same, Kept(Decimal(1)), Kept(Decimal(2)))
    assert answer is False
    answer = gives(is_same, Kept(Decimal(1)), Kept(Decimal(1)))
    assert answer is True


def test_zones_whose_names_differ_in_case_are_written_differently() -> None:
    ahead = timedelta(hours=1)
    lower, upper = timezone(ahead, "wat"), timezone(ahead, "WAT")
    moment = datetime(2026, 1, 1, tzinfo=lower)
    for one, other in ((lower, upper), (moment, moment.replace(tzinfo=upper))):
        answer = gives(is_same, one, other)
        assert answer is False


def test_a_time_in_a_fixed_zone_cannot_change() -> None:
    for zone in (None, timezone(timedelta(hours=1)), timezone.utc):  # noqa: UP017
        answer = gives(cannot_change, time(9, tzinfo=zone))
        assert answer is True


def test_a_class_built_on_a_frozen_one_is_not_made_unchangeable() -> None:
    @dataclass(frozen=True, slots=True)
    class Frozen:
        limit: int = 1

    class Built(Frozen):
        pass

    answer = gives(makes_unchangeable, Built)
    assert answer is False


def test_a_frozen_class_on_a_list_can_change() -> None:
    @dataclass(frozen=True)
    class Bag(list[int]):
        limit: int = 1

    answer = gives(cannot_change, Bag())
    assert answer is False


def test_a_choice_of_another_list_is_judged_by_what_it_holds() -> None:
    class Inner(Enum):
        ITEM = []  # noqa: RUF012  # the changeable thing that is asked about

    class Outer(Enum):
        ITEM = Inner.ITEM

    answer = gives(cannot_change, Outer.ITEM)
    assert answer is False


def given_class() -> type[Record]:
    class Given(Record):
        postalCode: Declared[int] = declare(IntegerField())  # noqa: N815  # as written
        self: Declared[int] = declare(IntegerField(), default=1)

    return Given


def added_class() -> type[Record]:
    class Added(Record):
        rate: Declared[int] = declare(IntegerField())
        hreflang: Declared[int] = declare(IntegerField(), default=2)
        Code: Declared[int] = declare(IntegerField(), default=3)

    return Added


def more_classes() -> tuple[type[Record], ...]:
    """Parts that were not added: one with fewer fields, more, or another order."""

    class Fewer(Record):
        rate: Declared[int] = declare(IntegerField())

    class More(Record):
        rate: Declared[int] = declare(IntegerField())
        hreflang: Declared[int] = declare(IntegerField(), default=2)
        Code: Declared[int] = declare(IntegerField(), default=3)
        last: Declared[int] = declare(IntegerField(), default=4)

    class Turned(Record):
        hreflang: Declared[int] = declare(IntegerField(), default=2)
        rate: Declared[int] = declare(IntegerField())
        Code: Declared[int] = declare(IntegerField(), default=3)

    return Fewer, More, Turned


def full_schema(given: type[Record], added: type[Record]) -> Schema:
    return schema_of(given).extended("hr", schema_of(added))


def test_a_name_is_kept_as_it_is_written() -> None:
    given = gives(given_class)
    one = gives(given, postalCode=7, self=3)
    held = (read(one, "postalCode"), read(one, "self"))
    assert held == (7, 3)
    schema = gives(schema_of, given)
    names = gives(lambda: [member.name for member in schema.members])
    assert names == ["postalCode", "self"]
    items = gives(lambda: values_of(one).items)
    named = gives(lambda: [item.name for item in items])
    assert named == ["postalCode", "self"]
    values = gives(values_of, one)
    answer = gives(values.read, "postalCode", int)
    claim = gives(eq, answer, 7)
    assert claim
    member = gives(Member, "postalCode", gives(IntegerField))
    name = read(member, "name")
    assert name == "postalCode"
    refused = gives(record_from, given, {"postalcode": 7})
    assert type(refused) is Rejected
    told = gives(lambda: [error.name for error in refused.errors])
    assert told == ["postalCode", "postalcode"]


def test_a_part_keeps_names_that_begin_like_its_source() -> None:
    given, added = gives(given_class), gives(added_class)
    full = gives(full_schema, given, added)
    data = {"postalCode": 7, "hr.rate": 5}
    answer = gives(record_from, given, data, full)
    assert type(answer) is Accepted
    part = gives(part_of, answer.value, "hr", added)
    held = (read(part, "rate"), read(part, "hreflang"), read(part, "Code"))
    assert held == (5, 2, 3)


def test_a_part_is_taken_only_as_it_was_added() -> None:
    given, added = gives(given_class), gives(added_class)
    full = gives(full_schema, given, added)
    data = {"postalCode": 7, "hr.rate": 5}
    answer = gives(record_from, given, data, full)
    assert type(answer) is Accepted
    for part in gives(more_classes):
        heard = refuses(DefinitionError, part_of, answer.value, "hr", part)
        words = f"hr: is not a part declared by {part.__name__}"
        assert str(heard) == words


@dataclass(frozen=True)
class Pairs(FieldType[tuple[int, int], object]):
    @property
    @override
    def value_type(self) -> type[tuple[int, int]]:
        return tuple

    @override
    def validate(self, value: object) -> Rejected[object]:
        return Rejected((value,))


class PlainOnPairs(Pairs):
    """A class built on a kind says what its values are as the kind does."""


def test_a_kind_built_on_a_kind_is_written_with_the_same_brackets() -> None:
    kind = gives(PlainOnPairs)
    written = read(kind, "written_type")
    assert written == tuple[int, int]


def test_the_older_spelling_of_or_null_is_the_same_type() -> None:
    def declared() -> type[Record]:
        class Note(Record):
            text: Declared[Optional[str]] = declare(  # noqa: UP045  # this spelling
                Nullable(TextField(max_length=3))
            )

        return Note

    note = gives(declared)
    answer = gives(record_from, note, {"text": None})
    assert type(answer) is Accepted


# Python remembers ``Optional[str]`` in the order in which it was first written, so a
# kind written with it is asked where nothing was written before.
FRESH = """
from dataclasses import dataclass
from typing import Optional
from dotmac_core.fields import Accepted, FieldType
from dotmac_core.schema import Member


@dataclass(frozen=True)
class OrNull(FieldType[Optional[str], object]):
    @property
    def value_type(self):
        return str

    def validate(self, value):
        return Accepted(value)


print(Member("a", OrNull()).written_type.__name__)
"""


def test_a_kind_written_with_optional_is_read_in_a_fresh_interpreter() -> None:
    package = Path(dotmac_core.__file__).parent
    done = gives(
        subprocess.run,
        [sys.executable, "-c", FRESH],
        env={**os.environ, "PYTHONPATH": str(package.parent)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert (done.returncode, done.stdout) == (0, "str\n"), done.stderr


def test_a_choice_is_the_one_given_also_where_all_say_equal() -> None:
    class Alike(Enum):
        A = 1
        B = 2

        @override
        def __eq__(self, other: object) -> bool:
            return True

        __hash__ = None  # type: ignore[assignment]

    kind = gives(ChoiceField, choices=Alike)
    answer = gives(kind.validate, Alike.B)
    assert type(answer) is Accepted
    assert answer.value is Alike.B


def test_a_value_says_its_name() -> None:
    one = gives(Value, "postalCode", 1, given=True)
    name = read(one, "name")
    assert name == "postalCode"


# One space, a composed and a written-apart letter, a sign beyond 16 bits and an
# invisible one: each way of counting other than by code point gives another number.
MIXED = " \u00e9e\u0301\U0001f600\u200b "


def test_a_length_counts_code_points_of_the_text_as_it_is() -> None:
    length = 7
    exact = gives(TextField, min_length=length, max_length=length)
    answer = gives(exact.validate, MIXED)
    assert type(answer) is Accepted
    claim = gives(eq, answer.value, MIXED)
    assert claim
    short = gives(TextField, min_length=length + 1, max_length=20)
    heard = gives(short.validate, MIXED)
    assert type(heard) is Rejected
    expected = (gives(TooShort, minimum=length + 1, actual=length),)
    told = gives(eq, heard.errors, expected)
    assert told
    long = gives(TextField, max_length=length - 1)
    heard = gives(long.validate, MIXED)
    assert type(heard) is Rejected
    expected = (gives(TooLong, maximum=length - 1, actual=length),)
    told = gives(eq, heard.errors, expected)
    assert told


def test_only_control_line_break_and_half_characters_are_forbidden() -> None:
    kind = gives(TextField, max_length=9)
    # Format, private, not assigned, not a character, and other spaces.
    for one in "\u200b\u200e\ufeff\ue000\u0378\uffff\u00a0\u3000":
        text = f"a{one}b"
        answer = gives(kind.validate, text)
        assert type(answer) is Accepted, ascii(one)
        claim = gives(eq, answer.value, text)
        assert claim
    for one in ("\u200b", "\u200e", "\ufeff", " \u200b "):
        answer = gives(kind.validate, one)
        assert type(answer) is Accepted, ascii(one)


def test_a_forbidden_character_is_placed_by_code_points() -> None:
    kind = gives(TextField, max_length=9)
    answer = gives(kind.validate, "\U0001f600\u00e9\n")
    assert type(answer) is Rejected
    expected = (gives(ForbiddenCharacter, position=2),)
    told = gives(eq, answer.errors, expected)
    assert told


class SaysEqual:
    @override
    def __eq__(self, other: object) -> bool:
        return True

    __hash__ = None  # type: ignore[assignment]


def test_only_none_itself_is_null() -> None:
    for kind in (gives(IntegerField), gives(Nullable, gives(IntegerField))):
        answer = gives(kind.validate, SaysEqual())
        assert type(answer) is Rejected
        told = [type(one) for one in answer.errors]
        assert told == [WrongType]


def test_zero_fits_a_field_of_places_only() -> None:
    kind = gives(DecimalField, max_digits=2, decimal_places=2)
    for zero in ("0", "0.000", "0E+5"):
        answer = gives(kind.validate, Decimal(zero))
        assert type(answer) is Accepted, zero


def test_what_is_added_has_no_source_in_any_place() -> None:
    plain = gives(Member, "b", gives(IntegerField))
    sourced = gives(Member, "c", gives(IntegerField))
    base = gives(Schema, "B", (plain,))
    with_source = gives(base.extended, "s", gives(Schema, "C", (sourced,)))
    later = gives(Member, "d", gives(IntegerField))
    own = gives(Schema, "A", (gives(Member, "a", gives(IntegerField)),))
    last = gives(lambda: Schema("L", (*with_source.members[1:], later)))
    for added in (with_source, last):
        heard = refuses(DefinitionError, own.extended, "t", added)
        words = "t: must not have sources itself"
        assert str(heard) == words


@dataclass(frozen=True)
class Converting(FieldType[int, WrongType]):
    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int]:
        return Accepted(int(str(value)))


def test_read_by_gives_what_the_kind_accepted() -> None:
    values = gives(Values, (gives(Value, "a", "7", given=True),))
    answer = gives(values.read_by, "a", gives(Converting))
    assert type(answer) is int
    claim = gives(eq, answer, 7)
    assert claim


def test_records_of_classes_that_say_equal_are_not_equal() -> None:
    def declared() -> tuple[type[Record], type[Record]]:
        class SaysSame(type(Record)):
            def __eq__(cls, other: object) -> bool:
                return True

            __hash__ = type.__hash__

        class One(Record, metaclass=SaysSame):
            x: Declared[int] = declare(IntegerField())

        class Two(Record, metaclass=SaysSame):
            x: Declared[int] = declare(IntegerField())

        return One, Two

    one, two = gives(declared)
    answer = gives(eq, gives(one, x=1), gives(two, x=1))
    assert answer is False


class Twice(Mapping[str, object]):
    """Gives its names once, and another set the next time it is looked at."""

    def __init__(self) -> None:
        self.looks = 0

    @override
    def __iter__(self) -> Iterator[str]:
        self.looks += 1
        return iter(("postalCode",) if self.looks == 1 else ("postalCode", "late"))

    @override
    def __len__(self) -> int:
        return 1

    @override
    def __getitem__(self, name: str) -> object:
        return 7


def test_what_is_given_is_looked_at_once() -> None:
    given = Twice()
    answer = gives(record_from, gives(given_class), given)
    assert type(answer) is Accepted
    assert given.looks == 1


def test_names_that_are_no_text_refuse_all_that_was_given() -> None:
    schema = gives(schema_of, gives(given_class))
    for given in ({"postalCode": 7, 1: 2}, {1: 2}, [("postalCode", 7)], "postalCode"):
        answer = gives(schema.validate, given)
        assert type(answer) is Rejected, given
        told = [type(one) for one in answer.errors]
        assert told == [WrongType]


class Name(str):
    __slots__ = ()


def test_a_name_of_a_text_class_is_a_name() -> None:
    data = {Name("postalCode"): 7, Name("other"): 1}
    answer = gives(record_from, gives(given_class), data)
    assert type(answer) is Rejected
    expected = (gives(UnknownField, "other"),)
    told = gives(eq, answer.errors, expected)
    assert told


# ``atexit`` calls with no Python code around the call, as a thread of C would.
NOBODY_AROUND = """
import atexit
from dotmac_core.declared import field
from dotmac_core.integer_field import IntegerField

atexit.register(field, IntegerField())
"""


def test_a_field_asked_for_with_no_code_around_it_is_no_crash() -> None:
    package = Path(dotmac_core.__file__).parent
    done = gives(
        subprocess.run,
        [sys.executable, "-c", NOBODY_AROUND],
        env={**os.environ, "PYTHONPATH": str(package.parent)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert (done.returncode, done.stderr) == (0, "")


@dataclass(frozen=True)
class GivesNull(FieldType[int, WrongType]):
    """A kind with a mistake: it answers null to whatever it is asked."""

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int]:
        return Accepted(None)  # type: ignore[arg-type]  # the mistake


def test_null_is_an_answer_to_null_only() -> None:
    member = gives(Member, "a", gives(GivesNull))
    answer = gives(member.validate, None)
    assert type(answer) is Accepted
    for judged in (0, "", False, SaysEqual()):
        heard = gives(member.validate, judged)
        assert type(heard) is Rejected, judged
        told = [type(one) for one in heard.errors]
        assert told == [WrongType]


def test_a_schema_of_another_name_is_refused_also_extended() -> None:
    given, added = gives(given_class), gives(added_class)
    own = gives(schema_of, given)
    other = gives(Schema, "Other", own.members)
    full = gives(other.extended, "hr", gives(schema_of, added))
    data = {"postalCode": 7, "hr.rate": 5}
    heard = refuses(DefinitionError, record_from, given, data, full)
    words = "Other: must be the schema of Given, extended"
    assert str(heard) == words


def test_a_part_has_nothing_of_a_source_that_ends_like_its_own() -> None:
    given, added = gives(given_class), gives(added_class)
    one = gives(full_schema, given, added)
    full = gives(one.extended, "r", gives(schema_of, added))
    data = {"postalCode": 7, "hr.rate": 5, "r.rate": 9}
    answer = gives(record_from, given, data, full)
    assert type(answer) is Accepted
    part = gives(part_of, answer.value, "r", added)
    items = gives(lambda: values_of(part).items)
    held = gives(lambda: [(item.name, item.value, item.given) for item in items])
    assert held == [("rate", 9, True), ("hreflang", 2, False), ("Code", 3, False)]


def written_as(kind_says: object) -> FieldType[object, object]:
    """Make a kind of pairs that writes its type in the given way."""

    @dataclass(frozen=True)
    class Written(FieldType[object, object]):
        @property
        @override
        def value_type(self) -> type[object]:
            return tuple

        @property
        @override
        def written_type(self) -> type[object]:
            return kind_says

        @override
        def validate(self, value: object) -> Rejected[object]:
            return Rejected((value,))

    return Written()


def declared_as(kind_says: object, record_says: object) -> str:
    """Name what a record gets that declares such a kind in the given words."""

    def declare_record() -> None:
        class Sample(Record):
            of: Declared[record_says] = declare(written_as(kind_says))

    return said(declare_record)


class CallsAllEqual(type):
    """A metaclass by which its classes are equal to each other."""

    @override
    def __eq__(cls, other: object) -> bool:
        return type(other) is CallsAllEqual

    @override
    def __hash__(cls) -> int:
        return 0


def alike() -> type:
    """Give one more class that looks like every other of its kind."""
    made = CallsAllEqual("Alike", (), {})
    made.__module__ = "elsewhere"
    return made


def one_part_apart() -> dict[str, tuple[object, object, str]]:
    """Give a kind's type, what a record writes instead, and the kind's words."""
    note = tuple[Annotated[int, "cm"], int]
    note_words = "tuple[typing.Annotated[int, 'cm'], int]"
    two = tuple[Annotated[int, "cm", "in"], int]
    one_listed = tuple[Annotated[int, ["cm"]], int]
    two_listed = tuple[Annotated[int, ["cm", "in"]], int]
    listed = tuple[list[int], int]
    nested = tuple[tuple[int], int]
    unpacked = tuple[*tuple[int], int]
    union = tuple[int | str, int]
    wider = tuple[int | str | bytes, int]
    literal = tuple[Literal["a"], int]
    literals = tuple[Literal["a", "b"], int]
    return {
        "another note": (note, tuple[Annotated[int, "in"], int], note_words),
        "no note": (note, tuple[int, int], note_words),
        "a note more": (note, two, note_words),
        "a note less": (
            two,
            note,
            "tuple[typing.Annotated[int, 'cm', 'in'], int]",
        ),
        "a longer list in a note": (
            one_listed,
            two_listed,
            "tuple[typing.Annotated[int, ['cm']], int]",
        ),
        "a shorter list in a note": (
            two_listed,
            one_listed,
            "tuple[typing.Annotated[int, ['cm', 'in']], int]",
        ),
        "a tuple for a list in a note": (
            one_listed,
            tuple[Annotated[int, ("cm",)], int],
            "tuple[typing.Annotated[int, ['cm']], int]",
        ),
        "true for one in a note": (
            tuple[Annotated[int, 1], int],
            tuple[Annotated[int, True], int],
            "tuple[typing.Annotated[int, 1], int]",
        ),
        "one for true in a note": (
            tuple[Annotated[int, True], int],
            tuple[Annotated[int, 1], int],
            "tuple[typing.Annotated[int, True], int]",
        ),
        "a point number for one in a note": (
            tuple[Annotated[int, 1], int],
            tuple[Annotated[int, 1.0], int],
            "tuple[typing.Annotated[int, 1], int]",
        ),
        "one for a point number in a note": (
            tuple[Annotated[int, 1.0], int],
            tuple[Annotated[int, 1], int],
            "tuple[typing.Annotated[int, 1.0], int]",
        ),
        "another class in a list in a note": (
            tuple[Annotated[int, [alike()]], int],
            tuple[Annotated[int, [alike()]], int],
            "tuple[typing.Annotated[int, [<class 'elsewhere.Alike'>]], int]",
        ),
        "another class before the brackets": (listed, nested, "tuple[list[int], int]"),
        "another class between them": (
            listed,
            tuple[list[str], int],
            "tuple[list[int], int]",
        ),
        "unpacked": (nested, unpacked, "tuple[tuple[int], int]"),
        "not unpacked": (unpacked, nested, "tuple[*tuple[int], int]"),
        "the older way to write a list": (
            listed,
            tuple[List[int], int],  # noqa: UP006  # this spelling
            "tuple[list[int], int]",
        ),
        "a class more in a union": (union, wider, "tuple[int | str, int]"),
        "a class less in a union": (wider, union, "tuple[int | str | bytes, int]"),
        "a value more in a literal": (
            literal,
            literals,
            "tuple[typing.Literal['a'], int]",
        ),
        "a value less in a literal": (
            literals,
            literal,
            "tuple[typing.Literal['a', 'b'], int]",
        ),
        "true for one in a literal": (
            tuple[Literal[1], int],
            tuple[Literal[True], int],
            "tuple[typing.Literal[1], int]",
        ),
    }


@pytest.mark.parametrize("label", list(one_part_apart()))
def test_a_declaration_one_part_from_the_kinds_type_is_refused(label: str) -> None:
    kind_says, record_says, words = one_part_apart()[label]
    answer = declared_as(kind_says, record_says)
    rule = f"of: must have its type written as Declared[{words}]"
    assert answer == f"DefinitionError: {rule}"
    answer = declared_as(kind_says, kind_says)
    assert answer == "made", answer


def test_the_same_type_written_again_is_taken() -> None:
    """A union and a literal hold their parts in any order."""
    for kind_says, record_says in (
        (tuple[Annotated[int, "cm"], int], tuple[Annotated[int, "cm"], int]),
        (tuple[Annotated[int, ["cm"]], int], tuple[Annotated[int, ["cm"]], int]),
        (tuple[list[int], int], tuple[list[int], int]),
        (tuple[*tuple[int], int], tuple[*tuple[int], int]),
        (tuple[int | str, int], tuple[str | int, int]),
        (tuple[Literal["a", "b"], int], tuple[Literal["b", "a"], int]),
    ):
        answer = declared_as(kind_says, record_says)
        assert answer == "made", answer


@pytest.mark.parametrize(
    ("source", "name"),
    [("", ""), ("_a", "_a"), ("a.b", "a.b"), ("a b", "a b"), (5, "5")],
)
def test_a_part_is_asked_by_the_name_of_a_source(source: str, name: str) -> None:
    """The fields of the record itself are those of no source: ``""`` asks none."""

    def declared() -> type[Record]:
        class Own(Record):
            a: Declared[int] = declare(gives(IntegerField))

        return Own

    own = gives(declared)
    record = gives(own, a=1)
    rule = "must be ASCII letters, digits and _, starting with a letter"
    answer = said(part_of, record, source, own)
    assert answer == f"DefinitionError: {name}: {rule}"


def test_two_not_a_numbers_of_one_form_are_the_same() -> None:
    """Python takes no such number for equal to any; the form is what counts."""
    for text in ("NaN", "sNaN"):
        answer = gives(is_same, Decimal(text), Decimal(text))
        assert answer is True
        answer = gives(is_same, (Decimal(text),), (Decimal(text),))
        assert answer is True
    answer = gives(is_same, (Decimal("NaN"),), (Decimal("NaN1"),))
    assert answer is False


def test_two_tuples_of_two_classes_that_call_themselves_equal_differ() -> None:
    answer = gives(is_same, (alike(),), (alike(),))
    assert answer is False


def test_a_schema_with_an_equal_name_is_that_of_the_record() -> None:
    """A schema is that of a record by its name and its fields."""

    def declared() -> type[Record]:
        class Named(Record):
            a: Declared[int] = declare(gives(IntegerField))

        return Named

    named_record = gives(declared)
    members = gives(schema_of, named_record).members
    schema = gives(Schema, anew("Named"), members)
    answer = gives(record_from, named_record, {"a": 1}, schema)
    assert type(answer) is Accepted


def test_an_error_of_a_record_names_a_value_that_is_no_mapping() -> None:

    def fail() -> None:
        errors = (WrongType(),)
        record = "Sample"
        raise RecordError(record, errors)

    answer = said(fail)
    assert answer == "RecordError: Sample: WrongType"


def test_a_declaration_used_again_is_refused_however_far_apart() -> None:
    def first_again() -> None:
        class Sample(Record):
            a: Declared[int] = declare(gives(IntegerField))
            b: Declared[int] = declare(gives(IntegerField))
            c: Declared[int] = a

    def second_again() -> None:
        class Sample(Record):
            a: Declared[int] = declare(gives(IntegerField))
            b: Declared[int] = declare(gives(IntegerField))
            c: Declared[int] = declare(gives(IntegerField))
            d: Declared[int] = b

    answer = said(first_again)
    assert answer == "DefinitionError: c: must not be used a second time"
    answer = said(second_again)
    assert answer == "DefinitionError: d: must not be used a second time"


def test_a_part_has_no_parts_of_its_own() -> None:
    """``part_of`` is asked of the whole record; a part holds no source."""

    def declared_base() -> type[Record]:
        class Base(Record):
            name: Declared[str] = declare(gives(TextField, max_length=9))

        return Base

    def declared_grading() -> type[Record]:
        class Grading(Record):
            grade: Declared[int] = declare(gives(IntegerField))

        return Grading

    base, grading = gives(declared_base), gives(declared_grading)
    schema = gives(gives(schema_of, base).extended, "hr", gives(schema_of, grading))
    given = {"name": "a", "hr.grade": 1}
    answer = gives(record_from, base, given, schema)
    assert type(answer) is Accepted
    part = gives(part_of, answer.value, "hr", grading)
    heard = said(part_of, part, "hr", grading)
    assert heard == "DefinitionError: hr: is not a part declared by Grading"
