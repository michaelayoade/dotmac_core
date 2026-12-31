"""A kind proves itself; one that breaks a rule is told which."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Unpack
from uuid import UUID

import pytest
from fixed import tried
from outside import Point, PointField

from dotmac_core.conformance import problems
from dotmac_core.date_field import DateField
from dotmac_core.fields import (
    MISSING,
    Accepted,
    FieldType,
    IsMissing,
    Rejected,
    WrongType,
    absence,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.text_field import TextField
from dotmac_core.uuid_field import UuidField


def nest(depth: int) -> tuple[object, ...]:
    value: tuple[object, ...] = ()
    for _ in range(depth):
        value = (value,)
    return value


DEEP = nest(1200)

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
        (IntegerField(minimum=1), (1, 5), (0, "1")),
        (TextField(max_length=3), ("a", "abc"), ("", "abcd", 5)),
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


@dataclass(frozen=True)
class Box:
    pair: tuple[int, int]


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

    good = (Rows(((1, 2),)), Rows(None, (1, 2), frozenset({(1, 2)})))
    assert problems(Kind(Rows, judging(honest)), good=good, wrong=(Rows(()),)) == ()


def test_what_is_in_a_member_of_a_set_counts() -> None:
    def sets(value: object) -> Accepted[object] | Rejected[object]:
        if type(value) is not frozenset or any(type(one) is not tuple for one in value):
            return absence(value)
        return Accepted(value)

    kind = nested(frozenset[tuple[int]], sets, frozenset)
    assert problems(kind, good=(frozenset({(1,)}),), wrong=(1,)) == (INSIDE,)


def test_lengths_are_shown_by_the_author() -> None:
    any_length = Kind(tuple, judging(several), PAIR)
    assert problems(any_length, good=((1, 2),), wrong=((),)) == ()
    said = problems(any_length, good=((1, 2),), wrong=((1,), (1, 2, 3)))
    assert said == ("wrong value 1: accepted", "wrong value 2: accepted")


def test_something_added_counts() -> None:
    """One good part must not carry an unknown one along."""

    def some_number(value: object) -> Accepted[object] | Rejected[object]:
        fine = type(value) is of and any(type(one) is int for one in value)
        return Accepted(value) if fine else absence(value)

    for of, said in ((tuple, tuple[int, ...]), (frozenset, frozenset[int])):
        kind = nested(said, some_number, of)
        assert problems(kind, good=(of([1]),), wrong=(of(),)) == (INSIDE,)


def test_an_empty_value_shows_what_is_let_in() -> None:
    def anything(value: object) -> Accepted[object] | Rejected[object]:
        return Accepted(value) if type(value) is of else absence(value)

    for of, said in ((tuple, tuple[int, ...]), (frozenset, frozenset[int])):
        kind = nested(said, anything, of)
        assert problems(kind, good=(of(),), wrong=(1,)) == (INSIDE,)


@dataclass(frozen=True)
class Tidied:
    """Makes something good of what is wrong."""

    size: object

    def __post_init__(self) -> None:
        if type(self.size) is not int:
            object.__setattr__(self, "size", 0)


def test_a_class_that_tidies_its_parts_is_not_blamed() -> None:
    def tidied(value: object) -> Accepted[object] | Rejected[object]:
        fine = type(value) is Tidied and type(value.size) is int
        return Accepted(value) if fine else absence(value)

    kind = Kind(Tidied, judging(tidied))
    assert problems(kind, good=(Tidied(1),), wrong=(1,)) == ()


def test_a_data_class_itself_may_be_inside() -> None:
    def classes(value: object) -> Accepted[object] | Rejected[object]:
        fine = type(value) is tuple and all(isinstance(one, type) for one in value)
        return Accepted(value) if fine else absence(value)

    kind = nested(tuple[type[object], ...], classes)
    assert problems(kind, good=((Checked,),), wrong=((1,),)) == ()


def test_another_class_that_is_equal_is_a_change() -> None:
    def truth(value: object) -> Accepted[object] | Rejected[object]:
        return Accepted(value == 1) if type(value) is int else absence(value)

    said = problems(Kind(int, judging(truth)), good=(1,), wrong=("1",))
    assert said == ("good value 1: changed",)


@dataclass(frozen=True)
class Named:
    """Looks at its part before anything else does."""

    text: str
    more: tuple[int, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "text", self.text.strip())
        object.__setattr__(self, "more", tuple(self.more))


def test_a_class_that_cannot_be_made_with_it_is_not_blamed() -> None:
    def named(value: object) -> Accepted[object] | Rejected[object]:
        fine = type(value) is Named and all(type(one) is int for one in value.more)
        return Accepted(value) if fine else absence(value)

    kind = Kind(Named, judging(named))
    assert problems(kind, good=(Named("a", (1,)),), wrong=(1,)) == ()


def test_a_part_that_is_copied_still_counts() -> None:
    def careless(value: object) -> Accepted[object] | Rejected[object]:
        return Accepted(value) if type(value) is Named else absence(value)

    kind = Kind(Named, judging(careless))
    assert problems(kind, good=(Named("a", (1,)),), wrong=(1,)) == (INSIDE,)


def test_another_class_inside_is_a_change() -> None:
    def truths_of(value: object) -> Accepted[object] | Rejected[object]:
        if isinstance(several(value), Rejected):
            return absence(value)
        return Accepted(tuple(one == 1 for one in value))

    kind = nested(tuple[int, ...], truths_of)
    said = problems(kind, good=((1,),), wrong=(("1",),))
    assert said == ("good value 1: changed",)


def test_a_change_is_seen_where_it_is() -> None:
    @dataclass(frozen=True)
    class Pair:
        first: object
        second: object

    good: object

    def giving(answer: object) -> list[str]:
        def judge(value: object) -> Accepted[object] | Rejected[object]:
            return Accepted(answer) if value is good else absence(value)

        of = type(good)
        said = {tuple: tuple[object, ...], frozenset: frozenset[object]}.get(of, of)
        return list(problems(nested(said, judge, of), good=(good,), wrong=(1,)))

    changed = ["good value 1: changed"]
    good = 5
    assert giving(6) == changed
    good = (1, True)
    assert giving((True, 1)) == changed
    assert giving((1,)) == giving((1, True, None)) == giving((1, False)) == changed
    one, yes = good
    assert giving((one, yes)) == []
    good = frozenset({1, "a"})
    assert giving(frozenset({True, "a"})) == changed
    assert giving(frozenset({1})) == giving(frozenset({1, "a", "b"})) == changed
    assert giving(frozenset({"a", 1})) == []
    good = Pair(one, second=yes)
    assert giving(Pair(first=yes, second=yes)) == giving(Pair(one, one)) == changed
    assert giving(Pair(one, second=yes)) == []


def test_a_part_that_stands_for_nothing_is_a_change_too() -> None:
    def adding(value: object) -> Accepted[object] | Rejected[object]:
        answer = several(value)
        return Accepted((*value, MISSING)) if isinstance(answer, Accepted) else answer

    kind = nested(tuple[int, ...], adding)
    said = problems(kind, good=((1,),), wrong=((),))
    assert said == ("good value 1: changed",)


def test_none_in_a_set_does_not_hide_what_is_added() -> None:
    def with_none(value: object) -> Accepted[object] | Rejected[object]:
        fine = type(value) is frozenset and None in value
        return Accepted(value) if fine else absence(value)

    kind = nested(frozenset[None], with_none, frozenset)
    assert problems(kind, good=(frozenset({None}),), wrong=(1,)) == (INSIDE,)


def test_what_is_nothing_and_one_are_both_tried() -> None:
    def taking(other: Callable[[object], bool]) -> Kind:
        def judge(value: object) -> Accepted[object] | Rejected[object]:
            answer = absence(value)
            fine = type(value) is Decimal or other(value)
            return Accepted(value) if fine and answer == WRONG else answer

        return Kind(Decimal, judging(judge))

    for other, names in (
        (lambda value: value == 1, "bool int float"),
        (lambda value: not value, "bool int float str bytes tuple"),
    ):
        said = problems(taking(other), good=(Decimal(5),), wrong=("1",))
        assert said == tuple(f"{one}: WrongType is expected" for one in names.split())


WRONG = Rejected((WrongType(),))


def test_a_good_value_cannot_change() -> None:
    good = (UUID(int=0, is_safe=[]),)
    said = problems(UuidField(), good=good, wrong=("1",))
    assert said == ("good value 1: can change",)


def test_a_value_may_be_nested_deeply() -> None:
    def deep_row(value: object) -> Accepted[object] | Rejected[object]:
        while type(value) is tuple and len(value) == 1:
            (value,) = value
        fine = type(value) is tuple and not value
        return Accepted(nest(1200)) if fine else absence(value)

    kind = nested(tuple[object, ...], deep_row)
    assert problems(kind, good=(DEEP,), wrong=((1,),)) == ()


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


def test_a_text_field_with_equal_bounds_is_right() -> None:
    made = tried(TextField, min_length=3, max_length=3)
    assert isinstance(made, TextField)


def test_examples_are_needed() -> None:
    said = problems(TextField(max_length=1), good=(), wrong=())
    assert said == ("no good value is shown", "no wrong value is shown")
    assert IsMissing() == IsMissing()
