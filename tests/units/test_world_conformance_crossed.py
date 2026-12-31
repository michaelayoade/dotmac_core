"""The aid for authors of a kind, asked with everything that may come in (DEC-026).

The expected lines follow the K05.1c paper, lines 37 to 52.
"""

from dataclasses import dataclass, is_dataclass
from operator import eq
from typing import final, override

import pytest
from fixed import gives
from lets_in import IDS, KINDS, VALUES, Taking, states

from dotmac_core.choice_field import ChoiceField
from dotmac_core.conformance import problems
from dotmac_core.fields import (
    MISSING,
    Accepted,
    FieldType,
    IsMissing,
    IsNull,
    Rejected,
    WrongType,
)
from dotmac_core.uuid_field import UuidField

INSIDE = "good value 1: accepted with something else inside"

# The values of the list that each kind takes (K05.1a, K01.1).
TAKEN = {
    "direct": (),  # "None" is four long, and empty text says nothing
    "direct with brackets": ("a tuple of one twice",),
    "built on another": ("a tuple of one twice",),
    "writes Optional": ("the text None", "empty text"),
    "two faults": ("the text None", "empty text"),
}


def exactly(answer: object, lines: set[str]) -> bool:
    return type(answer) is tuple and sorted(answer) == sorted(lines)


@pytest.mark.parametrize("name", KINDS)
def test_every_value_as_a_wrong_one(name: str) -> None:
    make, good, bad = KINDS[name]
    wrong = (*VALUES.values(), bad)
    lines = {
        f"wrong value {number}: accepted"
        for number, one in enumerate(VALUES, 1)
        if one in TAKEN[name]
    }
    answer = gives(problems, make(), good=(good,), wrong=wrong)
    assert exactly(answer, lines), answer


@pytest.mark.parametrize("name", [one for one in VALUES if one != "null"])
def test_every_value_as_a_good_one(name: str) -> None:
    value = VALUES[name]
    other = "a" if type(value) is int else 1
    answer = gives(problems, Taking(type(value)), good=(value,), wrong=(other,))
    # A kind that takes any inside is seen to (lines 45 to 46, 51 to 52).
    holds = isinstance(value, tuple | frozenset) or is_dataclass(value)
    holds = holds and type(value) is not type
    assert exactly(answer, {INSIDE} if holds else set()), answer


@pytest.mark.parametrize("name", states())
def test_every_group_of_choices_is_honest(name: str) -> None:
    members = states()[name]
    others = states()[name]  # the same names, of another enumeration
    kind = gives(ChoiceField, choices=type(members[0]))
    wrong = (*others, "new", 0, None)
    claim = gives(eq, gives(problems, kind, good=members, wrong=wrong), ())
    assert claim


def test_every_id_is_a_good_one() -> None:
    good = tuple(IDS.values())
    claim = gives(eq, gives(problems, gives(UuidField), good=good, wrong=(1, "a")), ())
    assert claim


@final
@dataclass(frozen=True, slots=True)
class TwoForOne(FieldType[str, WrongType]):
    """Gives the fault that is expected, and one more."""

    first: str

    @property
    @override
    def value_type(self) -> type[str]:
        return str

    @override
    def validate(self, value: object) -> Accepted[str] | Rejected[object]:
        if type(value) is str:
            return Accepted(value)
        if value is MISSING:
            expected: object = IsMissing()
        else:
            expected = IsNull() if value is None else WrongType()
        more = IsNull() if value is MISSING else IsMissing()
        both = (expected, more) if self.first == "expected" else (more, expected)
        return Rejected(both)


@pytest.mark.parametrize("first", ["expected", "other"])
def test_exactly_that_one_fault(first: str) -> None:
    lines = {"nothing given: IsMissing is expected", "null: IsNull is expected"}
    lines |= {
        f"{one}: WrongType is expected"
        for one in ("object", "bool", "int", "float", "bytes", "tuple")
    }
    answer = gives(problems, TwoForOne(first), good=("a",), wrong=(1,))
    assert exactly(answer, lines), answer


@final
@dataclass(frozen=True)
class Listed:
    """A fault that holds a list, so it can change."""

    seen: list[int]


@final
@dataclass(frozen=True, slots=True)
class Careless(FieldType[str, object]):
    """Refuses a number with a fault that can change, or takes it as its text."""

    how: str

    @property
    @override
    def value_type(self) -> type[str]:
        return str

    @override
    def validate(self, value: object) -> Accepted[str] | Rejected[object]:
        if type(value) is str:
            return Accepted(value)
        if value == 7:
            if self.how == "takes it":
                return Accepted(str(value))
            return Rejected((Listed([]),))
        if value is MISSING:
            return Rejected((IsMissing(),))
        return Rejected((IsNull() if value is None else WrongType(),))


@pytest.mark.parametrize(
    ("how", "line"),
    [("takes it", "accepted"), ("changeable fault", "a fault that can change")],
)
def test_what_is_wrong_is_judged_by_both(how: str, line: str) -> None:
    answer = gives(problems, Careless(how), good=("a",), wrong=(7,))
    claim = gives(eq, answer, (f"wrong value 1: {line}",))
    assert claim, answer
