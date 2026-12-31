"""Every small case of reading accepted values: a name, a class, a kind."""

from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from functools import partial
from itertools import product
from operator import le
from typing import ClassVar, final, override
from uuid import UUID

from apart import apart, gives, namesake, said, twice
from fixed import again, told_apart

from dotmac_core.fields import Accepted, FieldType, Rejected, WrongType
from dotmac_core.integer_field import IntegerField
from dotmac_core.values import Value, Values


class Text(str):
    __slots__ = ()


#: One value of each label; a name of its class is the answer for a value of it.
MADE: dict[str, object] = {
    "true": True,
    "int": 1,
    "text": "a",
    "own text": Text("a"),
    "decimal": Decimal(1),
    "moment": datetime(2026, 1, 1, tzinfo=UTC),
    "day": date(2026, 1, 1),
    "key": UUID(int=1),
    "tuple": (1,),
    "null": None,
}
CLASSES: dict[str, type[object]] = {
    "true": bool,
    "int": int,
    "text": str,
    "own text": Text,
    "decimal": Decimal,
    "moment": datetime,
    "day": date,
    "key": UUID,
}


def test_every_value_read_as_every_class() -> None:
    values = gives(
        Values, tuple(gives(Value, name, one, given=True) for name, one in MADE.items())
    )
    wrong = []
    for name, asked in product(MADE, CLASSES):
        answer = said(values.read, name, CLASSES[asked])
        fits = name == "null" or CLASSES.get(name) is CLASSES[asked]
        expected = (
            "made"
            if fits
            else f"TypeError: {name} is not of type {CLASSES[asked].__name__}"
        )
        if answer != expected:
            wrong.append((name, asked, answer))
        elif fits and gives(values.read, name, CLASSES[asked]) is not MADE[name]:
            wrong.append((name, asked, "another value"))
    for name, bare in product(MADE, (tuple, frozenset)):
        expected = f"TypeError: {bare.__name__} doesn't say what is inside: use read_by"
        if (answer := said(values.read, name, bare)) != expected:
            wrong.append((name, bare.__name__, answer))
    assert not wrong, wrong[:3]


def test_every_name_in_every_place() -> None:
    wrong = []
    for names in (("a", "b", "c"), ("c", "a", "b"), ("b", "c", "a")):
        held = {name: [name] for name in names}
        values = gives(
            Values, tuple(gives(Value, name, held[name], given=True) for name in names)
        )
        wrong += [(names, n) for n in "abc" if gives(values.of, n) is not held[n]]
        if said(values.of, "d") != "KeyError: 'd'":
            wrong.append((names, "d"))
    assert not wrong, wrong


@final
@dataclass(frozen=True, slots=True)
class Under(FieldType[int, WrongType]):
    """Whole numbers up to what the host says at the moment."""

    most: ClassVar[dict[str, int]] = {}
    name: str

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[WrongType]:
        most = Under.most[self.name]
        if type(value) is int and value <= most:
            return Accepted(value)
        return Rejected((WrongType(),))


@final
@dataclass(frozen=True, slots=True)
class Turns(FieldType[int, WrongType]):
    """Gives back another class than its own."""

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[WrongType]:
        return Accepted(True)  # noqa: FBT003  # a wrong class


def test_a_kind_judges_again_at_each_reading() -> None:
    seven = gives(
        Values, (gives(Value, "n", 7, given=True), gives(Value, "m", None, given=True))
    )
    five = gives(Values, (gives(Value, "n", 5, given=True),))
    first, second = Under("first"), Under("second")
    wrong = []
    for limits in (((9, 9)), (5, 9), (9, 5), (9, 9), (7, 6), (6, 7), (9, 9)):
        Under.most = {"first": limits[0], "second": limits[1]}
        for values, number, kind, most in (
            (seven, 7, first, limits[0]),
            (seven, 7, second, limits[1]),
            (five, 5, first, limits[0]),
            (five, 5, second, limits[1]),
        ):
            answer = said(values.read_by, "n", kind)
            expected = (
                "made"
                if gives(le, number, most)
                else "TypeError: n is refused by Under"
            )
            if answer != expected:
                wrong.append((limits, number, kind.name, answer))
            elif gives(le, number, most):
                read = gives(values.read_by, "n", kind)
                if apart(read) != apart(number):
                    wrong.append((limits, number, "another value", read))
        if gives(seven.read_by, "m", first) is not None:
            wrong.append((limits, "null"))
    Under.most = {}
    assert not wrong, wrong[:3]
    claim = said(seven.read_by, "n", Turns())
    assert claim == "TypeError: n is refused by Turns"


def test_values_differ_in_one_part() -> None:
    told_apart(
        *gives(
            twice,
            partial(Value, "a", "x", given=True),
            partial(Value, "ab", "x", given=True),
            partial(Value, "a", "y", given=True),
            partial(Value, "a", "x", given=False),
        )
    )
    first, second = (
        gives(Value, "a", "x", given=True),
        gives(Value, "ab", "x", given=True),
    )
    told_apart(
        *gives(
            twice,
            partial(Values, (first, second)),
            partial(Values, (first,)),
            partial(Values, (second, first)),
            partial(Values, (first, gives(Value, "ab", "y", given=True))),
        )
    )


def test_names_that_begin_alike_and_refusals_made_again() -> None:
    values = gives(
        Values, (gives(Value, "ab", 1, given=True), gives(Value, "a", "x", given=True))
    )
    wrong = []
    for name, held in (("a", "x"), ("ab", 1)):
        if apart(gives(values.of, name)) != apart(held):
            wrong.append((name, "of"))
    for name in ("", "abc", "b"):
        words = f"KeyError: '{name}'"
        again(words, partial(values.of, name), partial(values.of, "a"))
    again(
        "TypeError: a is not of type int",
        partial(values.read, "a", int),
        partial(values.read, "a", str),
    )
    again(
        "TypeError: tuple doesn't say what is inside: use read_by",
        partial(values.read, "a", tuple),
        partial(values.read, "a", str),
    )
    Under.most = {"n": 3}
    low = Under("n")
    Under.most["m"] = 9
    high = Under("m")
    seven = gives(Values, (gives(Value, "n", 7, given=True),))
    again(
        "TypeError: n is refused by Under",
        partial(seven.read_by, "n", low),
        partial(seven.read_by, "n", high),
    )
    Under.most = {}
    assert not wrong, wrong[:3]


def test_nothing_is_a_value_and_only_its_own_class_reads_it() -> None:
    held = (0, "", False, (), Decimal(0))
    values = gives(
        Values,
        tuple(gives(Value, f"v{at}", one, given=True) for at, one in enumerate(held)),
    )
    wrong = []
    for at, one in enumerate(held):
        if apart(gives(values.of, f"v{at}")) != apart(one):
            wrong.append(("of", one))
        if type(one) is not tuple:
            if apart(gives(values.read, f"v{at}", type(one))) != apart(one):
                wrong.append(("read", one))
            other = int if type(one) is bool else namesake(type(one))
            again(
                f"TypeError: v{at} is not of type {other.__name__}",
                partial(values.read, f"v{at}", other),
                partial(values.read, f"v{at}", type(one)),
            )
    zero = gives(values.read_by, "v0", gives(IntegerField))
    if apart(zero) != apart(0):
        wrong.append(("read_by", zero))
    again(
        "KeyError: 'V0'",
        partial(values.of, "V0"),
        partial(values.of, "v0"),
    )
    assert not wrong, wrong


def test_case_tells_names_apart() -> None:
    values = gives(
        Values, (gives(Value, "a", 1, given=True), gives(Value, "A", 2, given=True))
    )
    claim = apart(gives(values.of, "a"))
    assert claim == apart(1)
    claim_2 = apart(gives(values.of, "A"))
    assert claim_2 == apart(2)
    one = gives(Values, (gives(Value, "ab", 1, given=True),))
    for name in ("Ab", "AB", "aB"):
        again(f"KeyError: '{name}'", partial(one.of, name), partial(one.of, "ab"))


def test_a_kind_that_answers_another_class_is_refused() -> None:
    values = gives(Values, (gives(Value, "a", 1, given=True),))

    @dataclass(frozen=True)
    class Other(IntegerField):
        @override
        def validate(self, _value: object) -> Accepted[int]:
            return Accepted(namesake(int)(1))

    words = "TypeError: a is refused by Other"
    again(words, partial(values.read_by, "a", gives(Other)), partial(values.of, "a"))
