"""A kind proves itself; one that breaks a rule is told which."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from functools import cache
from operator import contains, eq
from typing import NamedTuple, Unpack, cast, override
from uuid import UUID

import pytest
from fixed import gives
from outside import Point, PointField

from dotmac_core.conformance import problems
from dotmac_core.date_field import DateField
from dotmac_core.fields import (
    MISSING,
    Accepted,
    FieldType,
    IsMissing,
    IsNull,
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

    @override
    @property
    def value_type(self) -> type[object]:
        return self.of

    @override
    @property
    def written_type(self) -> type[object]:
        if self.many:
            return self.of[(*self.brackets, ...)]
        return self.of[self.brackets] if self.brackets else self.of

    @override
    def validate(self, value: object) -> Accepted[object] | Rejected[object]:
        return self.judge.judge(value)


def judging(judge: Judge) -> type[object]:
    return type("Judge", (), {"judge": staticmethod(judge)})


def pair(value: object) -> Accepted[object] | Rejected[object]:
    if type(value) is not tuple or [type(one) for one in value] != [int, int]:
        return gives(absence, value)
    return gives(Accepted, value) if value[0] >= 0 else gives(Rejected, ("negative",))


def texts(value: object) -> Accepted[object] | Rejected[object]:
    if type(value) is not frozenset or any(type(one) is not str for one in value):
        return gives(absence, value)
    return gives(Accepted, value) if value else gives(Rejected, ("empty",))


PAIR = (int, int)


def truths(value: object) -> Accepted[object] | Rejected[object]:
    if type(value) is not tuple or [type(one) for one in value] != [bool]:
        return gives(absence, value)
    return gives(Accepted, value) if value[0] else gives(Rejected, ("no",))


TEXTS = (str,)


def several(value: object) -> Accepted[object] | Rejected[object]:
    if type(value) is not tuple or any(type(one) is not int for one in value):
        return gives(absence, value)
    return gives(Accepted, value) if value else gives(Rejected, ("empty",))


@dataclass(frozen=True)
class Checked:
    """Refuses a wrong part itself."""

    size: int

    def __post_init__(self) -> None:
        if type(self.size) is not int:
            raise TypeError


def checked(value: object) -> Accepted[object] | Rejected[object]:
    if type(value) is not Checked:
        return gives(absence, value)
    return gives(Accepted, value) if value.size else gives(Rejected, ("empty",))


@pytest.mark.parametrize(
    ("kind", "good", "wrong"),
    [
        pytest.param(
            lambda: gives(IntegerField, minimum=1), (1, 5), (0, "1"), id="integer"
        ),
        pytest.param(
            lambda: gives(TextField, max_length=3),
            ("a", "abc"),
            ("", "abcd", 5),
            id="text",
        ),
        pytest.param(
            lambda: gives(DateField, maximum=date(2026, 1, 1)),
            (date(2026, 1, 1),),
            (date.max,),
            id="date",
        ),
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
    kind = gives(kind) if callable(kind) else kind
    claim = gives(eq, gives(problems, kind, good=good, wrong=wrong), ())
    assert claim


def rather(instead: object, when: Callable[[object], bool]) -> Judge:
    return lambda value: instead if when(value) else pair(value)


def loose(value: object) -> Accepted[object] | Rejected[object]:
    return gives(Accepted, value) if type(value) is tuple else gives(absence, value)


INSIDE = "good value 1: accepted with something else inside"


@pytest.mark.parametrize(
    ("judge", "found"),
    [
        (
            lambda: rather(
                gives(Accepted, (3, 4)), lambda v: gives(repr, v) == "(1, 2)"
            ),
            ("good value 1: changed",),
        ),
        (
            lambda: rather(gives(Rejected, ("no",)), lambda v: v == (1, 2)),
            ("good value 1: refused",),
        ),
        (
            lambda: rather(gives(absence, None), lambda v: v is MISSING),
            ("nothing given: IsMissing",),
        ),
        (
            lambda: rather(gives(absence, MISSING), lambda v: v is None),
            ("null: IsNull",),
        ),
        (
            lambda: rather(gives(absence, None), lambda v: type(v) is object),
            ("object: WrongType",),
        ),
        (
            lambda: rather(gives(Accepted, (1, 1)), lambda v: v == (-1, 2)),
            ("wrong value 1: accepted",),
        ),
        (
            lambda: rather(gives(Rejected, ()), lambda v: v == (-1, 2)),
            ("wrong value 1: refused without a fault",),
        ),
        (
            lambda: rather(gives(Rejected, ([1],)), lambda v: v == (-1, 2)),
            ("wrong value 1: a fault that can change",),
        ),
        (
            lambda: rather(
                gives(Rejected, ()),
                lambda v: type(v) is tuple and object in [type(one) for one in v],
            ),
            ("good value 1: refused without a fault with something else inside",),
        ),
        (lambda: loose, (INSIDE, "wrong value 1: accepted")),
    ],
)
def test_a_broken_rule_is_named(judge: Judge, found: tuple[str, ...]) -> None:
    judge = gives(judge) if callable(judge) else judge
    kind = Kind(tuple, judging(judge), PAIR)
    said = gives(problems, kind, good=((1, 2),), wrong=((-1, 2),))
    claim = gives(
        eq,
        said,
        tuple(
            one if one.startswith(("good", "wrong")) else f"{one} is expected"
            for one in found
        ),
    )
    assert claim


def test_every_part_counts_by_itself() -> None:
    def but(place: int) -> Judge:
        def judge(value: object) -> Accepted[object] | Rejected[object]:
            if type(value) is tuple and len(value) == 2:
                rest = value[1 - place]
                return (
                    pair((rest, rest)) if type(rest) is int else gives(absence, value)
                )
            return pair(value)

        return judge

    for place in (0, 1):
        kind = Kind(tuple, judging(but(place)), PAIR)
        claim = gives(
            contains, gives(problems, kind, good=((1, 2),), wrong=((-1, -2),)), INSIDE
        )
        assert claim


def deep(value: object) -> Accepted[object] | Rejected[object]:
    """Looks one level deep only."""
    if type(value) is not tuple or [type(one) for one in value] != [tuple]:
        return gives(absence, value)
    return gives(Accepted, value) if value[0] else gives(Rejected, ("empty",))


def test_what_is_deep_inside_counts() -> None:
    @dataclass(frozen=True)
    class Nested(Kind):
        @override
        @property
        def written_type(self) -> type[object]:
            return tuple[tuple[int], ...]

    kind = Nested(tuple, judging(deep))
    claim = gives(eq, gives(problems, kind, good=(((1,),),), wrong=(((),),)), (INSIDE,))
    assert claim
    box = Nested(tuple, judging(deep))
    claim_2 = gives(
        eq, gives(problems, box, good=(((Point(1, 2),),),), wrong=(((),),)), (INSIDE,)
    )
    assert claim_2


def test_a_part_that_may_have_any_length_is_not_blamed() -> None:
    def rows(value: object) -> Accepted[object] | Rejected[object]:
        if type(value) is not tuple or not value:
            return gives(absence, value)
        fine = all(isinstance(several(one), Accepted) for one in value)
        return gives(Accepted, value) if fine else gives(absence, value)

    @dataclass(frozen=True)
    class Rows(Kind):
        @override
        @property
        def written_type(self) -> type[object]:
            return tuple[tuple[int, ...], ...]

    said = gives(
        problems, Rows(tuple, judging(rows)), good=(((1, 2), (3,)),), wrong=((),)
    )
    claim = gives(eq, said, ())
    assert claim

    @dataclass(frozen=True)
    class Line:
        numbers: tuple[int, ...]

    def line(value: object) -> Accepted[object] | Rejected[object]:
        if type(value) is not Line or isinstance(several(value.numbers), Rejected):
            return gives(absence, value)
        return gives(Accepted, value)

    good = (Line((1, 2)),)
    claim_2 = gives(
        eq, gives(problems, Kind(Line, judging(line)), good=good, wrong=(Line(()),)), ()
    )
    assert claim_2


def nested(said: object, judge: Judge, of: type[object] = tuple) -> Kind:
    @dataclass(frozen=True)
    class Nested(Kind):
        @override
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
            return gives(absence, value)
        fine = all(type(one) is str for one in value[1:])
        return gives(Accepted, value) if fine else gives(absence, value)

    older = tuple[int, Unpack[tuple[str, ...]]]  # noqa: UP044
    for said in (tuple[int, *tuple[str, ...]], older):
        kind = nested(said, tail)
        claim = gives(
            eq, gives(problems, kind, good=((1, "a"), (1,)), wrong=(("a",),)), ()
        )
        assert claim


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
            return gives(absence, value)
        one = value.rows is None or (rows_of(value.rows) and len(value.rows) == 1)
        two = value.more is None or (
            isinstance(several(value.more), Accepted) and len(value.more) in {2, 3}
        )
        three = value.sets is None or (
            type(value.sets) is frozenset
            and rows_of(tuple(value.sets))
            and all(len(one) == 2 for one in value.sets)
        )
        return (
            gives(Accepted, value) if one and two and three else gives(absence, value)
        )

    good = (Rows(((1, 2),)), Rows(None, (1, 2), frozenset({(1, 2)})))
    claim = gives(
        eq,
        gives(problems, Kind(Rows, judging(honest)), good=good, wrong=(Rows(()),)),
        (),
    )
    assert claim


def test_what_is_in_a_member_of_a_set_counts() -> None:
    def sets(value: object) -> Accepted[object] | Rejected[object]:
        if type(value) is not frozenset or any(type(one) is not tuple for one in value):
            return gives(absence, value)
        return gives(Accepted, value)

    kind = nested(frozenset[tuple[int]], sets, frozenset)
    claim = gives(
        eq, gives(problems, kind, good=(frozenset({(1,)}),), wrong=(1,)), (INSIDE,)
    )
    assert claim


def test_lengths_are_shown_by_the_author() -> None:
    any_length = Kind(tuple, judging(several), PAIR)
    claim = gives(eq, gives(problems, any_length, good=((1, 2),), wrong=((),)), ())
    assert claim
    said = gives(problems, any_length, good=((1, 2),), wrong=((1,), (1, 2, 3)))
    claim_2 = gives(eq, said, ("wrong value 1: accepted", "wrong value 2: accepted"))
    assert claim_2


def test_something_added_counts() -> None:
    """One good part must not carry an unknown one along."""

    def some_number(value: object) -> Accepted[object] | Rejected[object]:
        fine = type(value) is of and any(type(one) is int for one in value)
        return gives(Accepted, value) if fine else gives(absence, value)

    for of, said in ((tuple, tuple[int, ...]), (frozenset, frozenset[int])):
        kind = nested(said, some_number, of)
        claim = gives(
            eq, gives(problems, kind, good=(of([1]),), wrong=(of(),)), (INSIDE,)
        )
        assert claim


def test_an_empty_value_shows_what_is_let_in() -> None:
    def anything(value: object) -> Accepted[object] | Rejected[object]:
        return gives(Accepted, value) if type(value) is of else gives(absence, value)

    for of, said in ((tuple, tuple[int, ...]), (frozenset, frozenset[int])):
        kind = nested(said, anything, of)
        claim = gives(eq, gives(problems, kind, good=(of(),), wrong=(1,)), (INSIDE,))
        assert claim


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
        return gives(Accepted, value) if fine else gives(absence, value)

    kind = Kind(Tidied, judging(tidied))
    claim = gives(eq, gives(problems, kind, good=(Tidied(1),), wrong=(1,)), ())
    assert claim


def test_a_data_class_itself_may_be_inside() -> None:
    def classes(value: object) -> Accepted[object] | Rejected[object]:
        fine = type(value) is tuple and all(isinstance(one, type) for one in value)
        return gives(Accepted, value) if fine else gives(absence, value)

    kind = nested(tuple[type[object], ...], classes)
    claim = gives(eq, gives(problems, kind, good=((Checked,),), wrong=((1,),)), ())
    assert claim


def test_another_class_that_is_equal_is_a_change() -> None:
    def truth(value: object) -> Accepted[object] | Rejected[object]:
        return (
            gives(Accepted, value == 1) if type(value) is int else gives(absence, value)
        )

    said = gives(problems, Kind(int, judging(truth)), good=(1,), wrong=("1",))
    claim = gives(eq, said, ("good value 1: changed",))
    assert claim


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
        return gives(Accepted, value) if fine else gives(absence, value)

    kind = Kind(Named, judging(named))
    claim = gives(eq, gives(problems, kind, good=(Named("a", (1,)),), wrong=(1,)), ())
    assert claim


def test_a_part_that_is_copied_still_counts() -> None:
    def careless(value: object) -> Accepted[object] | Rejected[object]:
        return gives(Accepted, value) if type(value) is Named else gives(absence, value)

    kind = Kind(Named, judging(careless))
    claim = gives(
        eq, gives(problems, kind, good=(Named("a", (1,)),), wrong=(1,)), (INSIDE,)
    )
    assert claim


def test_another_class_inside_is_a_change() -> None:
    def truths_of(value: object) -> Accepted[object] | Rejected[object]:
        if isinstance(several(value), Rejected):
            return gives(absence, value)
        return gives(Accepted, tuple(one == 1 for one in value))

    kind = nested(tuple[int, ...], truths_of)
    said = gives(problems, kind, good=((1,),), wrong=(("1",),))
    claim = gives(eq, said, ("good value 1: changed",))
    assert claim


def test_a_change_is_seen_where_it_is() -> None:
    @dataclass(frozen=True)
    class Pair:
        first: object
        second: object

    good: object

    def giving(answer: object) -> list[str]:
        def judge(value: object) -> Accepted[object] | Rejected[object]:
            return gives(Accepted, answer) if value is good else gives(absence, value)

        of = type(good)
        said = {tuple: tuple[object, ...], frozenset: frozenset[object]}.get(of, of)
        return list(gives(problems, nested(said, judge, of), good=(good,), wrong=(1,)))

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
        return (
            gives(Accepted, (*value, MISSING))
            if isinstance(answer, Accepted)
            else answer
        )

    kind = nested(tuple[int, ...], adding)
    said = gives(problems, kind, good=((1,),), wrong=((),))
    claim = gives(eq, said, ("good value 1: changed",))
    assert claim


def test_none_in_a_set_does_not_hide_what_is_added() -> None:
    def with_none(value: object) -> Accepted[object] | Rejected[object]:
        fine = type(value) is frozenset and None in value
        return gives(Accepted, value) if fine else gives(absence, value)

    kind = nested(frozenset[None], with_none, frozenset)
    claim = gives(
        eq, gives(problems, kind, good=(frozenset({None}),), wrong=(1,)), (INSIDE,)
    )
    assert claim


def test_what_is_nothing_and_one_are_both_tried() -> None:
    def taking(other: Callable[[object], bool]) -> Kind:
        def judge(value: object) -> Accepted[object] | Rejected[object]:
            answer = gives(absence, value)
            fine = type(value) is Decimal or other(value)
            return (
                gives(Accepted, value)
                if fine and gives(eq, answer, wrong_type())
                else answer
            )

        return Kind(Decimal, judging(judge))

    for other, names in (
        (lambda value: value == 1, "bool int float"),
        (lambda value: not value, "bool int float str bytes tuple"),
    ):
        said = gives(problems, taking(other), good=(Decimal(5),), wrong=("1",))
        claim = gives(
            eq, said, tuple(f"{one}: WrongType is expected" for one in names.split())
        )
        assert claim


@cache
def wrong_type() -> Rejected[WrongType]:
    return gives(Rejected, (gives(WrongType),))


def test_a_good_value_cannot_change() -> None:
    good = (UUID(int=0, is_safe=[]),)
    said = gives(problems, gives(UuidField), good=good, wrong=("1",))
    claim = gives(eq, said, ("good value 1: can change",))
    assert claim


def test_a_value_may_be_nested_deeply() -> None:
    def deep_row(value: object) -> Accepted[object] | Rejected[object]:
        while type(value) is tuple and len(value) == 1:
            (value,) = value
        fine = type(value) is tuple and not value
        return gives(Accepted, nest(1200)) if fine else gives(absence, value)

    kind = nested(tuple[object, ...], deep_row)
    claim = gives(eq, gives(problems, kind, good=(DEEP,), wrong=((1,),)), ())
    assert claim


def test_a_value_unlike_itself_is_not_changed() -> None:
    def numbers(value: object) -> Accepted[object] | Rejected[object]:
        return gives(Accepted, value) if type(value) is float else gives(absence, value)

    kind = Kind(float, judging(numbers))
    claim = gives(eq, gives(problems, kind, good=(float("nan"), 1.5), wrong=("1",)), ())
    assert claim


def test_the_classes_that_python_mixes_up_are_tried() -> None:
    def careless(value: object) -> Accepted[object] | Rejected[object]:
        return (
            gives(Accepted, value)
            if isinstance(value, float | int)
            else gives(absence, value)
        )

    said = gives(problems, Kind(float, judging(careless)), good=(1.5,), wrong=("1",))
    claim = gives(
        eq,
        said,
        (
            "bool: WrongType is expected",
            "int: WrongType is expected",
        ),
    )
    assert claim


def test_a_part_of_a_data_class_and_of_a_set_counts() -> None:
    def point(value: object) -> Accepted[object] | Rejected[object]:
        return gives(Accepted, value) if type(value) is Point else gives(absence, value)

    def words(value: object) -> Accepted[object] | Rejected[object]:
        return (
            gives(Accepted, value)
            if type(value) is frozenset
            else gives(absence, value)
        )

    said = gives(problems, Kind(Point, judging(point)), good=(Point(1, 2),), wrong=(1,))
    claim = gives(eq, said, (INSIDE,))
    assert claim
    kind = Kind(frozenset, judging(words), TEXTS)
    claim_2 = gives(
        eq, gives(problems, kind, good=(frozenset({"a"}),), wrong=(1,)), (INSIDE,)
    )
    assert claim_2


def test_a_kind_that_no_record_takes_says_why() -> None:
    kind = Kind(list, judging(pair))
    claim = gives(
        eq,
        gives(problems, kind, good=([],), wrong=(1,)),
        ("value: must have values that can't change",),
    )
    assert claim


def test_a_text_field_with_equal_bounds_is_right() -> None:
    made = gives(TextField, min_length=3, max_length=3)
    assert isinstance(made, TextField)


def test_examples_are_needed() -> None:
    said = gives(problems, gives(TextField, max_length=1), good=(), wrong=())
    claim = gives(eq, said, ("no good value is shown", "no wrong value is shown"))
    assert claim
    claim_2 = gives(eq, gives(IsMissing), gives(IsMissing))
    assert claim_2


def _raises(*_: object) -> int:
    raise RuntimeError


def faults_of_their_own(
    *held: str, **answers: object
) -> Callable[[], tuple[object, ...]]:
    """Make faults of a tuple class that answers for itself as it is told."""
    of = type("Faults", (tuple,), {"__slots__": (), **answers})
    return lambda: cast("tuple[object, ...]", of(held))


class NamedFaults(NamedTuple):
    first: object


def inside_or_wrong(value: object) -> bool:
    if type(value) is not tuple or value == (1, 2):
        return False
    return value == (-1, 2) or object in [type(one) for one in value]


def both(said: str) -> tuple[str, str]:
    return (
        f"good value 1: {said} with something else inside",
        f"wrong value 1: {said}",
    )


NONE = both("refused without a fault")
OWN_CLASS = both("faults in a tuple class of their own: give a plain tuple")
CHANGEABLE = both("a fault that can change")


@pytest.mark.parametrize(
    ("faults", "found"),
    [
        (lambda: (), NONE),
        (lambda: ["no"], CHANGEABLE),
        (faults_of_their_own(), OWN_CLASS),
        (faults_of_their_own("no"), OWN_CLASS),
        (lambda: NamedFaults("no"), OWN_CLASS),
        (faults_of_their_own("no", __iter__=_raises), OWN_CLASS),
        (faults_of_their_own("no", __eq__=_raises), OWN_CLASS),
        (faults_of_their_own("no", __len__=_raises), OWN_CLASS),
        (faults_of_their_own("no", __len__=lambda _: 0), OWN_CLASS),
        (faults_of_their_own("no", __bool__=_raises), OWN_CLASS),
        (faults_of_their_own("no", __ne__=_raises), OWN_CLASS),
        (faults_of_their_own("no", __hash__=_raises), OWN_CLASS),
        (faults_of_their_own("no", __repr__=_raises), OWN_CLASS),
        (faults_of_their_own("no", __class__=property(_raises)), OWN_CLASS),
        (faults_of_their_own(__len__=lambda _: 1), OWN_CLASS),
    ],
    ids=[
        "empty",
        "list",
        "own, empty",
        "own",
        "named",
        "iter",
        "eq",
        "len",
        "says empty",
        "bool",
        "ne",
        "hash",
        "repr",
        "class",
        "says full",
    ],
)
def test_the_kit_says_what_the_faults_are(
    faults: Callable[[], object], found: tuple[str, ...]
) -> None:
    refusal = gives(Rejected, faults())
    kind = Kind(tuple, judging(rather(refusal, inside_or_wrong)), PAIR)
    said = gives(problems, kind, good=((1, 2),), wrong=((-1, 2),))
    claim = gives(eq, said, found)
    assert claim, said


@pytest.mark.parametrize(
    "answers",
    [{}, {"__eq__": _raises}, {"__iter__": _raises}, {"__len__": _raises}],
    ids=["plain", "eq", "iter", "len"],
)
def test_the_kit_never_falls_over_faults_given_for_everything(
    answers: dict[str, object],
) -> None:
    refusal = gives(Rejected, faults_of_their_own("no", **answers)())
    kind = Kind(tuple, judging(rather(refusal, lambda v: v != (1, 2))), PAIR)
    said = gives(problems, kind, good=((1, 2),), wrong=((-1, 2),))
    own = "faults in a tuple class of their own: give a plain tuple"
    for line in (f"nothing given: {own}", f"null: {own}", f"wrong value 1: {own}"):
        claim = gives(contains, said, line)
        assert claim, said


@dataclass(frozen=True)
class Unsteady(FieldType[tuple[object, ...], object]):
    """Takes a tuple of numbers; for what the label names, it does not answer."""

    fails_for: str

    @property
    @override
    def value_type(self) -> type[tuple[object, ...]]:
        return tuple

    @property
    @override
    def written_type(self) -> type[tuple[object, ...]]:
        return tuple[object, ...]

    @override
    def validate(
        self, value: object
    ) -> Accepted[tuple[object, ...]] | Rejected[object]:
        label = "good" if value == (1,) else "wrong" if value == (2,) else ""
        label = label or ("null" if value is None else "")
        label = label or ("foreign" if value == 0 and type(value) is int else "")
        label = label or ("inside" if type(value) is tuple and value != () else "")
        if label == self.fails_for:
            msg = "secret text"
            raise ValueError(msg)
        if label == self.fails_for.removeprefix("silent "):
            return cast("Rejected[object]", None)
        if value is MISSING:
            return Rejected((IsMissing(),))
        if value is None:
            return Rejected((IsNull(),))
        if value == (1,):
            return Accepted(cast("tuple[object, ...]", value))
        return Rejected((WrongType(),))


@pytest.mark.parametrize(
    ("label", "line"),
    [
        ("good", "good value 1: {}"),
        ("wrong", "wrong value 1: {}"),
        ("null", "null: {}"),
        ("foreign", "int: {}"),
        ("inside", "good value 1: {} with something else inside"),
    ],
)
def test_a_kind_that_does_not_answer_is_named(label: str, line: str) -> None:
    for fails_for, told in (
        (label, "raised ValueError"),
        (f"silent {label}", "gave no answer"),
    ):
        kind = Unsteady(fails_for)
        said = gives(problems, kind, good=((1,),), wrong=((2,),))
        claim = gives(eq, said, (line.format(told),))
        assert claim, said


def test_faults_that_are_no_group_are_no_answer() -> None:
    @dataclass(frozen=True)
    class Counting(FieldType[int, object]):
        """For a number above one it answers with a number as its faults."""

        @property
        @override
        def value_type(self) -> type[int]:
            return int

        @override
        def validate(self, value: object) -> Accepted[int] | Rejected[object]:
            if value is MISSING:
                return Rejected((IsMissing(),))
            if value is None:
                return Rejected((IsNull(),))
            if type(value) is not int:
                return Rejected((WrongType(),))
            if value > 1:
                return Rejected(cast("tuple[object]", 5))
            return Accepted(value)

    said = gives(problems, Counting(), good=(1,), wrong=(2,))
    claim = gives(eq, said, ("wrong value 1: gave no answer",))
    assert claim, said


@dataclass(frozen=True)
class Pair:
    first: object = 1
    second: object = 2


@dataclass(frozen=True)
class Choosy(FieldType[Pair, object]):
    """Raises for something else in the one place it is told."""

    place: str

    @property
    @override
    def value_type(self) -> type[Pair]:
        return Pair

    @override
    def validate(self, value: object) -> Accepted[Pair] | Rejected[object]:
        if value is MISSING:
            return Rejected((IsMissing(),))
        if value is None:
            return Rejected((IsNull(),))
        if type(value) is not Pair:
            return Rejected((WrongType(),))
        if type(getattr(value, self.place)) is not int:
            msg = "no number"
            raise KeyError(msg)
        if value != Pair():
            return Rejected((WrongType(),))
        return Accepted(value)


@pytest.mark.parametrize("place", ["first", "second"])
def test_a_kind_that_raises_for_one_place_is_named(place: str) -> None:
    said = gives(problems, Choosy(place), good=(Pair(),), wrong=(Pair(3),))
    line = "good value 1: raised KeyError with something else inside"
    claim = gives(eq, said, (line,))
    assert claim, said
