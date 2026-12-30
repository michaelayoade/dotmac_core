"""A kind proves itself; one that breaks a rule is told which."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Unpack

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
            ("object: WrongType",),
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


def test_every_part_counts_by_itself() -> None:
    def but(place: int) -> Judge:
        def judge(value: object) -> Accepted[object] | Rejected[object]:
            if type(value) is tuple and len(value) == 2:
                rest = value[1 - place]
                return pair((rest, rest)) if type(rest) is int else absence(value)
            return pair(value)

        return judge

    for place in (0, 1):
        kind = Kind(tuple, judging(but(place)), PAIR)
        assert INSIDE in problems(kind, good=((1, 2),), wrong=((-1, -2),))


def deep(value: object) -> Accepted[object] | Rejected[object]:
    """Looks one level deep only."""
    if type(value) is not tuple or [type(one) for one in value] != [tuple]:
        return absence(value)
    return Accepted(value) if value[0] else Rejected(("empty",))


def test_what_is_deep_inside_counts() -> None:
    @dataclass(frozen=True)
    class Nested(Kind):
        @property
        def written_type(self) -> type[object]:
            return tuple[tuple[int], ...]

    kind = Nested(tuple, judging(deep))
    assert problems(kind, good=(((1,),),), wrong=(((),),)) == (INSIDE,)
    box = Nested(tuple, judging(deep))
    assert problems(box, good=(((Point(1, 2),),),), wrong=(((),),)) == (INSIDE,)


def test_a_part_that_may_have_any_length_is_not_blamed() -> None:
    def rows(value: object) -> Accepted[object] | Rejected[object]:
        if type(value) is not tuple or not value:
            return absence(value)
        fine = all(isinstance(several(one), Accepted) for one in value)
        return Accepted(value) if fine else absence(value)

    @dataclass(frozen=True)
    class Rows(Kind):
        @property
        def written_type(self) -> type[object]:
            return tuple[tuple[int, ...], ...]

    said = problems(Rows(tuple, judging(rows)), good=(((1, 2), (3,)),), wrong=((),))
    assert said == ()

    @dataclass(frozen=True)
    class Line:
        numbers: tuple[int, ...]

    def line(value: object) -> Accepted[object] | Rejected[object]:
        if type(value) is not Line or isinstance(several(value.numbers), Rejected):
            return absence(value)
        return Accepted(value)

    good = (Line((1, 2)),)
    assert problems(Kind(Line, judging(line)), good=good, wrong=(Line(()),)) == ()


def nested(said: object, judge: Judge, of: type[object] = tuple) -> Kind:
    @dataclass(frozen=True)
    class Nested(Kind):
        @property
        def written_type(self) -> type[object]:
            return said

    return Nested(of, judging(judge))


def test_a_kind_of_the_empty_tuple_is_not_blamed() -> None:
    def empty(value: object) -> Accepted[object] | Rejected[object]:
        return Accepted(value) if value == () else absence(value)

    assert problems(nested(tuple[()], empty), good=((),), wrong=((1,),)) == ()

    def any_tuple(value: object) -> Accepted[object] | Rejected[object]:
        return Accepted(value) if type(value) is tuple else absence(value)

    said = problems(nested(tuple[()], any_tuple), good=((),), wrong=("1",))
    assert said == (INSIDE,)


def test_the_length_of_an_inner_tuple_counts() -> None:
    def rows(value: object) -> Accepted[object] | Rejected[object]:
        if type(value) is not tuple or not value:
            return absence(value)
        fine = all(isinstance(several(one), Accepted) for one in value)
        return Accepted(value) if fine else absence(value)

    for said in (tuple[tuple[int, int], ...], tuple[tuple[int, int]]):
        found = problems(nested(said, rows), good=(((1, 2),),), wrong=((),))
        assert found == (INSIDE,)


def test_each_inner_tuple_has_a_length_of_its_own() -> None:
    def rows(longest: tuple[int, int]) -> Judge:
        """Looks at the length of the rows that are told."""

        def judge(value: object) -> Accepted[object] | Rejected[object]:
            if type(value) is not tuple or len(value) != 2:
                return absence(value)
            for row, length in zip(value, longest, strict=True):
                if isinstance(several(row), Rejected) or len(row) > length:
                    return absence(value)
            return Accepted(value)

        return judge

    good = (((1,), (2,)),)
    any_row, one = tuple[int, ...], tuple[int]
    for said, longest, found in (
        (tuple[any_row, one], (9, 1), ()),
        (tuple[one, any_row], (1, 9), ()),
        (tuple[any_row, one], (9, 9), (INSIDE,)),
        (tuple[one, any_row], (9, 9), (INSIDE,)),
    ):
        kind = nested(said, rows(longest))
        assert problems(kind, good=good, wrong=((),)) == found
    kind = nested(tuple[one, ...], rows((1, 9)))
    assert problems(kind, good=good, wrong=((),)) == (INSIDE,)


@dataclass(frozen=True)
class Box:
    pair: tuple[int, int]


def test_the_types_of_a_data_class_are_known() -> None:
    def box(value: object) -> Accepted[object] | Rejected[object]:
        if type(value) is not Box or isinstance(several(value.pair), Rejected):
            return absence(value)
        return Accepted(value)

    said = problems(Kind(Box, judging(box)), good=(Box((1, 2)),), wrong=(Box(()),))
    assert said == (INSIDE,)


def test_a_tail_of_any_length_is_not_blamed() -> None:
    def tail(value: object) -> Accepted[object] | Rejected[object]:
        if type(value) is not tuple or not value or type(value[0]) is not int:
            return absence(value)
        fine = all(type(one) is str for one in value[1:])
        return Accepted(value) if fine else absence(value)

    older = tuple[int, Unpack[tuple[str, ...]]]  # noqa: UP044
    for said in (tuple[int, *tuple[str, ...]], older):
        kind = nested(said, tail)
        assert problems(kind, good=((1, "a"), (1,)), wrong=(("a",),)) == ()


def rows_of(value: object) -> bool:
    return type(value) is tuple and all(
        isinstance(several(one), Accepted) for one in value
    )


@dataclass(frozen=True)
class Rows:
    rows: tuple[tuple[int, ...]] | None
    more: tuple[int, int] | tuple[int, int, int] | None = None
    sets: frozenset[tuple[int, int]] | None = None


def test_a_part_that_may_be_null_is_judged_by_its_type() -> None:
    def honest(value: object) -> Accepted[object] | Rejected[object]:
        if type(value) is not Rows:
            return absence(value)
        one = value.rows is None or (rows_of(value.rows) and len(value.rows) == 1)
        two = value.more is None or (
            isinstance(several(value.more), Accepted) and len(value.more) in {2, 3}
        )
        three = value.sets is None or (
            type(value.sets) is frozenset
            and rows_of(tuple(value.sets))
            and all(len(one) == 2 for one in value.sets)
        )
        return Accepted(value) if one and two and three else absence(value)

    def careless(value: object) -> Accepted[object] | Rejected[object]:
        fine = type(value) is Rows and value.more is value.sets is None
        fine = fine and (value.rows is None or rows_of(value.rows))
        return Accepted(value) if fine else absence(value)

    good = (Rows(((1, 2),)), Rows(None, (1, 2), frozenset({(1, 2)})))
    wrong = (Rows(()),)
    assert problems(Kind(Rows, judging(honest)), good=good, wrong=wrong) == ()
    said = problems(Kind(Rows, judging(careless)), good=good[:1], wrong=(1,))
    assert said == (INSIDE,)


def test_a_fixed_part_that_is_unpacked_has_its_length() -> None:
    fixed = tuple[int, *tuple[int, *tuple[int]]]
    good = ((1, 2, 3),)
    assert problems(nested(fixed, several), good=good, wrong=((),)) == (INSIDE,)

    def three(value: object) -> Accepted[object] | Rejected[object]:
        fine = isinstance(several(value), Accepted) and len(value) == 3
        return Accepted(value) if fine else absence(value)

    assert problems(nested(fixed, three), good=good, wrong=((),)) == ()


def test_an_empty_set_shows_it_too() -> None:
    def any_set(value: object) -> Accepted[object] | Rejected[object]:
        return Accepted(value) if type(value) is frozenset else absence(value)

    kind = nested(frozenset[int], any_set, frozenset)
    assert problems(kind, good=(frozenset(),), wrong=(1,)) == (INSIDE,)


def test_what_is_in_a_member_of_a_set_counts() -> None:
    def sets(value: object) -> Accepted[object] | Rejected[object]:
        if type(value) is not frozenset or any(type(one) is not tuple for one in value):
            return absence(value)
        return Accepted(value)

    def lengths(value: object) -> Accepted[object] | Rejected[object]:
        if type(value) is not frozenset:
            return absence(value)
        fine = all(isinstance(several(one), Accepted) for one in value)
        return Accepted(value) if fine else absence(value)

    long = nested(frozenset[tuple[int]], lengths, frozenset)
    assert problems(long, good=(frozenset({(1,)}),), wrong=(1,)) == (INSIDE,)
    kind = nested(frozenset[tuple[int]], sets, frozenset)
    assert problems(kind, good=(frozenset({(1,)}),), wrong=(1,)) == (INSIDE,)


def test_a_value_unlike_itself_is_not_changed() -> None:
    def numbers(value: object) -> Accepted[object] | Rejected[object]:
        return Accepted(value) if type(value) is float else absence(value)

    kind = Kind(float, judging(numbers))
    assert problems(kind, good=(float("nan"), 1.5), wrong=("1",)) == ()


def test_the_classes_that_python_mixes_up_are_tried() -> None:
    def careless(value: object) -> Accepted[object] | Rejected[object]:
        return Accepted(value) if isinstance(value, float | int) else absence(value)

    said = problems(Kind(float, judging(careless)), good=(1.5,), wrong=("1",))
    assert said == (
        "bool: WrongType is expected",
        "int: WrongType is expected",
    )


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
