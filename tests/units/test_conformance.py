"""A kind proves itself; one that breaks a rule is told which."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

import pytest
from outside import Point, PointField

from dotmac_core.conformance import problems
from dotmac_core.date_field import DateField
from dotmac_core.fields import (
    MISSING,
    Accepted,
    FieldType,
    IsMissing,
    Rejected,
    absence,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.text_field import TextField

type Judge = Callable[[object], Accepted[object] | Rejected[object]]


@dataclass(frozen=True)
class Kind(FieldType[object, object]):
    """Judges as it is told."""

    of: type[object]
    judge: type[object]
    #: What stands in its brackets; with ``many``, any number of it.
    brackets: tuple[object, ...] = ()
    many: bool = False

    @property
    def value_type(self) -> type[object]:
        return self.of

    @property
    def written_type(self) -> type[object]:
        if self.many:
            return self.of[(*self.brackets, ...)]
        return self.of[self.brackets] if self.brackets else self.of

    def validate(self, value: object) -> Accepted[object] | Rejected[object]:
        return self.judge.judge(value)


def judging(judge: Judge) -> type[object]:
    return type("Judge", (), {"judge": staticmethod(judge)})


def pair(value: object) -> Accepted[object] | Rejected[object]:
    if type(value) is not tuple or [type(one) for one in value] != [int, int]:
        return absence(value)
    return Accepted(value) if value[0] >= 0 else Rejected(("negative",))


def texts(value: object) -> Accepted[object] | Rejected[object]:
    if type(value) is not frozenset or any(type(one) is not str for one in value):
        return absence(value)
    return Accepted(value) if value else Rejected(("empty",))


PAIR = (int, int)


def truths(value: object) -> Accepted[object] | Rejected[object]:
    if type(value) is not tuple or [type(one) for one in value] != [bool]:
        return absence(value)
    return Accepted(value) if value[0] else Rejected(("no",))


TEXTS = (str,)


def several(value: object) -> Accepted[object] | Rejected[object]:
    if type(value) is not tuple or any(type(one) is not int for one in value):
        return absence(value)
    return Accepted(value) if value else Rejected(("empty",))


@dataclass(frozen=True)
class Checked:
    """Refuses a wrong part itself."""

    size: int

    def __post_init__(self) -> None:
        if type(self.size) is not int:
            raise TypeError


def checked(value: object) -> Accepted[object] | Rejected[object]:
    if type(value) is not Checked:
        return absence(value)
    return Accepted(value) if value.size else Rejected(("empty",))


@pytest.mark.parametrize(
    ("kind", "good", "wrong"),
    [
        (TextField(max_length=3), ("a", "abc"), ("", "abcd", 5)),
        (IntegerField(minimum=1), (1, 5), (0, "1")),
        (DateField(maximum=date(2026, 1, 1)), (date(2026, 1, 1),), (date.max,)),
        (PointField(), (Point(1, 2), Point(0, 9)), (Point(10, 1), (1, 2))),
        (Kind(tuple, judging(pair), PAIR), ((1, 2),), ((-1, 2),)),
        (Kind(tuple, judging(truths), (bool,)), ((True,),), ((False,),)),
        (Kind(tuple, judging(several), (int,), many=True), ((1, 2), (1,)), ((),)),
        (Kind(frozenset, judging(texts), TEXTS), (frozenset({"a"}),), (frozenset(),)),
        (Kind(Checked, judging(checked)), (Checked(1),), (Checked(0),)),
    ],
    ids=str,
)
def test_an_honest_kind_has_no_problems(
    kind: FieldType[object, object], good: tuple[object, ...], wrong: tuple[object, ...]
) -> None:
    assert problems(kind, good=good, wrong=wrong) == ()


def rather(instead: object, when: Callable[[object], bool]) -> Judge:
    return lambda value: instead if when(value) else pair(value)


def loose(value: object) -> Accepted[object] | Rejected[object]:
    return Accepted(value) if type(value) is tuple else absence(value)


def numbers(value: object) -> Accepted[object] | Rejected[object]:
    """Forgets that ``True`` is no number."""
    if type(value) is not tuple or len(value) != 2:
        return absence(value)
    if not all(isinstance(one, int) for one in value):
        return absence(value)
    return Accepted(value) if value[0] >= 0 else Rejected(("negative",))


INSIDE = "good value 1: accepted with something else inside"


@pytest.mark.parametrize(
    ("judge", "found"),
    [
        (
            rather(Accepted((3, 4)), lambda v: repr(v) == "(1, 2)"),
            ("good value 1: changed",),
        ),
        (rather(Rejected(("no",)), lambda v: v == (1, 2)), ("good value 1: refused",)),
        (rather(absence(None), lambda v: v is MISSING), ("nothing given: IsMissing",)),
        (rather(absence(MISSING), lambda v: v is None), ("null: IsNull",)),
        (
            rather(absence(None), lambda v: type(v) is object),
            ("another type: WrongType",),
        ),
        (
            rather(Accepted((1, 1)), lambda v: v == (-1, 2)),
            ("wrong value 1: accepted",),
        ),
        (
            rather(Rejected(()), lambda v: v == (-1, 2)),
            ("wrong value 1: refused without a fault",),
        ),
        (
            rather(Rejected(([1],)), lambda v: v == (-1, 2)),
            ("wrong value 1: a fault that can change",),
        ),
        (loose, (INSIDE, "wrong value 1: accepted")),
        (numbers, (INSIDE,)),
    ],
)
def test_a_broken_rule_is_named(judge: Judge, found: tuple[str, ...]) -> None:
    kind = Kind(tuple, judging(judge), PAIR)
    said = problems(kind, good=((1, 2),), wrong=((-1, 2),))
    assert said == tuple(
        one if one.startswith(("good", "wrong")) else f"{one} is expected"
        for one in found
    )


def test_each_length_and_part_counts() -> None:
    def but(value: object) -> Judge:
        return rather(Accepted(value), lambda given: given == value)

    for one in ((1,), (1, 2, 2)):
        kind = Kind(tuple, judging(but(one)), PAIR)
        assert problems(kind, good=((1, 2),), wrong=((-1, 2),)) == (INSIDE,)


def test_the_first_part_counts_by_itself() -> None:
    judge = rather(Accepted(None), lambda given: repr(given) == "(True, 2)")
    kind = Kind(tuple, judging(judge), PAIR)
    assert problems(kind, good=((1, 2),), wrong=((-1, 2),)) == (INSIDE,)


def test_a_part_of_a_data_class_and_of_a_set_counts() -> None:
    def point(value: object) -> Accepted[object] | Rejected[object]:
        return Accepted(value) if type(value) is Point else absence(value)

    def words(value: object) -> Accepted[object] | Rejected[object]:
        return Accepted(value) if type(value) is frozenset else absence(value)

    said = problems(Kind(Point, judging(point)), good=(Point(1, 2),), wrong=(1,))
    assert said == (INSIDE,)
    kind = Kind(frozenset, judging(words), TEXTS)
    assert problems(kind, good=(frozenset({"a"}),), wrong=(1,)) == (INSIDE,)


def test_a_kind_that_no_record_takes_says_why() -> None:
    kind = Kind(list, judging(pair))
    assert problems(kind, good=([],), wrong=(1,)) == (
        "value: must have values that can't change",
    )


def test_examples_are_needed() -> None:
    said = problems(TextField(max_length=1), good=(), wrong=())
    assert said == ("no good value is shown", "no wrong value is shown")
    assert IsMissing() == IsMissing()
