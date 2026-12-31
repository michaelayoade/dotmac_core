"""Every small written type and every limit: what says too little, what is outside.

A written type is built from a description. It says too little exactly if the paper
says so of the whole, or some part of it, however deep, is one that is gone.
"""

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from itertools import permutations, product
from operator import eq
from typing import (  # noqa: UP035  # one of them is the old way of saying a tuple
    Generic,
    Literal,
    Tuple,
    TypeVar,
    final,
    override,
)
from weakref import proxy

from apart import apart, authored, gives, namesake, said, several, twice
from fixed import again, read, told_apart

from dotmac_core.fields import (
    Accepted,
    FieldType,
    IsMissing,
    IsNull,
    Rejected,
    TooLarge,
    TooSmall,
    WrongType,
    before_brackets,
    check_order,
    derives,
    in_brackets,
    named,
    needs_brackets,
    outside,
    shown,
)
from dotmac_core.integer_field import IntegerField

T = TypeVar("T")


class Box(Generic[T]):  # noqa: UP046  # the old way, for both versions
    pass


class Told:
    """What says what is between its brackets."""

    def __init__(self, *parts: object) -> None:
        self.__args__ = parts


class Gone:
    """What says something that is no tuple: it says no type."""

    __args__: list[object] = []  # noqa: RUF012


#: Each with whether it says what is inside its values.
TYPES: dict[str, tuple[Callable[[], object], bool]] = {
    "tuple": (lambda: tuple, False),
    "Tuple": (lambda: Tuple, False),  # noqa: UP006  # the other way of saying it
    "empty tuple": (lambda: tuple[()], True),
    "pair": (lambda: tuple[int, str], True),
    "set": (lambda: frozenset, False),
    "set of": (lambda: frozenset[int], True),
    "int": (lambda: int, True),
    "open box": (lambda: Box, False),
    "box": (lambda: Box[int], True),
    "generic box": (lambda: Box[T], False),
}


def same_objects(answer: object, parts: list[object]) -> bool:
    if type(answer) is not tuple or len(answer) != len(parts):
        return False
    return all(one is other for one, other in zip(answer, parts, strict=True))


def test_every_written_type_and_every_part_that_is_gone() -> None:
    wrong = [
        label
        for label, (made, says) in TYPES.items()
        if gives(needs_brackets, made()) is not (not says)
    ]
    for place, deep in product(range(3), (False, True)):
        parts: list[object] = [int, str, bytes]
        parts[place] = Told(int, Gone()) if deep else Gone()
        if gives(needs_brackets, Told(*parts)) is not True:
            wrong.append(f"gone {place} {deep}")
        parts[place] = Told(int, str) if deep else int
        if gives(needs_brackets, Told(*parts)) is not False:
            wrong.append(f"told {place} {deep}")
        if not same_objects(gives(in_brackets, Told(*parts)), parts):
            wrong.append(f"parts {place} {deep}")
    once = Told(int)
    if gives(needs_brackets, Told(once, once, once)) is not False:
        wrong.append("twice")
    assert not wrong, wrong


def test_every_pair_of_limits_and_every_value() -> None:
    limits = (None, 2, 4)
    wrong = []
    for minimum, maximum, value in product(limits, limits, range(1, 6)):
        if minimum is not None and maximum is not None and maximum < minimum:
            answer = said(check_order, minimum, maximum)
            if answer != "DefinitionError: maximum: is below minimum":
                wrong.append((minimum, maximum, answer))
            continue
        if said(check_order, minimum, maximum) != "made":
            wrong.append((minimum, maximum))
        expected = several()
        if minimum is not None and value < minimum:
            expected = several((TooSmall, apart(minimum)))
        elif maximum is not None and value > maximum:
            expected = several((TooLarge, apart(maximum)))
        if apart(gives(outside, value, minimum, maximum)) != expected:
            wrong.append((minimum, maximum, value))
    assert not wrong, wrong[:3]


@final
@dataclass(frozen=True, slots=True)
class Plain(FieldType[int, WrongType]):
    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[WrongType]:
        return Accepted(1)


@final
@dataclass(frozen=True, slots=True)
class OfText(FieldType[str | None, WrongType]):
    @property
    @override
    def value_type(self) -> type[str]:
        return str

    @override
    def validate(self, value: object) -> Accepted[str] | Rejected[WrongType]:
        return Accepted("a")


@final
@dataclass(frozen=True, slots=True)
class OfEither(FieldType[int | str, WrongType]):
    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[WrongType]:
        return Accepted(1)


@final
@dataclass(frozen=True, slots=True)
class OfBoxes(FieldType[tuple[int, str], WrongType]):
    @property
    @override
    def value_type(self) -> type[object]:
        return tuple

    @override
    def validate(
        self, value: object
    ) -> Accepted[tuple[int, str]] | Rejected[WrongType]:
        return Rejected((WrongType(),))


def test_what_each_kind_writes_and_how_a_name_is_shown() -> None:
    written = {
        "plain": (Plain(), int),
        "nullable": (OfText(), str),
        "either": (OfEither(), int | str),
        "pair": (OfBoxes(), tuple[int, str]),
    }
    wrong = []
    for label, (kind, expected) in written.items():
        answer = read(kind, "written_type")
        if type(answer) is not type(expected) or answer != expected:
            wrong.append((label, answer))
    names = (("a", "a"), (None, "None"), (7, "7"), (10**5000, "int"), ([], "list"))
    for name, text in names:
        if apart(gives(shown, name)) != apart(text):
            wrong.append(type(name).__name__)
    assert not wrong, wrong


def test_faults_and_answers_differ_in_one_part() -> None:
    told_apart(
        *gives(twice, partial(TooSmall, 1), partial(TooSmall, 2), partial(TooLarge, 1))
    )
    told_apart(*gives(twice, partial(TooLarge, 1), partial(TooLarge, 2)))
    told_apart(*gives(twice, partial(Accepted, "a"), partial(Accepted, "ab")))
    told_apart(
        *gives(
            twice,
            partial(Rejected, (gives(IsNull),)),
            partial(Rejected, (gives(IsMissing),)),
            partial(Rejected, ()),
            partial(Rejected, (gives(IsNull), gives(IsNull))),
            partial(Accepted, (gives(IsNull),)),
        )
    )
    for one, other in permutations((IsNull, IsMissing, WrongType), 2):
        told_apart(*gives(twice, one, other))


def test_a_limit_is_refused_each_time() -> None:
    again(
        "DefinitionError: maximum: is below minimum",
        partial(check_order, 3, 2),
        partial(check_order, 2, 3),
    )
    wrong = []
    for _ in range(3):
        if gives(needs_brackets, tuple) is not True:
            wrong.append("tuple")
        if gives(needs_brackets, int) is not False:
            wrong.append("int")
    assert not wrong, wrong


def test_classes_that_only_look_like_those_that_are_said() -> None:
    wrong = []
    for name, base in (("tuple", tuple), ("frozenset", frozenset)):
        if gives(needs_brackets, namesake(base)) is not False:
            wrong.append((name, "says all"))
    if gives(needs_brackets, authored("Empty", __origin__=tuple, __args__=())()):
        wrong.append("nothing inside is said")
    look = authored("tuple", tuple)((int,))
    wrong += [
        (part, "says no type")
        for part in ("__args__", "__parameters__")
        if gives(needs_brackets, authored("Odd", **{part: look})()) is not True
    ]
    number = namesake(int)(7)
    if apart(gives(shown, number)) != apart("int"):
        wrong.append("an author's number is told by its class")
    if apart(gives(named, authored("Nameless", __name__="")())) != apart(""):
        wrong.append("an empty name is a name")
    other = authored("FieldType")
    if gives(derives, int, other) or gives(derives, other, FieldType):
        wrong.append("derives by the name")
    assert not wrong, wrong


@dataclass(frozen=True)
class Held:
    at: int = 1


Held.__name__ = "object"
Unsaid = authored("NoneType")


class Spoken[T](FieldType[T, WrongType]):
    """A field that is only asked how its type is written."""

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Rejected[WrongType]:
        return Rejected((WrongType(),))


class Empty(Spoken[tuple[()]]):
    """A field of the tuple with nothing inside."""


class Named(Spoken[Held]):
    """A field whose class is named like the one that says nothing."""


class Either(Spoken[Held | Unsaid]):
    """A field whose second class is named like null."""


def test_what_a_field_says_of_its_type_is_taken_as_said() -> None:
    wrong = []
    for kind, expected in (
        (Empty, tuple[()]),
        (Named, Held),
        (Either, Held | Unsaid),
    ):
        said_type = gives(getattr, kind(), "written_type")
        if said_type != expected:
            wrong.append((kind.__name__, said_type))
    assert not wrong, wrong


def test_a_class_without_a_truth_between_brackets() -> None:
    class Untrue(type):
        def __bool__(cls) -> bool:
            msg = "a column is neither true nor false"
            raise TypeError(msg)

    class Column[T](metaclass=Untrue):
        pass

    claim = gives(needs_brackets, Column[int])
    assert claim is False


class Labelled[T]:
    """Another author's generic base: it says a type, and is no field."""


class Twice[T]:
    """A second one."""


class Pair(Spoken[tuple[int, int]]):
    """A field written with two whole numbers."""


class Leads(Spoken[tuple[int, int]], Labelled[tuple[str, str]], Twice[str]):
    """The field base first."""


class Between(Labelled[tuple[str, str]], Spoken[tuple[int, int]], Twice[str]):
    """The field base in the middle."""


class Follows(Labelled[tuple[str, str]], Twice[str], Spoken[tuple[int, int]]):
    """The field base last."""


def test_the_type_is_that_of_the_field_among_all_bases() -> None:
    for kind in (Pair, Leads, Between, Follows):
        answer = gives(getattr, kind(), "written_type")
        assert answer == tuple[int, int], (kind.__name__, answer)


class Bystander:
    """A base that says no type."""


class Choice(Spoken[Literal[1]]):
    """Written as one value."""


class Both(Spoken[int | str | None]):
    """Two classes and null."""


class Within(Spoken[tuple[int, type(None)]]):
    """A tuple with null inside."""


class Anything(Spoken[object]):
    """Written as anything."""


class Open[T](Spoken[T]):
    """Written as what is not said yet."""


class Mixed(Bystander, Spoken[tuple[int, int]]):
    """A plain base before the field."""


def test_what_is_written_on_each_side_of_each_condition() -> None:
    wrong = []
    for kind, expected in (
        (Choice, Literal[1]),
        (Both, int | str | None),
        (Within, tuple[int, type(None)]),
        (Anything, int),
        (Open, int),
        (Mixed, tuple[int, int]),
    ):
        answer = gives(getattr, kind(), "written_type")
        if answer != expected:
            wrong.append((kind.__name__, answer))
    assert not wrong, wrong


def test_a_field_says_whether_it_accepts() -> None:
    one = gives(IntegerField, maximum=3)
    claim = gives(one.accepts, 3)
    assert claim is True
    claim_2 = gives(one.accepts, 4)
    assert claim_2 is False


class Failing:
    """Another author's object that fails when it is asked anything."""

    @property
    def __args__(self) -> object:
        msg = "args"
        raise RuntimeError(msg)

    @property
    def __origin__(self) -> object:
        msg = "origin"
        raise RuntimeError(msg)

    @property
    def __name__(self) -> str:
        msg = "name"
        raise RuntimeError(msg)


class Dead:
    pass


def test_only_what_is_gone_is_taken_as_saying_nothing() -> None:
    gone = proxy(Dead())
    claim = gives(eq, gives(named, gone), "ProxyType")
    assert claim
    claim_2 = gives(before_brackets, gone)
    assert claim_2 is None
    claim_3 = gives(eq, gives(in_brackets, gone), ())
    assert claim_3
    claim_4 = gives(needs_brackets, gone)
    assert claim_4 is True
    for call, words in (
        (named, "name"),
        (before_brackets, "origin"),
        (in_brackets, "args"),
        (needs_brackets, "args"),
    ):
        again(
            f"RuntimeError: {words}",
            partial(call, Failing()),
            partial(call, int),
        )
    claim_5 = apart(gives(named, object()))
    assert claim_5 == apart("object")
    odd = authored("Odd", __args__=1)
    claim_6 = gives(needs_brackets, odd)
    assert claim_6 is False


class Empties(type):
    def __len__(cls) -> int:
        return 0


def test_a_base_that_counts_as_nothing_is_still_a_base() -> None:
    base = Empties("Catalogue", (), {})
    heir = Empties("Shelf", (base,), {})
    claim = gives(derives, heir, base)
    assert claim is True


def test_a_type_that_is_gone_is_said_and_a_fault_comes_through() -> None:
    kept = Dead()
    gone = proxy(kept)

    class Lost(Spoken[gone]):
        """Written as what is gone by now."""

    del kept
    claim = gives(lambda: Lost().written_type is gone)
    assert claim is True

    class Broken(Spoken[Failing()]):
        """Written as what fails when it is read."""

    words = "RuntimeError: args"
    again(
        words,
        partial(getattr, Broken(), "written_type"),
        partial(getattr, Pair(), "written_type"),
    )
