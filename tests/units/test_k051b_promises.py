"""Promises of K01, K04, K05 and K05.1, each beside the neighbour it is mistaken for.

The modules go out without the other rows, so each promise is held here or in another
test of this row, not only where a later row happens to meet it.
"""

import os
import subprocess
import sys
from dataclasses import InitVar, dataclass, field
from datetime import datetime, time, timedelta, timezone
from decimal import Decimal
from enum import Enum
from pathlib import Path
from typing import Optional, override

from fixed import gives, read, refuses, said

import dotmac_core
from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declared
from dotmac_core.declared import field as declare
from dotmac_core.fields import Accepted, DefinitionError, FieldType, Rejected
from dotmac_core.integer_field import IntegerField
from dotmac_core.nullable import Nullable
from dotmac_core.record import part_of, record_from, values_of
from dotmac_core.same import is_same
from dotmac_core.schema import Member, Record, schema_of
from dotmac_core.text_field import TextField
from dotmac_core.unchangeable import cannot_change, makes_unchangeable
from dotmac_core.values import Value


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


class Given(Record):
    postalCode: Declared[int] = declare(IntegerField())  # noqa: N815  # as written
    self: Declared[int] = declare(IntegerField(), default=1)


class Added(Record):
    rate: Declared[int] = declare(IntegerField())
    hreflang: Declared[int] = declare(IntegerField(), default=2)
    Code: Declared[int] = declare(IntegerField(), default=3)


def test_a_name_is_kept_as_it_is_written() -> None:
    one = gives(Given, postalCode=7, self=3)
    assert read(one, "postalCode") == 7
    assert read(one, "self") == 3
    schema = gives(schema_of, Given)
    names = gives(lambda: [member.name for member in schema.members])
    assert names == ["postalCode", "self"]
    named = gives(lambda: [item.name for item in values_of(one).items])
    assert named == ["postalCode", "self"]
    answer = gives(values_of(one).read, "postalCode", int)
    assert answer == 7
    member = gives(Member, "postalCode", gives(IntegerField))
    assert read(member, "name") == "postalCode"
    words = said(record_from, Given, {"postalcode": 7})
    assert words == "made"
    refused = gives(record_from, Given, {"postalcode": 7})
    assert type(refused) is Rejected
    told = gives(lambda: [error.name for error in refused.errors])
    assert told == ["postalCode", "postalcode"]


def test_a_part_keeps_names_that_begin_like_its_source() -> None:
    more = gives(schema_of, Added)
    full = gives(lambda: schema_of(Given).extended("hr", more))
    given = {"postalCode": 7, "hr.rate": 5}
    answer = gives(record_from, Given, given, full)
    assert type(answer) is Accepted
    part = gives(part_of, answer.value, "hr", Added)
    held = (read(part, "rate"), read(part, "hreflang"), read(part, "Code"))
    assert held == (5, 2, 3)


def test_a_part_is_taken_only_as_it_was_added() -> None:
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

    more = gives(schema_of, Added)
    full = gives(lambda: schema_of(Given).extended("hr", more))
    answer = gives(record_from, Given, {"postalCode": 7, "hr.rate": 5}, full)
    assert type(answer) is Accepted
    for part in (Fewer, More, Turned):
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
    assert read(kind, "written_type") == tuple[int, int]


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
    assert read(one, "name") == "postalCode"
