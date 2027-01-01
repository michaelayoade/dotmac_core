"""Every small case of "the same": what a value or a written type is built from.

A case is built from a description, and two cases are the same exactly if their
descriptions are equal. The descriptions are plain tuples of labels.
"""

import signal
from collections.abc import Callable, Iterator
from dataclasses import InitVar, dataclass, field
from datetime import timedelta, timezone
from decimal import Decimal
from enum import Enum, StrEnum
from itertools import permutations, product
from types import FrameType
from typing import Annotated, Any, Literal, Union, override
from uuid import UUID, SafeUUID

import pytest
from apart import authored, gives, namesake

#: The two large worlds ask once; the others ask a refusal twice.
from fixed import gives as once

from dotmac_core.same import is_data, is_same, is_same_type


class _Every(type):
    def __eq__(cls, other: object) -> bool:
        return True

    def __hash__(cls) -> int:
        return 0


def _author() -> type[object]:
    class Same(metaclass=_Every):
        pass

    return Same


#: Two authors' classes, alike in name and equal for Python.
First, Second = _author(), _author()


@dataclass(frozen=True)
class Three:
    one: object
    two: object
    three: object
    #: Carried like the others, so it counts although the class doesn't compare it.
    unseen: object = field(default=None, compare=False)


@dataclass
class Changing:
    one: object
    two: object
    three: object


#: A label, and how to make its value anew. No two labels are the same value.
ATOMS: dict[str, Callable[[], object]] = {
    "1": lambda: int("1"),
    "True": lambda: True,
    "1.0 float": lambda: float("1"),
    "Decimal 1.0": lambda: Decimal("1.0"),
    "Decimal 1.00": lambda: Decimal("1.00"),
    "0.0": lambda: float("0"),
    "-0.0": lambda: float("-0"),
    "a": lambda: "a",
    "None": lambda: None,
    "First": lambda: First,
    "Second": lambda: Second,
}
PARTS = ("1", "True", "a")
CLASSES: dict[str, type[object]] = {
    "int": int,
    "str": str,
    "bytes": bytes,
    "First": First,
    "Second": Second,
}


def value(spec: tuple[str, ...]) -> object:
    form, *parts = spec
    if form == "atom":
        return ATOMS[parts[0]]()
    made = [ATOMS[one]() for one in parts]
    if form == "tuple":
        return tuple(made)
    if form == "set":
        return frozenset(made)
    if form == "shared":  # one object where one label stands twice
        inner = {one: (ATOMS[one](),) for one in parts}
        return tuple(inner[one] for one in parts)
    if form == "data":
        return Three(*made, unseen=int("7"))
    return (Three(frozenset(made[:2]), made[2], None),)


def descriptions() -> list[tuple[str, ...]]:
    found: list[tuple[str, ...]] = [("atom", one) for one in ATOMS]
    for form in ("tuple", "data", "deep", "shared"):
        found += [(form, *parts) for parts in product(PARTS, repeat=3)]
    found += [("tuple", "1", "1"), ("tuple", "a")]
    found += [("set", "a", "Decimal 1.0"), ("set", "a", "Decimal 1.00")]
    found += [("set", "1", "a"), ("set", "True", "a"), ("set", "a"), ("set", "1")]
    # A set of 1 and True holds only one of them, and which is Python's choice:
    # no description puts both into one set.
    return [
        one
        for one in found
        if not (one[0] == "deep" and {"1", "True"} <= set(one[1:3]))
    ]


def meaning(spec: tuple[str, ...]) -> object:
    form, *parts = spec
    if form == "set":
        return form, frozenset(parts)
    if form == "deep":  # the first two parts are a set, in no order
        return form, frozenset(parts[:2]), parts[2]
    return spec


def test_every_pair_of_values() -> None:
    specs = descriptions()
    made = [(value(one), value(one), meaning(one)) for one in specs]
    wrong = []
    compared = 0
    for at, (one, _, said) in enumerate(made):
        for to, (_, other, too) in enumerate(made):
            answer = once(is_same, one, other)
            compared += 1
            if answer is not (said == too):
                wrong.append((specs[at], specs[to], answer))
    assert compared == 121 * 121
    assert not wrong, wrong[:3]


@pytest.mark.usefixtures("time_limit")
def test_a_value_that_holds_itself_and_one_that_changes() -> None:
    wrong = []
    for at, label in product(range(3), ("True", "a", "1")):
        one, other = Changing(1, 1, 1), Changing(1, 1, 1)
        for whole in (one, other):
            whole.one = whole.two = whole.three = whole
            setattr(whole, ("one", "two", "three")[(at + 1) % 3], 1)
        name = ("one", "two", "three")[at]
        setattr(one, name, ATOMS["1"]())
        setattr(other, name, ATOMS["1"]())
        answers = [gives(is_same, one, other)]
        setattr(other, name, ATOMS[label]())
        answers.append(gives(is_same, one, other))
        setattr(other, name, ATOMS["1"]())
        answers.append(gives(is_same, one, other))
        right = [True, label == "1", True]
        if [a is r for a, r in zip(answers, right, strict=True)] != [True] * 3:
            wrong.append((at, label, answers))
    assert not wrong, wrong


def written(spec: tuple[str, ...]) -> object:
    form, *parts = spec
    made: list[Any] = [CLASSES.get(one, one) for one in parts]
    if form == "class":
        return made[0]
    if form == "tuple":
        return tuple[*made]
    if form == "list":  # the arguments of a function type stand in a list
        return Callable[made, int]
    if form == "or":
        return made[0] | made[1] | made[2]
    if form == "Union":
        return Union[tuple(made)]  # noqa: UP007  # both ways of writing it
    return Literal[tuple({"1": 1, "True": True, "a": "a"}[one] for one in parts)]


def sense(spec: tuple[str, ...]) -> object:
    form, *parts = spec
    if form in ("or", "Union"):
        said = frozenset(parts)
        return ("class", *said) if len(said) == 1 else ("union", said)
    if form == "Literal":
        return form, frozenset(parts)
    return spec


def types() -> list[tuple[str, ...]]:
    names = ("int", "str", "bytes")
    found = [("class", one) for one in CLASSES]
    for form in ("tuple", "list"):
        found += [(form, *parts) for parts in product(names, repeat=3)]
        found += [(form, "int", "str"), (form, "int")]
    for form in ("or", "Union"):
        found += [(form, *parts) for parts in permutations(names)]
        found += [(form, "int", "int", "str"), (form, "str", "str", "str")]
    for place in range(3):
        for one in ("First", "Second"):
            parts = ["int", "int", "int"]
            parts[place] = one
            found.append(("tuple", *parts))
    found += [("Literal", one) for one in PARTS]
    found += [("Literal", "1", "a"), ("Literal", "a", "1"), ("Literal", "True", "a")]
    return found


def test_an_answer_is_the_same_each_time() -> None:
    wrong = []
    for one, other, same in (
        ((1,), (True,), False),
        ((1,), (1,), True),
        (Decimal("1.0"), Decimal("1.00"), False),
    ):
        answers = [gives(is_same, one, other) for _ in range(3)]
        if any(answer is not same for answer in answers):
            wrong.append((one, other, answers))
    for one, other, same in ((int, str, False), (tuple[int], tuple[int], True)):
        answers = [gives(is_same_type, one, other) for _ in range(3)]
        if any(answer is not same for answer in answers):
            wrong.append((one, other, answers))
    assert not wrong, wrong


def test_every_pair_of_written_types() -> None:
    specs = types()
    made = [(written(one), written(one), sense(one)) for one in specs]
    wrong = []
    for at, (one, _, said) in enumerate(made):
        for to, (_, other, too) in enumerate(made):
            answer = once(is_same_type, one, other)
            if answer is not (said == too):
                wrong.append((specs[at], specs[to], answer))
    assert not wrong, wrong[:3]


def test_texts_that_begin_alike_are_not_the_same() -> None:
    wrong = []
    for short, long in (
        ("point", "points"),
        ("crm.point", "crm.points"),
        ("point", "Point"),
        ("", "a"),
    ):
        for one, other in permutations((short, long)):
            for first, second in (
                (one, other),
                ((one,), (other,)),
                (frozenset({one}), frozenset({other})),
                (Three(one, 1, 1), Three(other, 1, 1)),
            ):
                if gives(is_same, first, second) is not False:
                    wrong.append((first, second))
            if gives(is_same_type, Literal[one], Literal[other]) is not False:
                wrong.append(("written", one, other))
    assert not wrong, wrong[:3]


def test_sets_and_parts_with_names_that_begin_alike() -> None:
    names = ("point", "points", "Point", "crm.point", "crm.points")
    wrong = []
    for order in permutations(names):
        for first, second in (
            (frozenset(names), frozenset(order)),
            ((frozenset(order),), (frozenset(names),)),
        ):
            if gives(is_same, first, second) is not True:
                wrong.append((first, second))
    for one, other in permutations(names, 2):
        if gives(is_same, frozenset(names), frozenset(names) - {one} | {other.upper()}):
            wrong.append(("set", one, other))

    assert not wrong, wrong[:3]


@dataclass(frozen=True)
class Named:
    point: int = 1
    points: int = 1
    Point: int = 1


def test_parts_and_classes_with_names_that_begin_alike() -> None:
    wrong: list[object] = []
    if gives(is_same, Named(), Named()) is not True:
        wrong.append("the same parts")
    wrong += [
        ("part", other)
        for other in (Named(point=2), Named(points=2), Named(Point=2))
        if gives(is_same, Named(), other) or gives(is_same, other, Named())
    ]
    wrong += [
        ("class", one)
        for one, other in ((1, namesake(int)(1)), ("a", namesake(str)("a")))
        if gives(is_same, one, other) or gives(is_same, other, one)
    ]
    assert not wrong, wrong[:3]


#: A flag that Python takes for one.
YES = True


def _equal_data(name: str) -> type[object]:
    @dataclass(frozen=True)
    class Look:
        part: object

    Look.__name__ = name
    return Look


def test_data_of_an_author_named_like_a_group_or_a_number() -> None:
    wrong = []
    for name in ("tuple", "frozenset", "list", "Decimal"):
        look = _equal_data(name)
        for other, same in ((look(1), True), (look(2), False), (look(YES), False)):
            if gives(is_same, look(1), other) is not same:
                wrong.append((name, other))
    assert not wrong, wrong


@dataclass(frozen=True)
class Carrier:
    """Carries in every way: parts, an underscore part, and what is put beside them."""

    one: object = 1
    _part: object = field(default=1, compare=False)
    beside: InitVar[object] = None

    def __post_init__(self, beside: object) -> None:
        if beside is not None:
            object.__setattr__(self, "extra", beside)


class Holds:
    __slots__ = ("held",)


@dataclass(frozen=True)
class Slotted(Holds):
    one: object = 1
    beside: InitVar[object] = None

    def __post_init__(self, beside: object) -> None:
        if beside is not None:
            object.__setattr__(self, "held", beside)


class Mixed:
    pass


def uuid(safe: SafeUUID) -> UUID:
    return UUID(int=1, is_safe=safe)


class OwnUuid(UUID):
    pass


@dataclass
class Left:
    one: int = field(default=1, init=False)

    @classmethod
    def with_part(cls, part: int) -> "Left":
        made = cls()
        made.one = part
        return made


#: Two values that differ in exactly one thing that they carry.
UNLIKE: dict[str, Callable[[], tuple[object, object]]] = {
    "part": lambda: (Carrier(1), Carrier(2)),
    "underscore part": lambda: (Carrier(_part=1), Carrier(_part=2)),
    "form of a part": lambda: (Carrier(_part=1), Carrier(_part=True)),
    "only one has more": lambda: (Carrier(), Carrier(beside=1)),
    "what is beside": lambda: (Carrier(beside=1), Carrier(beside=2)),
    "what a slot holds": lambda: (Slotted(beside=1), Slotted(beside=2)),
    "only one slot filled": lambda: (Slotted(), Slotted(beside=1)),
    "is_safe": lambda: (uuid(SafeUUID.safe), uuid(SafeUUID.unknown)),
    "is_safe of a UUID class of one's own": lambda: (
        OwnUuid(int=1, is_safe=SafeUUID.safe),
        OwnUuid(int=1, is_safe=SafeUUID.unsafe),
    ),
    "a part set on one and left to the class on the other": lambda: (
        Left(),
        Left.with_part(2),
    ),
    "is_safe inside": lambda: (
        Carrier((uuid(SafeUUID.safe),)),
        Carrier((uuid(SafeUUID.unsafe),)),
    ),
}


@pytest.mark.parametrize("case", UNLIKE)
def test_two_values_that_differ_in_one_carried_thing_are_not_the_same(
    case: str,
) -> None:
    one, other = UNLIKE[case]()
    for first, second in ((one, other), (other, one)):
        claim = gives(is_same, first, second)
        assert claim is False, (first, second)
    for place in (0, 1):
        claim = gives(is_same, UNLIKE[case]()[place], UNLIKE[case]()[place])
        assert claim is True, place


@dataclass
class Pair:
    one: int = 1


class Paired(Pair, Enum):
    ONE = 1
    TWO = 2


def test_two_choices_of_a_data_class_stay_apart() -> None:
    claim = gives(is_same, Paired.ONE, Paired.TWO)
    assert claim is False


def test_written_types_of_classes_that_only_have_the_name() -> None:
    wrong: list[object] = []
    every = {"__eq__": lambda _self, _other: True, "__hash__": lambda _self: 0}
    one, other = authored("Same", **every), authored("Same", **every)
    if gives(is_same_type, one(), other()):
        wrong.append("two classes named alike")
    for name in ("Union", "UnionType", "Literal", "_SpecialForm"):
        look = authored(name)
        first = authored("Alias", __origin__=look, __args__=(int, str))
        second = authored("Alias", __origin__=look, __args__=(str, int))
        if gives(is_same_type, first(), second()):
            wrong.append((name, "in any order"))
    number = authored("int", int, __repr__=lambda _self: "other")
    if gives(is_same, number(1), number(1)) is not True:
        wrong.append("an author's number is itself")
    plain = authored("int", int)
    loud = authored("int", int, __repr__=lambda self: str(id(self)))
    if gives(is_same, loud(1), loud(1)):
        wrong.append("what it shows counts for another class")
    if gives(is_same, plain(1), plain(1)) is not True:
        wrong.append("equal and shown alike")
    zero = authored("Zero", __origin__=0, __args__=(int,), **every)
    if gives(is_same_type, zero(), zero()) is not True:
        wrong.append("an origin of zero is said")
    assert not wrong, wrong


def test_classes_named_like_a_decimal_or_a_list_and_an_origin_of_zero() -> None:
    wrong: list[object] = []
    shown = authored("Decimal", int, __repr__=lambda _self: "x")
    if gives(is_same, shown(1), shown(2)):
        wrong.append("shown alike is not equal")
    every = {"__eq__": lambda _self, _other: True, "__hash__": lambda _self: 0}
    listed = authored("list", **every)
    if gives(is_same_type, listed(), listed()) is not True:
        wrong.append("a class named list is compared as it says")
    zero = authored("Zero", __origin__=0, **every)
    one, other = zero(), zero()
    vars(one)["__args__"], vars(other)["__args__"] = (int,), (str,)
    if gives(is_same_type, one, other):
        wrong.append("an origin of zero has parts")
    assert not wrong, wrong


class Secret(StrEnum):
    """An author's texts that don't show themselves."""

    LOW = "key"
    HIGH = "KEY"

    @override
    def __repr__(self) -> str:
        return "Secret(***)"


def test_what_differs_in_case_alone_differs() -> None:
    hour = timedelta(hours=1)
    claim = gives(is_same, timezone(hour, "A"), timezone(hour, "a"))
    assert claim is False
    claim_2 = gives(is_same, Secret.LOW, Secret.HIGH)
    assert claim_2 is False


class Marked(tuple[object, ...]):
    """A tuple that is equal to no other, whatever its parts are."""

    __slots__ = ()

    @override
    def __eq__(self, other: object) -> bool:
        return False

    @override
    def __ne__(self, other: object) -> bool:
        return True

    @override
    def __hash__(self) -> int:
        return 0


def test_a_subclass_is_judged_by_what_it_says_itself() -> None:
    wrong: list[object] = []
    if gives(is_same, Marked((1,)), Marked((1,))):
        wrong.append("tuple")
    for base, value in (
        (frozenset, {1}),
        (list, [1]),
        (Decimal, "1"),
    ):
        other = authored(
            "Unlike",
            base,
            __eq__=lambda _self, _other: False,
            __ne__=lambda _self, _other: True,
            __hash__=lambda _self: 0,
        )
        one, two = other(value), other(value)
        if gives(is_same, one, two) or (base is list and gives(is_same_type, one, two)):
            wrong.append(base.__name__)
    every = {"__eq__": lambda _self, _other: True, "__hash__": lambda _self: 0}
    wide = authored("Wide", **every)
    narrow = authored("Narrow", wide)
    for one, two in ((narrow(), wide()), (wide(), narrow())):
        if gives(is_same_type, one, two):
            wrong.append("a class and its subclass")
    assert not wrong, wrong


def test_a_class_is_no_value_of_a_data_class() -> None:
    @dataclass
    class Plain:
        part: int = 0

    claim = gives(is_data, Plain())
    assert claim is True
    claim_2 = gives(is_data, Plain)
    assert claim_2 is False


def test_very_long_whole_numbers_are_compared_without_being_shown() -> None:
    digits = 5000
    one, other = 10**digits, 10**digits
    claim = gives(is_same, one, other)
    assert claim is True
    claim_2 = gives(is_same, one, other + 1)
    assert claim_2 is False


def test_a_note_that_is_one_object_is_itself_though_it_equals_nothing() -> None:
    none = float("nan")
    written_ = Annotated[int, none]
    claim = gives(is_same_type, written_, written_)
    assert claim is True
    claim_2 = gives(is_same_type, none, none)
    assert claim_2 is True


def test_a_choice_of_texts_is_not_another_type_with_the_same_parts() -> None:
    for one, other in ((Literal[int], list[int]), (list[int], Literal[int])):
        claim_1_8 = gives(is_same_type, one, other)
        assert claim_1_8 is False, (one, other)


class TooLongError(Exception):
    pass


def _stop(_number: int, _frame: FrameType | None) -> None:
    raise TooLongError


@pytest.fixture
def time_limit() -> Iterator[None]:
    """Fail a comparison that has no end, so that it can't hang the run."""
    before = signal.signal(signal.SIGALRM, _stop)
    signal.alarm(2)
    yield
    signal.alarm(0)
    signal.signal(signal.SIGALRM, before)
