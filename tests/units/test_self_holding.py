"""Settings that hold themselves are compared to an end.

A frozen value can hold itself when the program hands itself to it while it is
made. Two such values are compared part by part, and each pair once.
"""

import signal
from collections.abc import Iterator
from dataclasses import dataclass, field
from inspect import currentframe
from types import FrameType
from typing import override

import pytest
from fixed import gives, read, refuses

from dotmac_core.declared import Declared
from dotmac_core.declared import field as declare
from dotmac_core.doctype import define
from dotmac_core.fields import Absence, DefinitionError, FieldType, absence
from dotmac_core.record import record_from
from dotmac_core.same import is_same
from dotmac_core.schema import Member, Record, Schema, schema_of

SECONDS = 5


class TooLongError(Exception):
    pass


def _stop(_number: int, _frame: FrameType | None) -> None:
    raise TooLongError


@pytest.fixture(autouse=True)
def time_limit() -> Iterator[None]:
    """Fail a comparison that has no end, so that it can't hang the run."""
    before = signal.signal(signal.SIGALRM, _stop)
    signal.alarm(SECONDS)
    yield
    signal.alarm(0)
    signal.signal(signal.SIGALRM, before)


def _itself() -> object:
    frame = currentframe()
    assert frame is not None
    assert frame.f_back is not None
    return read(frame.f_back, "f_locals")["self"]


@dataclass(frozen=True)
class Holding:
    part: object = field(default_factory=_itself)


@dataclass(frozen=True)
class Pair:
    number: int
    held: Holding


def test_two_values_that_hold_themselves_are_the_same() -> None:
    one, other = Holding(), Holding()
    assert one.part is one
    claim = gives(is_same, one, other)
    assert claim
    claim_2 = gives(is_same, Pair(1, one), Pair(1, other))
    assert claim_2


def test_what_differs_beside_them_is_still_seen() -> None:
    claim = not gives(is_same, Pair(1, Holding()), Pair(2, Holding()))
    assert claim


@dataclass(frozen=True)
class Numbered(FieldType[str, Absence]):
    pair: Pair

    @override
    @property
    def value_type(self) -> type[str]:
        return str

    @override
    def validate(self, value: object) -> object:
        return absence(value)


def numbered(number: int) -> type[Record]:
    class Row(Record):
        x: Declared[str] = declare(Numbered(Pair(number, Holding())))

    return Row


def test_a_record_with_another_schema_is_refused() -> None:
    own, other = gives(numbered, 1), gives(numbered, 2)
    wrong = gives(Schema, gives(schema_of, own).name, gives(schema_of, other).members)
    refuses(DefinitionError, record_from, own, {"x": "a"}, wrong)


def test_a_doctype_with_another_schema_is_refused() -> None:
    own = gives(numbered, 1)
    wrong = gives(
        Schema,
        gives(schema_of, own).name,
        (gives(Member, "x", Numbered(Pair(2, Holding()))),),
    )
    refuses(DefinitionError, define, "a.row", 1, own, schema=wrong)
