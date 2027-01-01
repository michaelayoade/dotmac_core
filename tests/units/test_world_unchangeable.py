"""Every small case of "can't change": what a value holds, and where.

A value is built from a description of labels. It can't change exactly if no
label of its description is one that the paper calls changeable.
"""

from abc import ABC
from array import array
from collections import OrderedDict, deque
from collections.abc import Callable
from copy import copy, deepcopy
from cProfile import Profile
from ctypes import (
    POINTER,
    Structure,
    byref,
    c_char_p,
    c_int,
    c_uint,
    c_void_p,
    py_object,
    pythonapi,
)
from dataclasses import dataclass, field, make_dataclass
from datetime import UTC, date, datetime, time, timedelta, timezone, tzinfo
from decimal import Decimal
from enum import Enum, EnumType, Flag, IntEnum, IntFlag, StrEnum, auto
from functools import cache, cached_property, partial
from io import BytesIO, IncrementalNewlineDecoder
from itertools import product
from operator import eq
from pickle import Pickler, dumps, loads
from time import monotonic
from types import MemberDescriptorType, SimpleNamespace
from typing import ClassVar, Self, cast, override
from uuid import UUID
from weakref import proxy

import pytest
from apart import authored, gives, namesake, said
from fixed import again

from dotmac_core.choice_field import ChoiceField
from dotmac_core.fields import (
    MISSING,
    Absence,
    Accepted,
    FieldType,
    Rejected,
    absence,
)
from dotmac_core.schema import Member
from dotmac_core.unchangeable import (
    Spelling,
    cannot_change,
    carried,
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


#: How often a value that holds itself may be asked, before the walk is stopped.
PATIENCE = 100


@dataclass(frozen=True)
class Circle(Frozen):
    """Stops who asks it for ever, so that a walk without end fails."""

    asked: ClassVar[list[str]] = []

    @override
    def __getattribute__(self, name: str) -> object:
        Circle.asked.append(name)
        if len(Circle.asked) > PATIENCE:
            raise RuntimeError(name)
        return super().__getattribute__(name)


def test_a_value_that_holds_itself_and_one_that_changes() -> None:
    wrong = []
    for label, place in product(("list", "int"), range(3)):
        parts: list[object] = [1, 1, 1]
        whole = Circle(*parts)
        for name in ("one", "two", "three"):
            object.__setattr__(whole, name, whole)
        names = ("one", "two", "three")
        for turn in (label, "int", "list", "int"):
            object.__setattr__(whole, names[place], ALL[turn]())
            Circle.asked.clear()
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
        ("_value_x", False),
        ("_value", False),
        ("_x", False),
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


REFUSED = "DefinitionError: choices: must hold only what can't change"

#: Names that a program may give what it puts on a choice; none of them is Python's.
OWN_NAMES = ("tags", "_tags", "__tags", "_tags_", "__tags__")

HELD: dict[str, Callable[[], object]] = {
    "list": list,
    "dictionary": dict,
    "set": set,
    "deep list": lambda: (1, (2, ([],))),
}


def keeping(name: str, made: Callable[[], object]) -> type[Enum]:
    """Make an enumeration whose ``__init__`` puts something under a name."""

    class Marked(Enum):
        ONE = 1

        def __init__(self, _: int) -> None:
            # ``__tags`` is written here, so that Python rewrites it.
            if name == "__tags":
                self.__tags = made()
            else:
                setattr(self, name, made())

    return Marked


def test_what_a_program_puts_on_a_choice_is_judged_under_every_name() -> None:
    wrong = []
    for name, held in product(OWN_NAMES, HELD):
        marked = keeping(name, HELD[held])
        if gives(holds_only_fixed, next(iter(marked))):
            wrong.append((name, held, "holds"))
        if said(ChoiceField, choices=marked) != REFUSED:
            wrong.append((name, held, "taken"))
    assert not wrong, wrong


def test_what_cannot_change_may_stand_under_every_name() -> None:
    wrong = []
    for name in (*OWN_NAMES, "__objclass"):
        marked = keeping(name, lambda: ("a", 1, frozenset({2})))
        if not gives(holds_only_fixed, next(iter(marked))):
            wrong.append((name, "held"))
        if said(ChoiceField, choices=marked).startswith("DefinitionError"):
            wrong.append((name, "refused"))
    assert not wrong, wrong


def test_only_the_class_that_python_puts_there_is_passed_over() -> None:
    class Other(Enum):
        ONE = 1

    wrong = []
    for name, put, fixed in (
        ("__objclass__", "itself", True),
        ("__objclass__", "another", False),
        ("__objclass__", "list", False),
        ("__objclass__", "base", False),
        ("__objclass_x", "itself", False),
        ("_owner", "itself", False),
        ("_sort_order_", "list", False),
        # Python's own name on a flag; what a program puts there is judged.
        ("_inverted_", "list", False),
    ):

        class Marked(Enum):
            ONE = 1

        values = {"itself": Marked, "another": Other, "list": [], "base": Enum}
        setattr(Marked.ONE, name, values[put])
        if gives(holds_only_fixed, Marked.ONE) is not fixed:
            wrong.append((name, put))
    assert not wrong, wrong


def used_flags(kind: type[Flag]) -> type[Flag]:
    """Make flags and use them, so that Python puts on them what it keeps."""
    made = kind("Used", "a b")
    one, other = made.__members__.values()
    for first, second in ((one, other), (other, one), (one, one)):
        _ = ~first, ~(first | second), first & second, first ^ second
    _ = made(0), made(3), list(made)
    return made


class Plain(Enum):
    A = 1
    B = 1  # noqa: PIE796  # another name of the same choice


class Automatic(StrEnum):
    A = auto()


class Numbered(IntEnum):
    A = 1


class Found(Enum):
    A = 1

    @classmethod
    @override
    def _missing_(cls, value: object) -> "Found":
        return cls.A


class Generated(Enum):
    @staticmethod
    @override
    def _generate_next_value_(
        name: str, start: int, count: int, last_values: list[object]
    ) -> str:
        return name

    A = auto()


class Lazy(Enum):
    A = 1

    @cached_property
    def word(self) -> list[int]:
        return [1]

    @cached_property
    def _kept(self) -> list[int]:
        return [2]


def looked_up(made: type[Enum]) -> type[Enum]:
    """Use an enumeration in every ordinary way before it is declared."""
    for one in made:
        _ = made(one.value), made[one.name], copy(one), deepcopy(one)
        _ = format(one), loads(dumps(one)), dir(one)  # noqa: S301  # just dumped
    return made


FORMS: dict[str, Callable[[], type[Enum]]] = {
    "plain": lambda: looked_up(Plain),
    "text": lambda: looked_up(Automatic),
    "number": lambda: looked_up(Numbered),
    "missing": lambda: looked_up(Found),
    "generated": lambda: looked_up(Generated),
    "flags": lambda: used_flags(Flag),
    "number flags": lambda: used_flags(IntFlag),
}


@pytest.mark.parametrize("form", FORMS)
def test_every_ordinary_enumeration_is_still_taken(form: str) -> None:
    made = gives(FORMS[form])
    answer = said(ChoiceField, choices=made)
    claim = answer.startswith("DefinitionError")
    assert not claim, answer
    for one in (*made, *([~next(iter(made))] if issubclass(made, Flag) else [])):
        claim = gives(holds_only_fixed, one)
        assert claim, one


@pytest.mark.parametrize("name", ["word", "_kept"])
def test_what_a_cached_property_has_kept_is_judged(name: str) -> None:
    class Read(Enum):
        ONE = 1

        @cached_property
        def word(self) -> list[int]:
            return [1]

        @cached_property
        def _kept(self) -> list[int]:
            return [2]

    claim = gives(holds_only_fixed, Read.ONE)
    assert claim is False
    answer = said(ChoiceField, choices=Read)
    claim = answer == REFUSED
    assert claim, answer
    gives(getattr, Read.ONE, name)
    claim = gives(holds_only_fixed, Read.ONE)
    assert claim is False
    answer = said(ChoiceField, choices=Read)
    claim = answer == REFUSED
    assert claim, answer


class OwnName(str):
    """A name of a class of its own, as the functional way of an Enum takes."""

    __slots__ = ()


def test_the_name_python_keeps_may_be_of_a_class_of_its_own() -> None:
    made = Enum("Named", [(OwnName("A"), 1), (OwnName("B"), 2)])
    claim = gives(holds_only_fixed, next(iter(made)))
    assert claim
    answer = said(ChoiceField, choices=made)
    claim = answer.startswith("DefinitionError")
    assert not claim, answer


@pytest.mark.parametrize("put", [list, lambda: OwnName("A")], ids=["list", "text"])
def test_what_a_program_puts_in_the_place_of_the_name_is_judged(
    put: Callable[[], object],
) -> None:
    class Marked(Enum):
        A = 1

    Marked.A._name_ = put()  # what a program could do
    claim = gives(holds_only_fixed, Marked.A)
    assert claim is False


def test_the_value_is_judged_whatever_a_class_calls_it() -> None:
    class Keeps:
        _value_ = 0

    class Marked(Keeps, Enum):
        ONE = 1

        def __init__(self, _: int) -> None:
            self._value_ = [1]

    claim = gives(holds_only_fixed, Marked.ONE)
    assert claim is False


class Asked:
    """A class attribute that raises where the class is asked for it."""

    def __get__(self, one: object, owner: type[object]) -> object:
        raise TypeError


class Asking(EnumType):
    """Makes enumerations that raise where they are asked for ``tags``."""

    @property
    def tags(cls) -> object:
        raise TypeError


def described() -> type[Enum]:
    class Marked(Enum):
        ONE = 1

        tags = Asked()

        def __init__(self, _: int) -> None:
            self.__dict__["tags"] = []

    return Marked


def asking() -> type[Enum]:
    class Marked(Enum, metaclass=Asking):
        ONE = 1

        def __init__(self, _: int) -> None:
            self.__dict__["tags"] = []

    return Marked


@pytest.mark.parametrize("made", [described, asking], ids=["descriptor", "metaclass"])
def test_no_code_of_the_program_is_run_to_judge_a_name(
    made: Callable[[], type[Enum]],
) -> None:
    marked = gives(made)
    answer = said(ChoiceField, choices=marked)
    claim = answer == REFUSED
    assert claim, answer


class Keeping:
    """A base that keeps a result on its values."""

    @cached_property
    def word(self) -> list[int]:
        return [1]


def test_a_cached_property_of_a_base_is_one_too() -> None:
    class Marked(Keeping, Enum):
        ONE = 1

    _ = Marked.ONE.word
    claim = gives(holds_only_fixed, Marked.ONE)
    assert claim is False
    answer = said(ChoiceField, choices=Marked)
    claim = answer == REFUSED
    assert claim, answer


def test_what_a_program_puts_over_a_name_of_its_class_is_judged() -> None:
    class Plain(Enum):
        ONE = 1

        def label(self) -> str:
            return "one"

    class Over(Keeping, Enum):
        ONE = 1

        @property
        @override
        def word(self) -> list[int]:
            return []

    for one, name in ((Plain.ONE, "label"), (Over.ONE, "word")):
        one.__dict__[name] = []
        claim = gives(holds_only_fixed, one)
        assert claim is False, name


def slotted(*names: str) -> type[object]:
    """Make a base that keeps these names in slots of its own."""
    return type("Keeps", (), {"__slots__": names})


def filled(bases: tuple[type[object], ...], name: str, value: object) -> type[Enum]:
    """Make an enumeration on these bases whose ``__init__`` fills one slot."""

    class Marked(*bases, Enum):  # type: ignore[misc]  # made for each case
        ONE = 1

        def __init__(self, _: int) -> None:
            # Past anything that a class below calls by the same name.
            slot = next(
                held
                for one in bases[0].__mro__
                if type(held := one.__dict__.get(name)) is MemberDescriptorType
            )
            slot.__set__(self, value)

    return Marked


def judged(made: type[Enum]) -> tuple[object, object, str]:
    one = next(iter(made))
    return (
        gives(holds_only_fixed, one),
        gives(cannot_change, one),
        said(ChoiceField, choices=made),
    )


def below(base: type[object], **over: object) -> type[object]:
    return type("Below", (base,), {"__slots__": (), **over})


#: Where a slot can stand: the bases, and the name under which it is found.
PLACES: dict[str, tuple[Callable[[], tuple[type[object], ...]], str]] = {
    "plain": (lambda: (slotted("tags"),), "tags"),
    "one underscore": (lambda: (slotted("_tags"),), "_tags"),
    "two underscores": (lambda: (slotted("__tags"),), "_Keeps__tags"),
    "around": (lambda: (slotted("__tags__"),), "__tags__"),
    "of a base's base": (lambda: (below(slotted("tags")),), "tags"),
    "one of two": (lambda: (slotted("empty", "tags"),), "tags"),
    "beside an empty base": (lambda: (slotted("tags"), slotted()), "tags"),
    "beside a dict": (lambda: (slotted("tags", "__dict__"),), "tags"),
    "under a property": (
        lambda: (below(slotted("tags"), tags=property(lambda _: 1)),),
        "tags",
    ),
    "under an attribute": (lambda: (below(slotted("tags"), tags=1),), "tags"),
    "under a cached property": (
        lambda: (below(slotted("tags"), tags=cached_property(lambda _: 1)),),
        "tags",
    ),
}


@pytest.mark.parametrize("place", PLACES)
def test_what_a_slot_of_a_choice_holds_is_judged(place: str) -> None:
    bases, name = PLACES[place]
    wrong = []
    for held, made in HELD.items():
        holds, _, answer = judged(filled(bases(), name, made()))
        if holds is not False or answer != REFUSED:
            wrong.append((held, holds, answer))
    assert not wrong, wrong
    holds, fixed, answer = judged(filled(bases(), name, ("a", 1, frozenset({2}))))
    # A class with a ``cached_property`` is refused, whatever it holds.
    stays = place != "under a cached property"
    claim = holds is stays and fixed is stays
    assert claim, (holds, fixed, answer)
    claim = answer.startswith("DefinitionError")
    assert claim is not stays, answer


def test_a_slot_under_a_slot_or_an_attribute_of_the_name_is_judged() -> None:
    lower = below(slotted("tags"))
    over = type("Over", (lower,), {"__slots__": ("tags",)})

    class Twice(over, Enum):  # type: ignore[misc,valid-type]  # made above
        ONE = 1

        def __init__(self, _: int) -> None:
            lower.__mro__[1].__dict__["tags"].__set__(self, [])
            self.tags = 1

    class Beside(slotted("tags", "__dict__"), Enum):  # type: ignore[misc]
        ONE = 1

        def __init__(self, _: int) -> None:
            self.tags = []
            self.__dict__["tags"] = 1

    for made in (Twice, Beside):
        holds, _, answer = judged(made)
        claim = holds is False and answer == REFUSED
        assert claim, (holds, answer)


def test_empty_slots_and_slots_of_the_body_and_for_weak_references() -> None:
    class Body(Enum):
        __slots__ = ("tags",)
        ONE = 1

        def __init__(self, _: int) -> None:
            self.tags = []

    class Empty(slotted("tags", "__weakref__"), Enum):  # type: ignore[misc]
        ONE = 1

    class Quiet(slotted("tags"), Enum):  # type: ignore[misc]
        ONE = 1

        def __getattr__(self, name: str) -> object:
            # Asked only for what isn't there; Python asks for its own names too.
            raise (TypeError if name == "tags" else AttributeError)(name)

    claim = judged(Body)[2] == REFUSED
    assert claim
    for made in (Empty, Quiet):
        holds, fixed, answer = judged(made)
        claim = holds is True and fixed is True
        assert claim, (holds, fixed, answer)
        claim = answer.startswith("DefinitionError")
        assert not claim, answer


def keeping_its_value(value: object) -> type[Enum]:
    class Marked(slotted("_value_"), Enum):  # type: ignore[misc]
        ONE = 1

        def __init__(self, _: int) -> None:
            self._value_ = value

    return Marked


def test_the_value_of_a_choice_is_judged_where_a_slot_keeps_it() -> None:
    for value, right in (([1], False), (1, True)):
        holds, fixed, answer = judged(keeping_its_value(value))
        claim = holds is right and fixed is right
        assert claim, (holds, fixed, answer)


@pytest.mark.parametrize("held", [[1], 5], ids=["a list", "a number"])
def test_a_value_kept_under_an_equal_name_is_found(held: object) -> None:
    # A name built while the program runs: equal to Python's, and another object.
    name = b"_value_".decode()
    base = type("Base", (), {"__slots__": ("other",), name: 0})
    base._value_ = base.__dict__["other"]  # type: ignore[attr-defined]

    class Made(base, Enum):  # type: ignore[misc,valid-type]  # made above
        ONE = 1

        def __init__(self, _: int) -> None:
            self._value_ = held

    claim = gives(cannot_change, Made.ONE) is (held == 5)
    assert claim


def test_a_slot_whose_name_only_begins_as_the_value_does_is_not_the_value() -> None:
    longer = "_value_seen"

    class Made(slotted("_value_", longer), Enum):  # type: ignore[misc]
        ONE = 1

        def __init__(self, _: int) -> None:
            self._value_ = 5

    # Written afterwards, so it is the program's own, like any attribute.
    setattr(Made.ONE, longer, [])
    claim = gives(cannot_change, Made.ONE) is True
    assert claim


def test_a_data_class_that_inherits_a_new_of_its_own_is_refused() -> None:
    class Plain:
        pass

    class Making:
        def __new__(cls, *_: object) -> Self:
            return super().__new__(cls)

    for base, right in ((Plain, True), (Making, False)):
        made = make_dataclass("Made", [], bases=(base,), frozen=True)
        claim = gives(cannot_change, made()) is right
        assert claim, base.__name__


def test_what_python_puts_into_a_slot_is_passed_over_as_elsewhere() -> None:
    made = slotted("_name_", "__objclass__", "_sort_order_")

    class Marked(made, Enum):  # type: ignore[misc,valid-type]  # made above
        ONE = 1

    claim = judged(Marked)[0] is True
    assert claim
    for name in ("_name_", "__objclass__"):
        holds, _, answer = judged(filled((slotted(name),), name, []))
        claim = holds is False and answer == REFUSED
        assert claim, (name, holds, answer)


def test_a_slot_of_another_class_is_not_asked() -> None:
    taken = slotted("tags").__dict__["tags"]

    class Marked(Enum):
        stolen = taken
        ONE = 1

    class Borrowed:
        __slots__ = ()
        stolen = taken

    class Other(Borrowed, Enum):
        ONE = 1

    for made in (Marked, Other):
        holds, fixed, answer = judged(made)
        claim = holds is True and fixed is True
        assert claim, (holds, fixed, answer)


def test_a_data_class_keeps_nothing_from_view_under_the_same_name() -> None:
    @dataclass(frozen=True)
    class Under(below(slotted("tags"), tags=property(lambda _: 1))):  # type: ignore[misc]
        one: int = 1

        def __post_init__(self) -> None:
            slot = type(self).__mro__[2].__dict__["tags"]
            slot.__set__(self, [])

    @dataclass(frozen=True)
    class Beside(slotted("tags", "__dict__")):  # type: ignore[misc]
        one: int = 1

        def __post_init__(self) -> None:
            object.__setattr__(self, "tags", [])
            self.__dict__["tags"] = 2

    for value in (Under(), Beside()):
        claim = gives(cannot_change, value) is False
        assert claim, value
    held = gives(carried, Beside())
    claim = list(cast("dict[object, object]", held).values()) == [[], 1, 2]
    assert claim, held


def keeps_in_its_value() -> tuple[type[Enum], Callable[[], None]]:
    held: list[int] = []
    return Enum("Made", {"ONE": (1, held)}), lambda: held.append(1)


def keeps_as_an_attribute() -> tuple[type[Enum], Callable[[], None]]:
    class Made(Enum):
        ONE = 1

        def __init__(self, _: int) -> None:
            self.tags: list[int] = []

    return Made, lambda: None


def keeps_in_a_slot() -> tuple[type[Enum], Callable[[], None]]:
    return filled((slotted("tags"),), "tags", []), lambda: None


def keeps_under_a_cached_name() -> tuple[type[Enum], Callable[[], None]]:
    class Made(Enum):
        ONE = 1

        def __init__(self, _: int) -> None:
            self.tags = []

        @cached_property
        def tags(self) -> list[int]:
            return []

    return Made, lambda: None


def has_read_its_result() -> tuple[type[Enum], Callable[[], None]]:
    class Made(Enum):
        ONE = 1

        @cached_property
        def tags(self) -> list[int]:
            return []

    one = next(iter(Made))
    return Made, lambda: cast("list[int]", gives(getattr, one, "tags")).append(1)


def standing_on(
    base: type[object],
    *built: object,
    value: object = 1,
    made_by: type[EnumType] = EnumType,
) -> type[Enum]:
    """Make an enumeration on a class of Python that builds its choice itself."""

    class Made(base, Enum, metaclass=made_by):  # type: ignore[misc,valid-type]
        __hash__ = Enum.__hash__

        def __new__(cls, given: object) -> Self:
            new = cast("Callable[..., Self]", base.__new__)
            one = new(cls, *built)
            one._value_ = given
            return one

        def __init__(self, _: object) -> None:
            pass

        ONE = value

    return cast("type[Enum]", Made)


class Bag(list[int]):
    """A class built on a list."""


class Table(OrderedDict[int, int]):
    """A class two steps from a dictionary."""


#: Python's classes whose values can change, and classes built on them.
CHANGING: tuple[type[object], ...] = (
    list,
    dict,
    set,
    bytearray,
    deque,
    array,
    Bag,
    Table,
    SimpleNamespace,
    KeyError,
    Profile,
    IncrementalNewlineDecoder,
    type(Pickler(BytesIO()).memo),
)


def stands_on(base: type[object]) -> tuple[type[Enum], Callable[[], None]]:
    built = ("i",) if base is array else ()
    return standing_on(base, *built), lambda: None


#: Each way in which a choice keeps a list.
KEEPS = {
    **{f"on {one.__name__}": partial(stands_on, one) for one in CHANGING},
    "value": keeps_in_its_value,
    "attribute": keeps_as_an_attribute,
    "slot": keeps_in_a_slot,
    "cached name set": keeps_under_a_cached_name,
    "cached result read": has_read_its_result,
}


def holding(peer: object, *, as_value: bool) -> type[Enum]:
    """Make an enumeration whose choice holds another thing."""
    if as_value:
        return Enum("Holding", {"ONE": peer})

    class Holding(Enum):
        ONE = 1

        def __init__(self, _: int) -> None:
            self.peer = peer

    return Holding


@dataclass(frozen=True)
class AnyKind(FieldType[object, Absence]):
    """A kind of somebody else's: any value of its type, and one setting."""

    kind: type[object]
    setting: object = None

    @override
    @property
    def value_type(self) -> type[object]:
        return self.kind

    @override
    def validate(self, value: object) -> Accepted[object] | Rejected[Absence]:
        return Accepted(value) if type(value) is self.kind else absence(value)


def member(kind: AnyKind, default: object = MISSING) -> str:
    return said(Member, "a", kind, default=default)


#: Each place in which a choice is judged when something is declared.
WHERE: dict[str, Callable[[type[Enum]], str]] = {
    "choice field": lambda made: said(ChoiceField, choices=made),
    "ready kind": lambda made: member(AnyKind(made)),
    "setting": lambda made: member(AnyKind(int, next(iter(made)))),
    "setting in a tuple": lambda made: member(AnyKind(int, (1, (next(iter(made)),)))),
    "default": lambda made: member(AnyKind(made), next(iter(made))),
    "default in a data class": lambda made: member(
        AnyKind(Frozen), Frozen(1, (next(iter(made)),), 3)
    ),
    "value of another": lambda made: said(
        ChoiceField, choices=holding(next(iter(made)), as_value=True)
    ),
    "attribute of another": lambda made: said(
        ChoiceField, choices=holding(next(iter(made)), as_value=False)
    ),
    "in a tuple in another": lambda made: said(
        ChoiceField, choices=holding((1, (next(iter(made)),)), as_value=True)
    ),
}


@pytest.mark.parametrize("keeps", KEEPS)
@pytest.mark.parametrize("where", WHERE)
def test_a_list_on_a_choice_is_refused_wherever_it_stands(
    where: str, keeps: str
) -> None:
    made, ready = KEEPS[keeps]()
    ready()
    answer = WHERE[where](made)
    claim = answer.startswith("DefinitionError")
    assert claim, answer


@pytest.mark.parametrize("where", WHERE)
def test_a_choice_that_holds_only_the_fixed_is_taken_wherever_it_stands(
    where: str,
) -> None:
    class Made(StrEnum):
        ONE = "one"

        def __init__(self, _: str) -> None:
            self.limits = (1, frozenset({"a"}))
            self.me = self

    answer = WHERE[where](Made)
    claim = answer.startswith("DefinitionError")
    assert not claim, answer


@pytest.mark.parametrize("where", ["ready kind", "setting", "default"])
def test_a_kind_of_somebody_else_may_keep_a_data_class_on_a_choice(
    where: str,
) -> None:
    class Made(Enum):
        ONE = Frozen(1, 2, 3)

    answer = WHERE[where](Made)
    claim = answer.startswith("DefinitionError")
    assert not claim, answer
    answer = WHERE["choice field"](Made)
    claim = answer == REFUSED
    assert claim, answer


def test_what_is_put_on_a_choice_after_the_declaration_stays_the_programs() -> None:
    class Made(Enum):
        ONE = 1

    one = Made.ONE
    declared = (
        gives(Member, "a", gives(ChoiceField, choices=Made)),
        gives(Member, "a", AnyKind(Made), default=one),
    )
    gives(setattr, one, "label", [])
    cast("list[int]", gives(getattr, one, "label")).append(1)
    for made in declared:
        claim = said(made.validate, one) == "made"
        assert claim
        claim = gives(eq, gives(made.validate, one), gives(Accepted, one))
        assert claim


def test_choices_that_hold_each_other_are_judged_once() -> None:
    class Two(Enum):
        ONE = 1
        TWO = 2

    Two.ONE.__dict__["peer"] = Two.TWO
    Two.TWO.__dict__["peer"] = (Two.ONE, Two.TWO)
    claim = gives(holds_only_fixed, Two.ONE) is True
    assert claim
    Two.TWO.__dict__["far"] = []
    claim = gives(holds_only_fixed, Two.ONE) is False
    assert claim


def test_a_value_shared_many_times_is_looked_at_once() -> None:
    value: object = (1,)
    for _ in range(20):
        value = (value, value)
    made = Enum("Deep", {"ONE": (value,)})
    began = monotonic()
    holds = gives(holds_only_fixed, next(iter(made)))
    took = monotonic() - began
    claim = holds is True and took < 1.0
    assert claim, (holds, took)


class Stateless:
    __slots__ = ()

    def say(self) -> str:
        return "said"


class Bare[T]:
    """A generic mixin without state."""


class Worded(str):
    __slots__ = ("first",)


class Own(tzinfo):
    """A zone of one's own, which may answer in its own way each time."""

    @override
    def utcoffset(self, moment: datetime | None) -> timedelta:
        return timedelta(0)


#: Bases that keep nothing that can change.
STAYS: dict[str, Callable[[], type[Enum]]] = {
    "text": lambda: standing_on(str, "a"),
    "int": lambda: standing_on(int, 1),
    "float": lambda: standing_on(float, 1.5),
    "complex": lambda: standing_on(complex, 1),
    "bytes": lambda: standing_on(bytes, b"a"),
    "decimal": lambda: standing_on(Decimal, "1.5"),
    "date": lambda: standing_on(date, 2027, 1, 1),
    "length of time": lambda: standing_on(timedelta, 1),
    "moment": lambda: standing_on(datetime, 2027, 1, 1),
    "moment in a fixed zone": lambda: standing_on(
        datetime, 2027, 1, 1, 0, 0, 0, 0, UTC
    ),
    "time of day": lambda: standing_on(time, 1),
    "time in a fixed zone": lambda: standing_on(time, 1, 0, 0, 0, UTC),
    "tuple": lambda: standing_on(tuple, (1, "a")),
    "frozen set": lambda: standing_on(frozenset, (1,)),
    "mixin without state": lambda: standing_on(Stateless),
    "flag": lambda: Flag("Made", ["ONE", "TWO"]),
    "mixin with slots": lambda: standing_on(slotted("first", "second")),
    "slots for a dict and a weak reference": lambda: standing_on(
        slotted("__dict__", "__weakref__", "first")
    ),
    "slots of a class and of its base": lambda: standing_on(
        type("Two", (slotted("first"),), {"__slots__": ("second",)})
    ),
    "generic mixin": lambda: standing_on(Bare),
    "text with slots above it": lambda: standing_on(Worded, "a"),
}


@pytest.mark.parametrize("base", STAYS)
@pytest.mark.parametrize("where", WHERE)
def test_a_choice_on_a_base_that_stays_as_it_is_is_taken(where: str, base: str) -> None:
    answer = WHERE[where](STAYS[base]())
    claim = answer.startswith("DefinitionError")
    assert not claim, answer


#: The same bases, holding what can change.
HOLDS: dict[str, Callable[[], type[Enum]]] = {
    "a list in a tuple": lambda: standing_on(tuple, ([],)),
    "a list deep in a tuple": lambda: standing_on(tuple, (1, (2, []))),
    "an object in a frozen set": lambda: standing_on(frozenset, (Own(),)),
    "a zone of one's own": lambda: standing_on(datetime, 2027, 1, 1, 0, 0, 0, 0, Own()),
    "a time in one's own zone": lambda: standing_on(time, 1, 0, 0, 0, Own()),
}


@pytest.mark.parametrize("held", HOLDS)
@pytest.mark.parametrize("where", WHERE)
def test_what_a_base_keeps_for_a_choice_is_judged(where: str, held: str) -> None:
    answer = WHERE[where](HOLDS[held]())
    claim = answer.startswith("DefinitionError")
    assert claim, answer


def test_the_base_of_a_choice_counts_while_the_program_runs_too() -> None:
    """A value may hold a choice of an enumeration that no declaration named."""
    for base in (list, Bag):
        one = next(iter(standing_on(base)))
        claim = gives(cannot_change, Frozen(1, (one,), 3)) is False
        assert claim, base
    claim = gives(cannot_change, (next(iter(standing_on(tuple, ([],)))),)) is False
    assert claim
    claim = gives(cannot_change, (next(iter(standing_on(str, "a"))),)) is True
    assert claim


def test_a_data_class_as_a_base_is_the_value_and_a_choice_field_refuses_it() -> None:
    @dataclass(frozen=True)
    class Base:
        one: int = 1

    class Made(Base, Enum):
        ONE = 1

    answer = said(ChoiceField, choices=Made)
    claim = answer == REFUSED
    assert claim, answer
    answer = WHERE["ready kind"](Made)
    claim = answer.startswith("DefinitionError")
    assert not claim, answer


def test_many_choices_that_hold_each_other_are_walked_once() -> None:
    made = Enum("Linked", [(f"C{at}", at) for at in range(400)])
    every = tuple(made)
    for one in every:
        one.__dict__["peers"] = every
    for what in (
        partial(ChoiceField, choices=made),
        partial(Member, "a", AnyKind(made)),
    ):
        began = monotonic()
        answer = said(what)
        took = monotonic() - began
        claim = answer == "made" and took < 1.5
        assert claim, (answer, took)


def on_a_list(names: object, base: type[object] = list) -> type[object]:
    """A class on a list, or another base, with these ``__slots__``."""
    return type("Kept", (base,), {"__slots__": names})


def named_again(base: type[object]) -> type[object]:
    """One slot that stands under several names: one place, not several."""
    made = on_a_list(("a",), base)
    for name in "bcdefg":
        setattr(made, name, made.__dict__["a"])
    return made


def with_borrowed_slots(base: type[object]) -> type[object]:
    """Slots of other classes, which stand for no place of this one."""
    made = on_a_list((), base)
    for name in "abcd":
        setattr(made, name, slotted("taken").__dict__["taken"])
    return made


#: Classes with more room than the places they name.
UNEXPLAINED: dict[str, Callable[[], type[Enum]]] = {
    "a list with three slots": lambda: standing_on(on_a_list(("a", "b", "c"))),
    "a dictionary with four slots": lambda: standing_on(
        on_a_list(("a", "b", "c", "d"), dict)
    ),
    "a list with one slot named as one text": lambda: standing_on(on_a_list("abc")),
    "a list with one slot under many names": lambda: standing_on(named_again(list)),
    "a dictionary with one slot under many names": lambda: standing_on(
        named_again(dict)
    ),
    "a list with slots of other classes": lambda: standing_on(
        with_borrowed_slots(list)
    ),
    "a mixin before a list": lambda: standing_on(type("Both", (Bare, list), {})),
    "super": lambda: standing_on(super),
    "a class method": lambda: standing_on(classmethod, len),
    "a static method": lambda: standing_on(staticmethod, len),
}

#: Each room in each place. A descriptor of Python, given as the value of a choice,
#: makes no choice, so those can't stand there.
PLACED = [
    (where, room)
    for room in UNEXPLAINED
    for where in WHERE
    if where != "value of another"
    or room not in ("super", "a class method", "a static method")
]


@pytest.mark.parametrize(("where", "room"), PLACED)
def test_every_place_of_room_needs_a_slot_of_its_own(where: str, room: str) -> None:
    answer = WHERE[where](UNEXPLAINED[room]())
    claim = answer.startswith("DefinitionError")
    assert claim, answer


#: Bases whose room is explained, however it was written.
EXPLAINED: dict[str, Callable[[], type[Enum]]] = {
    "text with one slot named as one text": lambda: standing_on(
        on_a_list("firstname", str), "a"
    ),
    "a mixin before text": lambda: standing_on(
        type("Both", (Bare, str), {"__slots__": ()}), "a"
    ),
    "text with a slot under two names": lambda: standing_on(named_again(str), "a"),
}


@pytest.mark.parametrize("base", EXPLAINED)
@pytest.mark.parametrize("where", WHERE)
def test_room_that_is_named_is_taken_however_it_is_written(
    where: str, base: str
) -> None:
    answer = WHERE[where](EXPLAINED[base]())
    claim = answer.startswith("DefinitionError")
    assert not claim, answer


@pytest.mark.parametrize("how", ["removed", "another's in its place"])
def test_a_slot_that_is_no_longer_there_leaves_room_out_of_sight(how: str) -> None:
    base = slotted("tags")
    made = filled((base,), "tags", [])
    if how == "removed":
        del base.tags  # type: ignore[attr-defined]  # made above
    else:
        base.tags = slotted("tags").__dict__["tags"]  # type: ignore[attr-defined]
    answer = said(ChoiceField, choices=made)
    claim = answer == REFUSED
    assert claim, answer


def test_every_choice_of_an_enumeration_is_judged_not_the_first_alone() -> None:
    made = Enum("Made", {"ONE": 1, "TWO": 2, "THREE": 3})
    every = tuple(made)
    every[1].__dict__["tags"] = []
    for where in ("choice field", "ready kind"):
        answer = WHERE[where](made)
        claim = answer.startswith("DefinitionError")
        assert claim, (where, answer)


#: Classes of Python that keep something out of sight and let a data class on them.
HIDING: tuple[type[object], ...] = (
    IncrementalNewlineDecoder,
    Profile,
    type(Pickler(BytesIO()).memo),
)


def frozen_on(*bases: type[object], **how: bool) -> type[object]:
    """A frozen data class with one part, on these classes."""
    body = {"__annotations__": {"x": int}, "x": 1}
    made = type("Kept", bases, body)
    return cast("type[object]", dataclass(frozen=True, **how)(made))


def taken(answer: str) -> bool:
    return not answer.startswith("DefinitionError")


#: Each road on which a data class, or its value, is taken as fixed.
DATA_PLACES: dict[str, Callable[[type[object]], bool]] = {
    "value": lambda kind: gives(cannot_change, kind()),
    "in a tuple": lambda kind: gives(cannot_change, (1, (kind(),))),
    "part of a data class": lambda kind: gives(cannot_change, Frozen(1, (kind(),), 3)),
    "type of values": lambda kind: gives(makes_unchangeable, kind),
    "ready kind": lambda kind: taken(member(AnyKind(kind))),
    "setting": lambda kind: taken(member(AnyKind(int, kind()))),
    "default": lambda kind: taken(member(AnyKind(kind), kind())),
    "on a choice of a ready kind": lambda kind: taken(
        member(AnyKind(holding(kind(), as_value=False)))
    ),
}


@pytest.mark.parametrize("slots", [False, True], ids=["", "with slots"])
@pytest.mark.parametrize("base", HIDING, ids=lambda base: base.__name__)
@pytest.mark.parametrize("place", DATA_PLACES)
def test_a_data_class_on_a_class_with_room_out_of_sight_is_refused(
    place: str, base: type[object], *, slots: bool
) -> None:
    answer = DATA_PLACES[place](frozen_on(base, slots=slots))
    assert answer is False


#: Frozen data classes that keep nothing from view.
SEEN: dict[str, Callable[[], type[object]]] = {
    "plain": frozen_on,
    "with slots": lambda: frozen_on(slots=True),
    "with slots and a weak reference": lambda: frozen_on(slots=True, weakref_slot=True),
    "on a class with slots": lambda: frozen_on(slotted("tags"), slots=True),
    "on a class with no room": lambda: frozen_on(ABC),
}


@pytest.mark.parametrize("made", SEEN)
@pytest.mark.parametrize("place", DATA_PLACES)
def test_a_data_class_that_keeps_all_in_sight_is_taken(place: str, made: str) -> None:
    answer = DATA_PLACES[place](SEEN[made]())
    assert answer is True


def shy(base: type[object], held: object) -> type[Enum]:
    """An enumeration on a class that shows nothing of what it holds."""
    body = {"__slots__": (), "__iter__": lambda _: iter(())}
    return standing_on(type("Shy", (base,), body), (held,))


@pytest.mark.parametrize("base", [tuple, frozenset])
@pytest.mark.parametrize("where", WHERE)
def test_what_a_group_holds_is_asked_of_python_not_of_the_class(
    where: str, base: type[object]
) -> None:
    answer = WHERE[where](shy(base, Tagged()))
    assert not taken(answer), answer
    answer = WHERE[where](shy(base, 1))
    assert taken(answer), answer


class Tagged:
    """A value that keeps a list, and has a hash."""

    def __init__(self) -> None:
        self.tags: list[int] = []


def at_a_zone(base: type[object], name: str) -> type[Enum]:
    """An enumeration on a date or time with a zone of this name."""
    zone = timezone(timedelta(0), name)
    day = (2027, 1, 1) if base is datetime else ()
    return standing_on(base, *day, 1, 0, 0, 0, zone)


class Labelled(str):
    """A name of a class of its own, with room for more."""

    __slots__ = ("__dict__",)


def with_a_list() -> str:
    name = Labelled("x")
    name.tags = []  # type: ignore[attr-defined]  # it has room
    return name


@pytest.mark.parametrize("base", [datetime, time])
@pytest.mark.parametrize("where", WHERE)
def test_the_name_of_a_zone_under_a_choice_is_judged(
    where: str, base: type[object]
) -> None:
    answer = WHERE[where](at_a_zone(base, with_a_list()))
    assert not taken(answer), answer
    answer = WHERE[where](at_a_zone(base, "x"))
    assert taken(answer), answer


#: Values of Python's own classes that were given something changeable to keep.
GIVEN: dict[str, Callable[[], object]] = {
    "a zone's name": lambda: timezone(timedelta(0), with_a_list()),
    "a time's zone name": lambda: time(1, tzinfo=timezone(timedelta(0), with_a_list())),
    "a key's word on its safety": lambda: UUID(int=1, is_safe=[]),  # type: ignore[arg-type]
}

#: The roads on which such a value is taken as fixed.
VALUE_PLACES: dict[str, Callable[[object], bool]] = {
    "value": lambda value: gives(cannot_change, value),
    "in a tuple": lambda value: gives(cannot_change, (1, (value,))),
    "part of a data class": lambda value: gives(cannot_change, Frozen(1, value, 3)),
    "setting": lambda value: taken(member(AnyKind(int, value))),
    "default": lambda value: taken(member(AnyKind(type(value)), value)),
}


@pytest.mark.parametrize("given", GIVEN)
@pytest.mark.parametrize("place", VALUE_PLACES)
def test_what_a_value_of_python_was_given_is_asked(place: str, given: str) -> None:
    answer = VALUE_PLACES[place](GIVEN[given]())
    assert answer is False


class Marker(str):
    """A name of its own, with room in a slot and for attributes."""

    __slots__ = ("__dict__", "first")


def marker(held: object, *, in_slot: bool = False, text: str = "S") -> Marker:
    name = Marker(text)
    setattr(name, "first" if in_slot else "allowed", held)
    return name


def with_the_name(name: str) -> type[Enum]:
    return cast("type[Enum]", Enum("Size", [(name, 1)]))


def with_an_attribute_named(name: str) -> type[Enum]:
    """An enumeration whose choice has an attribute under this name."""

    class Made(Enum):
        ONE = 1

        def __init__(self, _: int) -> None:
            setattr(self, name, 1)

    return Made


def named_by_a_choice(held: object) -> type[Enum]:
    """An enumeration whose choice takes another choice as its name."""
    other = cast("type[Enum]", StrEnum("Other", [("q", "q")]))
    if held is not None:
        next(iter(other)).__dict__["allowed"] = held
    return with_the_name(cast("str", next(iter(other))))


#: Names on a choice that keep something changeable.
NAMES_THAT_CHANGE: dict[str, Callable[[], type[Enum]]] = {
    "on the name": lambda: with_the_name(marker([5])),
    "in a slot of the name": lambda: with_the_name(marker([5], in_slot=True)),
    "deep under the name": lambda: with_the_name(marker((1, ([5],)))),
    "on the name of an attribute": lambda: with_an_attribute_named(marker([5])),
    "on a choice that is the name": lambda: named_by_a_choice([5]),
}


@pytest.mark.parametrize("name", NAMES_THAT_CHANGE)
@pytest.mark.parametrize("where", WHERE)
def test_what_a_name_on_a_choice_keeps_is_judged(where: str, name: str) -> None:
    answer = WHERE[where](NAMES_THAT_CHANGE[name]())
    assert not taken(answer), answer


def second_name() -> type[Enum]:
    """Two names for one choice: the second is kept by the class alone."""
    return cast("type[Enum]", Enum("Size", [("S", 1), (marker([5], text="T"), 1)]))


#: Names on a choice that keep nothing changeable.
NAMES_THAT_STAY: dict[str, Callable[[], type[Enum]]] = {
    "a plain name": lambda: with_the_name("S"),
    "a name of its own": lambda: with_the_name(Marker("S")),
    "with a fixed attribute": lambda: with_the_name(marker((1, "a"))),
    "with a fixed slot": lambda: with_the_name(marker(1, in_slot=True)),
    "of an attribute": lambda: with_an_attribute_named(marker(1)),
    "a choice as the name": lambda: named_by_a_choice(None),
    "a second name for a choice": second_name,
}


@pytest.mark.parametrize("name", NAMES_THAT_STAY)
@pytest.mark.parametrize("where", WHERE)
def test_a_name_that_keeps_nothing_changeable_is_taken(where: str, name: str) -> None:
    answer = WHERE[where](NAMES_THAT_STAY[name]())
    assert taken(answer), answer


@pytest.mark.parametrize("where", ["choice field", "ready kind"])
@pytest.mark.parametrize("held", [[5], 5], ids=["a list", "a number"])
def test_the_name_of_a_named_combination_is_judged(where: str, held: object) -> None:
    names = [("A", 1), ("B", 2), (marker(held, text="BOTH"), 3)]
    answer = WHERE[where](cast("type[Enum]", Flag("Both", names)))
    assert taken(answer) is (held == 5), answer


def test_every_name_on_a_name_is_looked_at_and_the_value_too() -> None:
    second = Marker("S")
    second.first = 1
    second.more = [5]  # type: ignore[attr-defined]  # it has room
    attribute = marker(1)

    class Holding(Enum):
        ONE = 1

        def __init__(self, _: int) -> None:
            setattr(self, attribute, [])

    for made in (with_the_name(second), Holding):
        for where, ask in WHERE.items():
            answer = ask(made)
            claim = not taken(answer)
            assert claim, (where, answer)


class Remembered(cached_property):  # type: ignore[type-arg]  # another of the sort
    pass


def enumeration_keeping(*bases: type[object], **body: object) -> type[Enum]:
    """Make an enumeration on these bases, with these names beside its one choice."""
    body = {"ONE": "one", **body}
    names = cast("dict[str, object]", EnumType.__prepare__("Kept", (*bases, Enum)))
    for name, one in body.items():
        names[name] = one
    return cast("type[Enum]", EnumType("Kept", (*bases, Enum), names))


def worked_out() -> object:
    return cached_property(lambda _: (1,))


#: Enumerations that keep a result on a choice once it is read; read or not.
KEEPING: dict[str, Callable[[], type[Enum]]] = {
    "its own": lambda: enumeration_keeping(later=worked_out()),
    "of text": lambda: enumeration_keeping(str, later=worked_out()),
    "of another sort": lambda: enumeration_keeping(later=Remembered(lambda _: (1,))),
    "from a mixin": lambda: enumeration_keeping(
        type("Mixin", (), {"later": worked_out()}), str
    ),
    "from a mixin behind text": lambda: enumeration_keeping(
        str, type("Mixin", (), {"later": worked_out()})
    ),
    "from the base of a mixin": lambda: enumeration_keeping(
        type("Mixin", (type("Base", (), {"later": worked_out()}),), {})
    ),
}

#: The roads of a value that is given while the program runs, and of a type.
GIVEN_LATER: dict[str, Callable[[type[Enum]], bool]] = {
    "value": lambda made: gives(cannot_change, next(iter(made))),
    "in a tuple": lambda made: gives(cannot_change, (1, (next(iter(made)),))),
    "part of a data class": lambda made: gives(
        cannot_change, Frozen(1, next(iter(made)), 3)
    ),
    "type of values": lambda made: gives(makes_unchangeable, made),
}


@pytest.mark.parametrize("kept", KEEPING)
@pytest.mark.parametrize("where", [*WHERE, *GIVEN_LATER])
def test_an_enumeration_that_keeps_a_result_is_refused_wherever_it_stands(
    where: str, kept: str
) -> None:
    made = KEEPING[kept]()
    answer = (
        GIVEN_LATER[where](made) if where in GIVEN_LATER else taken(WHERE[where](made))
    )
    assert answer is False


class Looked(Enum):
    """What an enumeration may compute and keeps nothing on its choices."""

    ONE = 1

    @property
    def listed(self) -> list[int]:
        return [self.value]

    @cache  # a table of the program's own, beside the value
    def counted(self) -> list[int]:
        return [self.value]


@dataclass(frozen=True)
class LookedToo:
    one: int = 1

    @cache  # noqa: B019  # the same table beside a data class
    def counted(self) -> list[int]:
        return [self.one]


@pytest.mark.parametrize("where", [*WHERE, *GIVEN_LATER])
def test_what_keeps_nothing_on_a_choice_is_taken(where: str) -> None:
    gives(Looked.ONE.counted)
    answer = (
        GIVEN_LATER[where](Looked)
        if where in GIVEN_LATER
        else taken(WHERE[where](Looked))
    )
    assert answer is True
    claim = gives(makes_unchangeable, LookedToo)
    assert claim is True


def name_class(*bases: type[object], **body: object) -> type[str]:
    """A class of names on these bases, with this beside its text."""
    return cast("type[str]", type("Named", (*bases, str), body))


#: Classes of names that keep a result once it is read; it was never read.
LAZY_NAMES: dict[str, Callable[[], str]] = {
    "its own": lambda: name_class(later=worked_out())("S"),
    "from a mixin": lambda: name_class(type("Mixin", (), {"later": worked_out()}))("S"),
    "from the base of a mixin": lambda: name_class(
        type("Mixin", (type("Base", (), {"later": worked_out()}),), {})
    )("S"),
    "of another sort": lambda: name_class(later=Remembered(lambda _: (1,)))("S"),
    "from a mixin behind text": lambda: cast(
        "type[str]",
        type("Named", (str, type("Mixin", (), {"later": worked_out()})), {}),
    )("S"),
    "a choice that keeps": lambda: cast(
        "str", next(iter(enumeration_keeping(str, later=worked_out())))
    ),
}


def ask(road: str, made: type[Enum]) -> bool:
    return GIVEN_LATER[road](made) if road in GIVEN_LATER else taken(WHERE[road](made))


@pytest.mark.parametrize("name", LAZY_NAMES)
@pytest.mark.parametrize("road", [*WHERE, *GIVEN_LATER])
def test_a_name_that_could_keep_a_result_is_refused(road: str, name: str) -> None:
    answer = ask(road, with_the_name(LAZY_NAMES[name]()))
    assert answer is False


#: The roads that look at all that a choice keeps at a declaration.
DECLARED = [*WHERE, "type of values"]


@pytest.mark.parametrize(
    "name", [one for one in LAZY_NAMES if one != "a choice that keeps"]
)
@pytest.mark.parametrize("road", DECLARED)
def test_the_name_of_an_attribute_that_could_keep_a_result_is_refused(
    road: str, name: str
) -> None:
    answer = ask(road, with_an_attribute_named(LAZY_NAMES[name]()))
    assert answer is False


#: Names that could keep nothing which can't be seen.
UNKEEPING: dict[str, Callable[[], str]] = {
    "plain": lambda: "S",
    "a class of its own": lambda: Marker("S"),
    "with a property": lambda: name_class(later=property(lambda _: [1]))("S"),
    "with slots alone": lambda: name_class(__slots__=())("S"),
}


@pytest.mark.parametrize("name", UNKEEPING)
@pytest.mark.parametrize("road", [*WHERE, *GIVEN_LATER])
def test_a_name_that_keeps_nothing_unseen_is_taken(road: str, name: str) -> None:
    for made in (with_the_name, with_an_attribute_named):
        answer = ask(road, made(UNKEEPING[name]()))
        claim = answer is True
        assert claim, made.__name__


def under_a_key(held: object, depth: int, *, in_slot: bool = False) -> Marker:
    """A name that keeps ``held`` on the name of its attribute, so many names down."""
    name = marker(held, in_slot=in_slot)
    for _ in range(depth):
        over = Marker("S")
        setattr(over, name, 1)
        name = over
    return name


def in_a_ring(held: object) -> Marker:
    """Two names, each the name of an attribute of the other; one keeps ``held``."""

    class Counting(Marker):
        asked: ClassVar[list[str]] = []

        @override
        def __getattribute__(self, attribute: str) -> object:
            Counting.asked.append(attribute)
            if len(Counting.asked) > PATIENCE:
                raise RuntimeError(attribute)
            return super().__getattribute__(attribute)

    one, two = Counting("one"), Counting("two")
    setattr(one, two, 1)
    setattr(two, one, held)
    return one


#: How the names that a name keeps are reached, with what stands there.
UNDER_KEYS: dict[str, Callable[[object], Marker]] = {
    "one name down": lambda held: under_a_key(held, 1),
    "three names down": lambda held: under_a_key(held, 3),
    "in a slot, two names down": lambda held: under_a_key(held, 2, in_slot=True),
    "round a ring": in_a_ring,
}


@pytest.mark.parametrize("held", [[5], 5], ids=["a list", "a number"])
@pytest.mark.parametrize("under", UNDER_KEYS)
@pytest.mark.parametrize("road", DECLARED)
def test_the_names_of_attributes_are_judged_at_every_depth(
    road: str, under: str, held: object
) -> None:
    for made in (with_the_name, with_an_attribute_named):
        answer = ask(road, made(UNDER_KEYS[under](held)))
        claim = answer is (held == 5)
        assert claim, made.__name__


@pytest.mark.parametrize("name", [one for one in LAZY_NAMES if "choice" not in one])
@pytest.mark.parametrize("road", DECLARED)
def test_a_name_under_a_name_that_could_keep_a_result_is_refused(
    road: str, name: str
) -> None:
    over = Marker("S")
    setattr(over, LAZY_NAMES[name](), 1)
    answer = ask(road, with_the_name(over))
    assert answer is False


@pytest.mark.parametrize("held", [[5], 5], ids=["a list", "a number"])
def test_the_names_on_a_data_class_are_read_by_the_same_step(held: object) -> None:
    value = Frozen(1, 2, 3)
    object.__setattr__(value, marker(held), 1)
    claim = gives(cannot_change, value) is (held == 5)
    assert claim


@pytest.mark.parametrize("held", [[5], 5], ids=["a list", "a number"])
@pytest.mark.parametrize("road", DECLARED)
def test_the_given_name_is_read_beside_the_name_of_an_attribute(
    road: str, held: object
) -> None:
    made = with_the_name(marker(held))
    setattr(next(iter(made)), marker(1), 1)
    answer = ask(road, made)
    claim = answer is (held == 5)
    assert claim


class Slot(Structure):
    """One entry of the table from which Python makes a class in C."""

    _fields_: ClassVar = [("slot", c_int), ("pfunc", c_void_p)]


class Spec(Structure):
    _fields_: ClassVar = [
        ("name", c_char_p),
        ("basicsize", c_int),
        ("itemsize", c_int),
        ("flags", c_uint),
        ("slots", POINTER(Slot)),
    ]


def text_with_room() -> type[str]:
    """Make a class of text in C with room of its own, as ``numpy.str_`` has."""
    make = pythonapi.PyType_FromSpecWithBases
    make.restype = py_object
    make.argtypes = [POINTER(Spec), py_object]
    size = str.__basicsize__ + tuple.__itemsize__
    may_be_a_base = 1 << 10
    spec = Spec(b"tests.Roomy", size, 0, may_be_a_base, (Slot * 1)())
    return cast("type[str]", make(byref(spec), (str,)))


ROOMY = text_with_room()


@pytest.mark.parametrize("road", [*WHERE, *GIVEN_LATER])
def test_a_name_with_room_out_of_sight_is_refused(road: str) -> None:
    for name, fixed in ((ROOMY("S"), False), ("S", True)):
        answer = ask(road, with_the_name(name))
        claim = answer is fixed
        assert claim, type(name).__name__


@pytest.mark.parametrize("road", DECLARED)
def test_an_attribute_name_with_room_out_of_sight_is_refused(road: str) -> None:
    answer = ask(road, with_an_attribute_named(ROOMY("S")))
    assert answer is False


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
    if gives(holds_only_fixed, Marked.ONE) is not False:
        wrong.append("_VALUE_ is the program's own, and judged like the rest")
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


def test_a_result_that_a_choice_kept_is_judged_when_declared() -> None:
    class Reckoning(Enum):
        ONE = 1

        @cached_property
        def listed(self) -> list[int]:
            return [self.value]

    answer = said(ChoiceField, choices=Reckoning)
    claim = answer == REFUSED
    assert claim, answer
    claim = Reckoning.ONE.listed == [1]
    assert claim
    answer = said(ChoiceField, choices=Reckoning)
    claim = answer == REFUSED
    assert claim, answer


def test_a_part_with_an_underscore_need_not_be_compared() -> None:
    @dataclass(frozen=True)
    class Quiet:
        a: int = 1
        _seen: int = field(default=0, compare=False)

    claim = gives(cannot_change, Quiet())
    assert claim is True


class ByName(type):
    """A class of a program that takes any class of its name for itself."""

    @override
    def __eq__(cls, other: object) -> bool:
        return isinstance(other, type) and cls.__name__ == other.__name__

    @override
    def __hash__(cls) -> int:
        return hash(cls.__name__)


class EnumByName(ByName, EnumType):
    """The same for an enumeration."""


def by_name(name: str, *bases: type[object], **body: object) -> type[object]:
    """Make a class of a program that compares by name, under a known name."""
    return ByName(name, bases, dict(body))


def one_of_a(name: str, **holds: object) -> object:
    """Give a value of such a class, which holds a list."""
    one = by_name(name)()
    for under, what in {**holds, "tags": []}.items():
        setattr(one, under, what)
    return one


#: Python's classes that are looked up, each with what is read from a value of one.
LOOKED_UP: dict[str, dict[str, object]] = {
    "str": {},
    "tuple": {},
    "complex": {},
    "UUID": {"int": 1, "is_safe": None},
    "timezone": {"utcoffset": lambda _: None, "tzname": lambda _: None},
    "datetime": {"tzinfo": None},
    "time": {"tzinfo": None},
    "Spelling": {},
    "Said": {"basic": 1},
    "Enum": {},
}


@pytest.mark.parametrize("name", LOOKED_UP)
def test_a_value_of_a_class_only_named_like_one_is_judged(name: str) -> None:
    claim = gives(cannot_change, one_of_a(name, **LOOKED_UP[name])) is False
    assert claim


def own_cached_property() -> type[object]:
    """Make a program's own class with the name of Python's ``cached_property``."""

    def keeps(self: object, ask: object) -> None:
        vars(self)["ask"] = ask

    def answers(self: object, one: object, _: object = None) -> object:
        return self if one is None else vars(self)["ask"]

    return by_name("cached_property", __init__=keeps, __get__=answers)


def beside_its_own_cached_property() -> None:
    later = cast("Callable[[object], object]", own_cached_property())

    class State(Enum):
        OPEN = [1]  # noqa: RUF012  # a list, which has to be refused
        label = later(lambda _: "open")

    answer = said(ChoiceField, choices=State)
    claim = answer == REFUSED
    assert claim, answer


def on_a_list_named_str() -> None:
    made = standing_on(by_name("str", list), made_by=EnumByName)
    claim = gives(holds_only_fixed, next(iter(made))) is False
    assert claim


def carried_by_one_named_frozenset() -> None:
    marked = by_name("frozenset", __iter__=lambda _: iter(()))()
    vars(marked)["tags"] = 1
    held = gives(carried, marked)
    claim = gives(eq, held, {"tags": 1})
    assert claim, held


def type_named_str() -> None:
    claim = gives(makes_unchangeable, by_name("str")) is False
    assert claim
    claim = gives(makes_unchangeable, by_name("Enum")) is False
    assert claim


def zone_named_timezone() -> tzinfo:
    """Give a zone that is a choice, of a class that compares by name."""
    bases: tuple[type, ...] = (tzinfo, Enum)
    body = EnumByName.__prepare__("timezone", bases)
    body["ONE"] = ()
    made = cast("type[Enum]", EnumByName("timezone", bases, body))
    zone = next(iter(made))
    # Its value is a fixed one, so that the choice itself is judged as staying.
    vars(zone)["_value_"] = 1
    return cast("tzinfo", zone)


def a_time_in_such_a_zone() -> None:
    zone = zone_named_timezone()
    claim = gives(cannot_change, zone) is True
    assert claim
    moment = datetime(2026, 1, 1, tzinfo=zone)
    claim = gives(cannot_change, moment) is False
    assert claim


def a_choice_of_a_time_in_such_a_zone() -> None:
    made = standing_on(datetime, 2026, 1, 1, 0, 0, 0, 0, zone_named_timezone())
    claim = gives(holds_only_fixed, next(iter(made))) is False
    assert claim


def under_a_base_named_str() -> None:
    base = by_name("str", later=cached_property(lambda _: []))
    data = make_dataclass("Data", [], bases=(base,), frozen=True)
    claim = gives(cannot_change, data()) is False
    assert claim


def a_mark_named_as_a_slot() -> None:
    mark = by_name("member_descriptor")()
    data = make_dataclass("Data", [], namespace={"mark": mark}, frozen=True)
    vars(mark)["__objclass__"] = data
    claim = gives(cannot_change, data()) is True
    assert claim


def a_slot_borrowed_from_a_namesake() -> None:
    first = by_name("Data", __slots__=("held",))
    second = by_name("Data", borrowed=vars(first)["held"])
    claim = gives(cannot_change, dataclass(frozen=True)(second)()) is True
    assert claim


def a_namesake_as_the_class_of_a_choice() -> None:
    class Marked(Enum):
        ONE = 1

    vars(Marked.ONE)["__objclass__"] = by_name("Marked")
    claim = gives(holds_only_fixed, Marked.ONE) is False
    assert claim


def under_a_name_of_a_class_named_str() -> None:
    name = cast("Callable[[str], str]", by_name("str", str))("extra")
    vars(name)["tags"] = []
    one = Frozen(1, 1, 1)
    vars(one)[name] = 1
    claim = gives(cannot_change, one) is False
    assert claim


def a_choice_named_by_a_class_named_str() -> None:
    class Marked(Enum):
        ONE = 1

    kind = by_name("str", str, later=cached_property(lambda _: []))
    vars(Marked.ONE)["_name_"] = cast("Callable[[str], str]", kind)("ONE")
    claim = gives(cannot_change, Marked.ONE) is False
    assert claim


def beside_a_mark_of_its_own_cached_property() -> None:
    mark = cast("Callable[[object], object]", own_cached_property())(lambda _: 1)
    data = make_dataclass("Data", [], namespace={"label": mark}, frozen=True)
    claim = gives(cannot_change, data()) is True
    assert claim


def a_choice_stays(base: type[object], *built: object) -> None:
    """Judge a choice on classes that are only named like Python's: it stays."""
    made = standing_on(base, *built, made_by=EnumByName)
    claim = gives(cannot_change, next(iter(made))) is True
    assert claim


def on_a_class_named_tuple() -> None:
    a_choice_stays(by_name("tuple"))


def a_day_on_a_class_named_tuple() -> None:
    a_choice_stays(ByName("Under", (by_name("tuple"), datetime), {}), 2026, 1, 1)


def an_hour_on_a_class_named_datetime() -> None:
    a_choice_stays(ByName("Under", (by_name("datetime"), time), {}), 1)


#: Each further place where a class is looked up, with one that compares by name.
NAMESAKES = (
    beside_its_own_cached_property,
    on_a_list_named_str,
    carried_by_one_named_frozenset,
    type_named_str,
    a_time_in_such_a_zone,
    a_choice_of_a_time_in_such_a_zone,
    under_a_base_named_str,
    a_mark_named_as_a_slot,
    a_slot_borrowed_from_a_namesake,
    a_namesake_as_the_class_of_a_choice,
    under_a_name_of_a_class_named_str,
    a_choice_named_by_a_class_named_str,
    beside_a_mark_of_its_own_cached_property,
    on_a_class_named_tuple,
    a_day_on_a_class_named_tuple,
    an_hour_on_a_class_named_datetime,
)


@pytest.mark.parametrize("case", NAMESAKES, ids=lambda case: case.__name__)
def test_a_class_only_named_like_one_is_not_it(case: Callable[[], None]) -> None:
    case()
