"""Every small case of "can't change": what a value holds, and where.

A value is built from a description of labels. It can't change exactly if no
label of its description is one that the paper calls changeable.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta, timezone, tzinfo
from decimal import Decimal
from enum import Enum
from functools import cached_property, partial
from importlib import import_module
from itertools import product
from typing import ForwardRef, Self, get_type_hints, override
from uuid import UUID
from weakref import proxy

from apart import apart, authored, gives, namesake, said, twice
from fixed import again, read, told_apart

from dotmac_core.choice_field import ChoiceField
from dotmac_core.unchangeable import (
    Spelling,
    cannot_change,
    holds_only_fixed,
    makes_unchangeable,
)


class Zone(tzinfo):
    @override
    def utcoffset(self, moment: datetime | None) -> timedelta:
        return timedelta(0)


@dataclass(frozen=True)
class Frozen:
    one: object
    two: object
    three: object


@dataclass(frozen=True)
class Kept:
    one: int = 1

    @cached_property
    def later(self) -> int:
        return 1


@dataclass(frozen=True, eq=False)
class Uncompared:
    one: int = 1


@dataclass(frozen=True)
class Hidden:
    one: int = field(default=1, compare=False)


@dataclass
class Thawed:
    one: int = 1


class Color(Enum):
    RED = 1


FIXED: dict[str, Callable[[], object]] = {
    "int": lambda: int("7"),
    "text": lambda: "a",
    "bytes": lambda: b"a",
    "float": lambda: 1.5,
    "complex": lambda: 1j,
    "decimal": lambda: Decimal("1.5"),
    "day": lambda: date(2026, 1, 1),
    "span": lambda: timedelta(1),
    "naive": lambda: datetime(2026, 1, 1),
    "utc": lambda: datetime(2026, 1, 1, tzinfo=UTC),
    "hour": lambda: time(1),
    "zone": lambda: timezone(timedelta(hours=1), "a"),
    "key": lambda: UUID(int=1),
    "class": lambda: Thawed,
    "choice": lambda: Color.RED,
    "null": lambda: None,
    "object": object,
}
CHANGEABLE: dict[str, Callable[[], object]] = {
    "list": lambda: [1],
    "dict": lambda: {"a": 1},
    "set": lambda: {1},
    "bytearray": lambda: bytearray(b"a"),
    "thawed": Thawed,
    "kept": Kept,
    "uncompared": Uncompared,
    "hidden": Hidden,
    "own zone": lambda: datetime(2026, 1, 2, tzinfo=Zone()),  # not the utc one
    "own zone hour": lambda: time(1, tzinfo=Zone()),
}
ALL = FIXED | CHANGEABLE


def built(form: str, labels: tuple[str, ...]) -> object:
    parts = [ALL[one]() for one in labels]
    if form == "tuple":
        return tuple(parts)
    if form == "data":
        return Frozen(*parts)
    if form == "deep":
        return ((Frozen(parts[0], (parts[1],), 1),), parts[2])
    if form == "shared":
        one = tuple(parts)
        return (one, one)
    return frozenset(parts)


def descriptions() -> list[tuple[str, tuple[str, ...]]]:
    found = [("tuple", (label,)) for label in ALL]
    others = tuple(CHANGEABLE)
    for label in others:
        for place in range(3):
            parts = ["int", "text", "class"]
            parts[place] = label
            found += [(form, tuple(parts)) for form in ("tuple", "data", "deep")]
    found += [
        ("shared", (one, two, "int")) for one, two in product(("int", "list"), repeat=2)
    ]
    hashable = ("int", "text", "decimal", "utc", "key", "own zone", "kept")
    found += [("set", parts) for parts in product(hashable, repeat=2)]
    found += [("tuple", tuple(FIXED)), ("data", ("int", "int", "int"))]
    return found


def test_every_value() -> None:
    wrong = []
    for form, labels in descriptions():
        value = built(form, labels)
        expected = not set(labels) & set(CHANGEABLE)
        if gives(cannot_change, value) is not expected:
            wrong.append((form, labels))
    assert not wrong, wrong[:3]


def test_a_value_that_holds_itself_and_one_that_changes() -> None:
    wrong = []
    for label, place in product(("list", "int"), range(3)):
        parts: list[object] = [1, 1, 1]
        whole = Frozen(*parts)
        for name in ("one", "two", "three"):
            object.__setattr__(whole, name, whole)
        names = ("one", "two", "three")
        for turn in (label, "int", "list", "int"):
            object.__setattr__(whole, names[place], ALL[turn]())
            if gives(cannot_change, whole) is not (turn == "int"):
                wrong.append((label, place, turn))
    assert not wrong, wrong


def test_every_type_and_every_choice() -> None:
    types: dict[str, tuple[object, bool]] = {
        "int": (int, True),
        "text": (str, True),
        "decimal": (Decimal, True),
        "day": (date, True),
        "moment": (datetime, True),
        "hour": (time, True),
        "zone": (timezone, True),
        "key": (UUID, True),
        "tuple": (tuple, True),
        "set": (frozenset, True),
        "frozen": (Frozen, True),
        "choice": (Color, True),
        "list": (list, False),
        "dict": (dict, False),
        "thawed": (Thawed, False),
        "kept": (Kept, False),
        "uncompared": (Uncompared, False),
        "hidden": (Hidden, False),
        "no class": (1, False),
    }
    wrong = [
        name
        for name, (kind, fixed) in types.items()
        if gives(makes_unchangeable, kind) is not fixed
    ]
    assert not wrong, wrong
    for place, bad in product(range(3), ("list", "dict", "set", "thawed")):
        values: list[object] = [1, 2, 3]
        values[place] = ALL[bad]()
        made = Enum("Made", [(n, v) for n, v in zip("abc", values, strict=True)])
        chosen = said(ChoiceField, choices=made)
        if gives(makes_unchangeable, made):
            wrong.append((place, bad, "as a type"))
        if chosen != "DefinitionError: choices: must hold only what can't change":
            wrong.append((place, bad, chosen))
        held = [gives(holds_only_fixed, one) for one in made]
        if any(one is not (at != place) for at, one in enumerate(held)):
            wrong.append((place, bad, held))
    assert not wrong, wrong


def test_an_answer_is_the_same_each_time() -> None:
    wrong = []
    for value, fixed in ((([1],), False), ((1,), True), ({1}, False), ([1], False)):
        answers = [gives(cannot_change, value) for _ in range(3)]
        if any(one is not fixed for one in answers):
            wrong.append((value, answers))
    for kind, fixed in ((list, False), (int, True), (Thawed, False), (Frozen, True)):
        answers = [gives(makes_unchangeable, kind) for _ in range(3)]
        if any(one is not fixed for one in answers):
            wrong.append((kind.__name__, answers))
    listed = Enum("Listed", [("a", [1])])
    plain = Enum("Plain", [("a", 1)])
    again(
        "DefinitionError: choices: must hold only what can't change",
        partial(ChoiceField, choices=listed),
        partial(ChoiceField, choices=plain),
    )
    assert not wrong, wrong[:3]


def test_names_on_a_choice_that_begin_alike() -> None:
    wrong = []
    for name, fixed in (
        ("_value_x", True),
        ("_value", True),
        ("_x", True),
        ("x_", False),
        ("x_y", False),
        ("values", False),
    ):

        class Marked(Enum):
            ONE = 1

        setattr(Marked.ONE, name, [1])
        if gives(holds_only_fixed, Marked.ONE) is not fixed:
            wrong.append(name)
    assert not wrong, wrong


def test_classes_that_only_have_the_name() -> None:
    wrong = []
    for value in (
        gives(namesake(datetime), 2026, 1, 1),
        gives(namesake(date), 2026, 1, 1),
        gives(namesake(Decimal), "1"),
        gives(namesake(UUID), int=1),
        gives(namesake(int), 1),
    ):
        value_type = type(value)
        if gives(makes_unchangeable, value_type):
            wrong.append(("class", value_type.__name__))

    class Zone(tzinfo):
        def utcoffset(self, _when: datetime | None) -> timedelta:
            return timedelta(0)

    Zone.__name__ = "timezone"
    wrong += [
        ("zone", value)
        for value in (datetime(2026, 1, 1, tzinfo=Zone()), time(1, tzinfo=Zone()))
        if gives(cannot_change, value)
    ]

    @dataclass(frozen=True)
    class Both:
        point: int = 1
        points: int = 1

    for missing in ("point", "points"):
        value = Both()
        del value.__dict__[missing]
        if gives(cannot_change, value):
            wrong.append(("only on the class", missing))
    assert not wrong, wrong


def test_case_tells_the_names_on_a_choice_apart() -> None:
    wrong = []
    for name in ("Value", "VALUE_", "V_"):

        class Marked(Enum):
            ONE = 1

        setattr(Marked.ONE, name, [1])
        if gives(holds_only_fixed, Marked.ONE):
            wrong.append(name)
    assert not wrong, wrong


def test_an_authors_class_named_like_a_fixed_one() -> None:
    wrong = []
    nothing = lambda _self, *_: None  # noqa: E731  # one line for each method
    bodies: dict[str, dict[str, object]] = {
        "UUID": {"int": 1},
        "timezone": {"utcoffset": nothing, "tzname": nothing},
        "datetime": {"tzinfo": None},
        "time": {"tzinfo": None},
        "Spelling": {},
    }
    for name, body in bodies.items():
        if gives(cannot_change, authored(name, **body)()):
            wrong.append(name)

    class Zone(tzinfo):
        def utcoffset(self, _when: datetime | None) -> timedelta:
            return timedelta(0)

        def __bool__(self) -> bool:
            return False

    if gives(cannot_change, time(1, tzinfo=Zone())):
        wrong.append("a zone that counts as nothing")

    @dataclass(frozen=True)
    class Made:
        one: int = 1

        def __new__(cls, *_: object) -> Self:
            return super().__new__(cls)

    if gives(cannot_change, Made()):
        wrong.append("a __new__ of its own")

    class Marked(Enum):
        ONE = 1

    Marked.ONE._VALUE_ = [1]
    if gives(holds_only_fixed, Marked.ONE) is not True:
        wrong.append("_VALUE_ is the program's own")
    assert not wrong, wrong


def test_nobody_but_a_link_makes_a_spelling() -> None:
    again(
        "TypeError: only Link makes a spelling",
        Spelling,
        partial(cannot_change, 1),
    )


def test_a_frozen_data_class_without_a_part_is_fixed() -> None:
    @dataclass(frozen=True)
    class Bare:
        pass

    claim = gives(cannot_change, Bare())
    assert claim is True


def _link_to_a_name(read_as: type[object]) -> object:
    """Make a link to ``"Node"``, after the program read that name as a class."""
    named = ForwardRef("Node")

    def reader() -> None:
        pass

    reader.__annotations__ = {"x": named}
    get_type_hints(reader, localns={"Node": read_as})
    # Brought in here: the module makes fields while it is read.
    links = import_module("dotmac_core.link")
    return links.Link("sample.node", links.Ref[named])


def test_two_links_differ_by_what_was_written_alone() -> None:
    pairs = twice(
        partial(gives, _link_to_a_name, int), partial(gives, _link_to_a_name, str)
    )
    claim = [apart(read(one, "to")) for one, _ in pairs]
    assert claim == [apart("Node")] * 2
    told_apart(*pairs)


def _offsets(name: str) -> type[Enum]:
    """Make another author's list of zones; the one at zero counts as nothing."""

    class Offsets(tzinfo, Enum):
        GMT = 0

        def __new__(cls, hours: int) -> Self:
            zone = tzinfo.__new__(cls)
            zone._value_ = hours
            return zone

        def __bool__(self) -> bool:
            return self.value != 0

        def utcoffset(self, _when: datetime | None) -> timedelta:
            return timedelta(hours=self.value)

    Offsets.__name__ = name
    return Offsets


def test_a_list_of_zones_is_no_fixed_zone() -> None:
    for name in ("Offsets", "timezone"):
        zone = _offsets(name)["GMT"]
        for value in (time(1, tzinfo=zone), datetime(2026, 1, 1, tzinfo=zone)):
            claim_1_12 = gives(cannot_change, value)
            assert claim_1_12 is False, (name, value)


def test_a_subclass_of_a_fixed_class_is_not_that_class() -> None:
    values = (
        namesake(tuple)((1,)),
        namesake(frozenset)({1}),
        gives(namesake(UUID), int=1),
        gives(namesake(datetime), 2026, 1, 1),
        gives(namesake(time), 1),
        gives(namesake(date), 2026, 1, 1),
        object.__new__(namesake(Spelling)),
        namesake(complex)(1),
        namesake(timedelta)(1),
    )
    wrong = [type(one).__name__ for one in values if gives(cannot_change, one)]
    assert not wrong, wrong


def test_what_a_base_holds_counts_for_its_subclass() -> None:
    class Kept:
        @cached_property
        def later(self) -> int:
            return 1

    @dataclass(frozen=True)
    class Recalls(Kept):
        at: int = 1

    @dataclass(frozen=True, slots=True)
    class Base:
        at: int = 1

    @dataclass(frozen=True, slots=True)
    class Heir(Base):
        to: int = 2

    @dataclass(frozen=True)
    class Hidden:
        at: int = 1
        aside: int = field(default=2, compare=False)

    claim = gives(cannot_change, Recalls())
    assert claim is False
    claim_2 = gives(cannot_change, Heir())
    assert claim_2 is True
    claim_3 = gives(cannot_change, Hidden())
    assert claim_3 is False


class Lost:
    """Something that a weak reference loses at once."""


def test_a_reference_to_a_choice_is_no_choice() -> None:
    class Kept(Enum):
        ONE = 1

    claim = gives(cannot_change, proxy(Kept.ONE))
    assert claim is False


def test_what_hangs_on_a_class_is_not_asked_also_when_it_is_gone() -> None:
    @dataclass(frozen=True)
    class Holding:
        a: int = 1

    Holding.note = proxy(Lost())
    claim = gives(cannot_change, Holding())
    assert claim is True

    class Noted(Enum):
        ONE = 1

        def __init__(self, _: int) -> None:
            self.note = "x"

    Noted.note = proxy(Lost())
    claim_2 = said(ChoiceField, choices=Noted)
    assert claim_2 == "made"


def test_a_part_that_was_never_filled_in() -> None:
    @dataclass(frozen=True, slots=True)
    class Unfilled:
        a: int = field(init=False)

    claim = gives(cannot_change, Unfilled())
    assert claim is False


def test_a_result_that_a_choice_kept_is_its_own() -> None:
    class Reckoning(Enum):
        ONE = 1

        @cached_property
        def listed(self) -> list[int]:
            return [self.value]

    assert Reckoning.ONE.listed == [1]
    claim = said(ChoiceField, choices=Reckoning)
    assert claim == "made"


def test_a_part_with_an_underscore_need_not_be_compared() -> None:
    @dataclass(frozen=True)
    class Quiet:
        a: int = 1
        _seen: int = field(default=0, compare=False)

    claim = gives(cannot_change, Quiet())
    assert claim is True
