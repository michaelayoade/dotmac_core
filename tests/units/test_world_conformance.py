"""Every small set of examples of a kind that breaks the rules in chosen ways.

The expected list comes from the labels of the examples: each says which rule the
kind breaks for it. The order of the lines isn't promised, so the lists are
compared sorted, and none may stand twice.
"""

import builtins
import signal
from collections.abc import Callable, Iterator
from dataclasses import InitVar, dataclass, field, is_dataclass
from datetime import date
from functools import partial
from inspect import currentframe
from itertools import product
from operator import contains, eq, ne
from types import FrameType
from typing import ClassVar, final, override
from uuid import UUID, SafeUUID

import pytest
from apart import apart, gives, several

#: The two large worlds ask once; what a kind breaks is asked twice in the others.
from fixed import again, read
from fixed import gives as once

from dotmac_core.boolean_field import BooleanField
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
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.text_field import TextField


@dataclass(frozen=True)
class Box:
    part: object
    extra: object = 0


class Host:
    lenient: ClassVar[bool] = False


# Good values: what the kind does with each, by its part.
GOOD = {"fine": Box(1), "also": Box(2), "lax": Box(8), "lost": Box(20)}
GOOD |= {"changed": Box(5), "movable": Box([1]), "both": Box(7), "cracked": Box(9)}
GOOD_SAYS = {"fine": (), "also": (), "lost": ("refused",), "changed": ("changed",)}
GOOD_SAYS |= {
    "movable": ("can change",),
    "lax": ("accepted with something else inside",),
    "both": ("changed", "accepted with something else inside"),
    "cracked": ("refused", "accepted with something else inside"),
}
# Wrong values: what the kind does with each.
WRONG = {"refused": Box(30), "taken": Box(3), "bare": Box(31), "loose": Box(32)}
WRONG |= {"other": Box(33)}
WRONG_SAYS = {"refused": "", "taken": "accepted", "other": ""}
WRONG_SAYS |= {"bare": "refused without a fault", "loose": "a fault that can change"}


@final
@dataclass(frozen=True, slots=True)
class Boxes(FieldType[Box, object]):
    """Honest but for the parts that the labels name."""

    name: str = ""

    @property
    @override
    def value_type(self) -> type[Box]:
        return Box

    @override
    def validate(  # noqa: C901, PLR0911  # one line for each label
        self, value: object
    ) -> Accepted[Box] | Rejected[object]:
        if value is MISSING:
            return Rejected((IsMissing(),))
        if value is None:
            return Rejected((IsNull(),))
        if type(value) is not Box:
            return Rejected((WrongType(),))
        part = value.part
        if type(part) is list and value.extra == 0:
            return Accepted(value)
        if type(part) is not int or (part == 20) or part >= 30:
            if part == 31:
                return Rejected(())
            if part == 32:
                return Rejected([WrongType()])
            return Rejected((WrongType(),))
        if self.name == "strict" and part == 2:
            return Rejected((WrongType(),))
        if part == 9 and value.extra == 0:
            return Rejected((WrongType(),))
        if value.extra != 0 and not (part in (7, 8, 9) or Host.lenient):
            return Rejected((WrongType(),))
        if part in (5, 7):
            return Accepted(Box(6))
        return Accepted(value)


def same(answer: object, lines: set[str]) -> bool:
    """Every line once, whatever the order."""
    return type(answer) is tuple and sorted(answer) == sorted(lines)


def reckoned(goods: tuple[str, ...], wrongs: tuple[str, ...]) -> set[str]:
    found = set()
    for number, label in enumerate(goods, 1):
        found |= {f"good value {number}: {said}" for said in GOOD_SAYS[label]}
    for number, label in enumerate(wrongs, 1):
        if WRONG_SAYS[label]:
            found.add(f"wrong value {number}: {WRONG_SAYS[label]}")
    return found


def run(goods: tuple[str, ...], wrongs: tuple[str, ...]) -> tuple[str, ...]:
    return gives(
        problems,
        Boxes(),
        good=tuple(GOOD[one] for one in goods),
        wrong=tuple(WRONG[one] for one in wrongs),
    )


def test_every_three_good_values() -> None:
    wrong = []
    for goods in product(GOOD, repeat=3):
        answer = once(run, goods, ("refused",))
        if not same(answer, reckoned(goods, ("refused",))):
            wrong.append((goods, answer))
    assert not wrong, wrong[:3]


def test_every_three_wrong_values_and_each_two_of_both() -> None:
    wrong = []
    for wrongs in product(WRONG, repeat=3):
        answer = once(run, ("fine",), wrongs)
        if not same(answer, reckoned(("fine",), wrongs)):
            wrong.append((wrongs, answer))
    for goods, wrongs in product(product(GOOD, repeat=2), product(WRONG, repeat=2)):
        answer = once(run, goods, wrongs)
        if not same(answer, reckoned(goods, wrongs)):
            wrong.append((goods, wrongs, answer))
    assert not wrong, wrong[:3]


FOREIGN = (object, False, True, 0, 1, 0.0, 1.0, "", b"", ())


@final
@dataclass(frozen=True, slots=True)
class Takes(FieldType[Box, object]):
    """Takes one thing of another class, or says it is missing for it."""

    which: int
    how: str

    @property
    @override
    def value_type(self) -> type[Box]:
        return Box

    @override
    def validate(self, value: object) -> Accepted[Box] | Rejected[object]:
        one = FOREIGN[self.which]
        hit = self.how in ("taken", "named") and (
            type(value) is object
            if one is object
            else type(value) is type(one) and value == one
        )
        if hit and self.how == "taken":
            return Accepted(value)
        if value is MISSING:
            return Rejected((WrongType(),) if self.how == "nothing" else (IsMissing(),))
        if value is None:
            return Rejected((WrongType(),) if self.how == "null" else (IsNull(),))
        if hit:
            return Rejected((IsNull(),))
        return Boxes().validate(value)


def test_every_thing_of_another_class_and_what_is_not_there() -> None:
    wrong = []
    for which, how in product(range(len(FOREIGN)), ("taken", "named")):
        one = FOREIGN[which]
        name = "object" if one is object else type(one).__name__
        answer = gives(problems, Takes(which, how), good=(Box(1),), wrong=(Box(30),))
        if gives(ne, answer, (f"{name}: WrongType is expected",)):
            wrong.append((which, how, answer))
    for how, label in (("nothing", "nothing given"), ("null", "null")):
        fault = "IsMissing" if how == "nothing" else "IsNull"
        answer = gives(problems, Takes(0, how), good=(Box(1),), wrong=(Box(30),))
        if gives(ne, answer, (f"{label}: {fault} is expected",)):
            wrong.append((how, answer))
    assert not wrong, wrong[:3]


def test_a_broken_rule_and_examples_that_are_not_shown() -> None:
    wrong = []
    shown = product(range(len(FOREIGN)), ((), (Box(1),)), ((), (Box(30),)))
    for which, goods, wrongs in shown:
        one = FOREIGN[which]
        name = "object" if one is object else type(one).__name__
        lines = {f"{name}: WrongType is expected"}
        lines |= set() if goods else {"no good value is shown"}
        lines |= set() if wrongs else {"no wrong value is shown"}
        answer = gives(problems, Takes(which, "taken"), good=goods, wrong=wrongs)
        if not same(answer, lines):
            wrong.append((which, len(goods), len(wrongs), answer))
    for how, line in (
        ("nothing", "nothing given: IsMissing is expected"),
        ("null", "null: IsNull is expected"),
    ):
        answer = gives(problems, Takes(0, how), good=(), wrong=())
        lines = {line, "no good value is shown", "no wrong value is shown"}
        if not same(answer, lines):
            wrong.append((how, answer))
    assert not wrong, wrong[:3]


def test_a_value_of_its_own_class_is_not_called_foreign() -> None:
    for goods, wrongs, lines in (
        ((1,), ("x",), set()),
        ((1,), (), {"no wrong value is shown"}),
        ((), ("x",), {"no good value is shown"}),
        ((), (), {"no good value is shown", "no wrong value is shown"}),
    ):
        answer = gives(problems, gives(IntegerField), good=goods, wrong=wrongs)
        assert same(answer, lines), (goods, wrongs, answer)


@final
@dataclass(frozen=True, slots=True)
class TakesAll(FieldType[Box, object]):
    """Takes every whole number, several foreign values of one class."""

    @property
    @override
    def value_type(self) -> type[Box]:
        return Box

    @override
    def validate(self, value: object) -> Accepted[Box] | Rejected[object]:
        if type(value) is int:
            return Accepted(value)
        return Boxes().validate(value)


def test_lines_that_are_alike_stand_once() -> None:
    answer = gives(problems, TakesAll(), good=(Box(1),), wrong=(Box(30),))
    assert same(answer, {"int: WrongType is expected"}), answer


@dataclass(frozen=True)
class Three:
    one: object
    two: object
    three: object


@final
@dataclass(frozen=True, slots=True)
class Lenient(FieldType[tuple[int, int, int], object]):
    """Three whole numbers; maybe one place takes anything, or it may be longer."""

    place: int
    form: type

    @property
    @override
    def value_type(self) -> type[object]:
        return self.form

    @property
    @override
    def written_type(self) -> type[object]:
        return tuple[int, int, int] if self.form is tuple else self.form

    @override
    def validate(self, value: object) -> Accepted[object] | Rejected[object]:
        if value is MISSING:
            return Rejected((IsMissing(),))
        if value is None:
            return Rejected((IsNull(),))
        if type(value) is not self.form:
            return Rejected((WrongType(),))
        if type(value) is Three:
            parts = (value.one, value.two, value.three)
        else:
            parts = value[:3] if self.place == 3 else value
        fits = len(parts) == 3 and all(
            type(part) is int or at == self.place for at, part in enumerate(parts)
        )
        return Accepted(value) if fits else Rejected((WrongType(),))


def test_each_part_of_three_is_tried_in_a_tuple_and_a_data_class() -> None:
    wrong = []
    line = {"good value 1: accepted with something else inside"}
    for form, place in [(tuple, p) for p in (-1, 0, 1, 2, 3)] + [
        (Three, p) for p in (-1, 0, 1, 2)
    ]:
        good = (1, 2, 3) if form is tuple else Three(1, 2, 3)
        answer = gives(problems, Lenient(place, form), good=(good,), wrong=("x",))
        if not same(answer, set() if place < 0 else line):
            wrong.append((form.__name__, place, answer))
    assert not wrong, wrong


def test_two_kinds_side_by_side_and_one_that_changes() -> None:
    wrong = []
    for lenient in (False, True, False, True):
        Host.lenient = lenient
        for goods, kind in product((("fine",), ("also",)), (Boxes("a"), Boxes("b"))):
            answer = gives(
                problems, kind, good=tuple(GOOD[g] for g in goods), wrong=(Box(30),)
            )
            expected = (
                ("good value 1: accepted with something else inside",)
                if lenient
                else ()
            )
            if gives(ne, answer, expected):
                wrong.append((lenient, goods, answer))
    Host.lenient = False
    for name in ("a", "strict", "a", "strict"):
        answer = gives(problems, Boxes(name), good=(GOOD["also"],), wrong=(Box(30),))
        refused = ("good value 1: refused",) if name == "strict" else ()
        if gives(ne, answer, refused):
            wrong.append((name, answer))
    assert not wrong, wrong


@final
@dataclass(frozen=True, slots=True)
class Loose(FieldType[list[int], object]):
    @property
    @override
    def value_type(self) -> type[object]:
        return list

    @override
    def validate(self, value: object) -> Accepted[list[int]] | Rejected[object]:
        return Rejected((WrongType(),))


def test_a_kind_that_no_record_takes_says_only_that() -> None:
    answer = gives(problems, Loose(), good=(), wrong=())
    claim = gives(eq, answer, ("value: must have values that can't change",))
    assert claim


@final
@dataclass(frozen=True, slots=True)
class Broken(FieldType[Box, object]):
    """Breaks each of the chosen rules, and is honest about the rest."""

    rules: frozenset[str]

    @property
    @override
    def value_type(self) -> type[Box]:
        return Box

    @override
    def validate(self, value: object) -> Accepted[Box] | Rejected[object]:
        if "foreign" in self.rules and type(value) is bytes:
            return Accepted(value)
        if "missing" in self.rules and value is MISSING:
            return Rejected((WrongType(),))
        if "good" in self.rules and value == Box(1):
            return Rejected((WrongType(),))
        if "wrong" in self.rules and value == Box(30):
            return Accepted(value)
        return Boxes().validate(value)


BROKEN = {
    "foreign": "bytes: WrongType is expected",
    "missing": "nothing given: IsMissing is expected",
    "good": "good value 1: refused",
    "wrong": "wrong value 1: accepted",
}


def test_every_set_of_broken_rules_is_told_whole() -> None:
    wrong = []
    for chosen in product((False, True), repeat=len(BROKEN)):
        rules = frozenset(n for n, on in zip(BROKEN, chosen, strict=True) if on)
        judge = partial(problems, Broken(rules), good=(Box(1),), wrong=(Box(30),))
        for _ in range(2):
            answer = gives(judge)
            if not same(answer, {BROKEN[name] for name in rules}):
                wrong.append((sorted(rules), answer))
    assert not wrong, wrong[:3]


@dataclass(frozen=True)
class Number:
    """Another author's class that is named like Python's."""


Number.__name__ = "int"


@final
@dataclass(frozen=True, slots=True)
class Numbers(FieldType[int, WrongType]):
    """Accepts ``int`` too, though the class of its values only has that name."""

    @property
    @override
    def value_type(self) -> type[int]:
        return Number

    @property
    @override
    def written_type(self) -> type[object]:
        return Number

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[WrongType]:
        if type(value) is int:
            return Accepted(value)
        return Rejected((WrongType(),))


def test_a_value_type_that_only_has_the_name_judges_int_as_foreign() -> None:
    answer = gives(problems, Numbers(), good=(), wrong=(None,))
    claim = gives(contains, answer, "int: WrongType is expected")
    assert claim, answer


def test_an_example_of_nothing_is_shown() -> None:
    for good in (0, False, ""):
        kind = gives(BooleanField) if good is False else gives(IntegerField)
        kind = gives(TextField, max_length=3) if good == "" else kind
        answer = gives(problems, kind, good=(good,), wrong=(None,))
        claim = not gives(contains, answer, "no good value is shown")
        assert claim, (good, answer)
    for wrong in (0, False, "", ()):
        kind = gives(DateField)
        answer = gives(problems, kind, good=(date(2026, 1, 1),), wrong=(wrong,))
        assert apart(answer) == several(), (wrong, answer)


#: What Python takes for one.
YES = True


@dataclass(frozen=True)
class Equals:
    at: int = 1

    def __eq__(self, other: object) -> bool:
        return True

    def __hash__(self) -> int:
        return 0


@dataclass(frozen=True)
class Swallows:
    """Whatever is put inside, it keeps a part that calls itself equal to all."""

    part: object = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "part", Equals())


@final
@dataclass(frozen=True, slots=True)
class Swallowed(FieldType[Swallows, WrongType]):
    @property
    @override
    def value_type(self) -> type[Swallows]:
        return Swallows

    @override
    def validate(self, value: object) -> Accepted[Swallows] | Rejected[object]:
        if type(value) is Swallows:
            return Accepted(value)
        if value is MISSING:
            return Rejected((IsMissing(),))
        return Rejected((IsNull() if value is None else WrongType(),))


@final
@dataclass(frozen=True, slots=True)
class Retold(FieldType[Box, object]):
    """Gives back a box that Python takes for the one that was given."""

    @property
    @override
    def value_type(self) -> type[Box]:
        return Box

    @override
    def validate(self, value: object) -> Accepted[Box] | Rejected[object]:
        answer = Boxes().validate(value)
        if isinstance(answer, Accepted) and value == Box(1):
            return Accepted(Box(YES))
        return answer


def test_a_value_that_python_calls_equal_is_changed() -> None:
    answer = gives(problems, Retold(), good=(Box(1),), wrong=(Box(30),))
    claim = gives(contains, answer, "good value 1: changed")
    assert claim, answer


def test_a_part_that_calls_itself_equal_is_not_the_unknown_one() -> None:
    answer = gives(problems, Swallowed(), good=(Swallows(),), wrong=(None,))
    assert apart(answer) == several(), answer


@final
@dataclass(frozen=True, slots=True)
class Takes1(FieldType[int, WrongType]):
    """Whole numbers, asked with ``isinstance``: so ``True`` passes."""

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[WrongType]:
        if isinstance(value, int):
            return Accepted(value)
        return Rejected((WrongType(),))


def test_a_subclass_of_the_value_type_is_foreign() -> None:
    answer = gives(problems, Takes1(), good=(), wrong=(None,))
    claim = gives(contains, answer, "bool: WrongType is expected")
    assert claim, answer


@final
@dataclass(frozen=True, slots=True)
class Deep(FieldType[Box, object]):
    """Asks everything but what is inside the tuple inside the box."""

    @property
    @override
    def value_type(self) -> type[Box]:
        return Box

    @override
    def validate(self, value: object) -> Accepted[Box] | Rejected[object]:
        if type(value) is Box and type(value.part) is tuple and value.extra == 0:
            return Accepted(value)
        return Boxes().validate(value)


@final
@dataclass(frozen=True, slots=True)
class Forgives(FieldType[Box, object]):
    """A box of the numbers 1 and 2; one of them may be anything."""

    spared: int

    @property
    @override
    def value_type(self) -> type[Box]:
        return Box

    @override
    def validate(self, value: object) -> Accepted[Box] | Rejected[object]:
        if type(value) is Box and type(value.part) is frozenset:
            numbers = {one for one in value.part if type(one) is int}
            left = 3 - self.spared
            if len(value.part) == 2 and left in numbers and value.extra == 0:
                return Accepted(value)
        return Boxes().validate(value)


def test_every_place_is_broken_however_deep() -> None:
    flagged = "good value 1: accepted with something else inside"
    answer = gives(problems, Deep(), good=(Box((1,)),), wrong=(Box(30),))
    claim = gives(contains, answer, flagged)
    assert claim, answer
    for spared in (1, 2):
        kind = Forgives(spared)
        good = (Box(frozenset({1, 2})),)
        answer = gives(problems, kind, good=good, wrong=(Box(30),))
        claim = gives(contains, answer, flagged)
        assert claim, (spared, answer)


@dataclass(frozen=True)
class Aside:
    """A box whose only part doesn't count when two are compared."""

    _part: int = field(default=1, compare=False)


@dataclass(frozen=True)
class Strict:
    """A box that says no to what is no number, in its own way."""

    part: object = 1
    how: ClassVar[type[BaseException]] = TypeError

    def __post_init__(self) -> None:
        if type(self.part) is not int:
            msg = "no number"
            raise Strict.how(msg)


@dataclass(frozen=True)
class Picky:
    """A box that raises the very exception it was told.

    For what is no number; or, where told so, for a number, its own part, alone.
    """

    part: object = 1
    raised: ClassVar[Exception] = RuntimeError()
    on_its_own: ClassVar[bool] = False

    def __post_init__(self) -> None:
        if (type(self.part) is int) is Picky.on_its_own:
            raise Picky.raised


@dataclass(frozen=True)
class Short:
    """A box with a length of zero."""

    part: object = 1

    def __len__(self) -> int:
        return 0


@final
@dataclass(frozen=True, slots=True)
class Whole(FieldType[object, object]):
    """Takes every value of its class, whatever is inside."""

    of: type[object]

    @property
    @override
    def value_type(self) -> type[object]:
        return self.of

    @property
    @override
    def written_type(self) -> object:
        return tuple[object, ...] if self.of is tuple else self.of

    @override
    def validate(self, value: object) -> Accepted[object] | Rejected[object]:
        if type(value) is self.of:
            return Accepted(value)
        if value is MISSING:
            return Rejected((IsMissing(),))
        return Rejected((IsNull() if value is None else WrongType(),))


FLAGGED = "good value 1: accepted with something else inside"


def test_every_part_is_broken_the_empty_and_the_uncompared_too() -> None:
    for kind, good in (
        (Whole(Aside), Aside()),
        (Whole(Short), Short()),
        (Whole(Box), Box(frozenset({0}))),
        (Whole(Box), Box((0,))),
    ):
        answer = gives(problems, kind, good=(good,), wrong=(None,))
        claim = gives(eq, answer, (FLAGGED,))
        assert claim, (good, answer)


def test_only_the_ordinary_refusals_of_a_class_are_taken() -> None:
    ordinary = (ArithmeticError, AssertionError, AttributeError, LookupError)
    for how in (*ordinary, TypeError, ValueError, ZeroDivisionError, KeyError):
        Strict.how = how
        answer = gives(problems, Whole(Strict), good=(Strict(),), wrong=(None,))
        assert apart(answer) == several(), (how, answer)
    Strict.how = RuntimeError
    again(
        "RuntimeError: no number",
        partial(problems, Whole(Strict), good=(Strict(),), wrong=(None,)),
        partial(problems, Whole(Aside), good=(), wrong=()),
    )
    Strict.how = TypeError
    others = tuple(_other_builtin_exceptions())
    # The class is asked at two places: when it makes the whole again as it is,
    # and when it makes it with something else inside.
    for raised, on_its_own in product(others, (False, True)):
        got = _what_comes_out(raised, on_its_own=on_its_own)
        where = (type(raised), on_its_own, got)
        if isinstance(raised, StopIteration):
            # The parts are tried in a generator, and Python says it there so.
            said_so = (type(got), str(got))
            assert said_so == (RuntimeError, "generator raised StopIteration"), where
            assert getattr(got, "__cause__", None) is raised, where
        else:
            assert got is raised, where
    asked = {type(raised) for raised in others}
    needed = {OSError, NotImplementedError, RecursionError, ImportError, EOFError}
    assert needed | {RuntimeError, StopIteration} <= asked, needed - asked


def _what_comes_out(raised: Exception, *, on_its_own: bool) -> Exception | None:
    """Give what ``problems`` raises where a class raises it; nothing if lines."""
    Picky.raised, Picky.on_its_own = raised, False
    good = Picky()
    Picky.on_its_own = on_its_own
    call = partial(problems, Whole(Picky), good=(good,), wrong=(None,))
    got: Exception | None = None
    try:
        call()
    except Exception as out:  # noqa: BLE001  # which one it is, is asserted
        got = out
    return got


def _other_builtin_exceptions() -> Iterator[Exception]:
    """Make one of each built-in exception class that is no ordinary refusal.

    From ``builtins``, so that a new Python brings its own.
    """
    refusals = (ArithmeticError, AssertionError, AttributeError, LookupError)
    ordinary = (*refusals, ReferenceError, TypeError, ValueError)
    names: set[type[Exception]] = {
        one
        for one in vars(builtins).values()
        if isinstance(one, type) and issubclass(one, Exception)
    }
    for of in sorted(names, key=lambda one: one.__name__):
        if issubclass(of, ordinary):
            continue
        # A group needs what it groups; every other one is made from a text.
        if issubclass(of, ExceptionGroup):
            yield of("no number", [RuntimeError("no number")])
        else:
            yield of("no number")


@final
@dataclass(frozen=True, slots=True)
class Unreadable(FieldType[int, WrongType]):
    """A kind that fails when its value type is asked for."""

    @property
    @override
    def value_type(self) -> type[int]:
        msg = "no type"
        raise RuntimeError(msg)

    @override
    def validate(self, value: object) -> Rejected[WrongType]:
        return Rejected((WrongType(),))


def test_a_kind_that_raises_while_it_is_asked_is_told_of() -> None:
    answer = gives(problems, Unreadable(), good=(), wrong=())
    assert apart(answer) == several(apart("value: must say what it is without raising"))


class TooLongError(Exception):
    pass


def _stop(_number: int, _frame: FrameType | None) -> None:
    raise TooLongError


@pytest.fixture
def time_limit() -> Iterator[None]:
    """Fail an aid that has no end, so that it can't hang the run."""
    before = signal.signal(signal.SIGALRM, _stop)
    signal.alarm(2)
    yield
    signal.alarm(0)
    signal.signal(signal.SIGALRM, before)


def _itself() -> object:
    """Give the value that is being made."""
    frame = currentframe()
    assert frame is not None
    assert frame.f_back is not None
    return read(frame.f_back, "f_locals")["self"]


@dataclass(frozen=True)
class Loop:
    held: object = field(default_factory=_itself)


@dataclass(frozen=True)
class Numbered:
    number: int
    held: object


def _in_a_tuple() -> object:
    frame = currentframe()
    assert frame is not None
    assert frame.f_back is not None
    return (read(frame.f_back, "f_locals")["self"],)


@dataclass(frozen=True)
class Ring:
    held: object = field(default_factory=_in_a_tuple)


def _numbered() -> object:
    frame = currentframe()
    assert frame is not None
    assert frame.f_back is not None
    return Numbered(3, read(frame.f_back, "f_locals")["self"])


@dataclass(frozen=True)
class Around:
    part: object = field(default_factory=_numbered)


def _whole_loop(value: object) -> bool:
    return type(value) is Loop and value.held is value


def _number_and_loop(value: object) -> bool:
    return type(value) is Numbered and value.number == 1 and _whole_loop(value.held)


def _ring(value: object) -> bool:
    if type(value) is not Ring or type(value.held) is not tuple:
        return False
    return len(value.held) == 1 and value.held[0] is value


def _around(value: object) -> bool:
    if type(value) is not Around or type(value.part) is not Numbered:
        return False
    return value.part.number == 3 and value.part.held is value


def _one_long(value: object) -> bool:
    return type(value) is tuple and len(value) == 1


#: A kind holds no function, so it names its rule.
RULES: dict[str, Callable[..., object]] = {
    "loop": _whole_loop,
    "any loop": lambda v: type(v) is Loop,
    "number and loop": _number_and_loop,
    "loop only": lambda v: type(v) is Numbered and _whole_loop(v.held),
    "number only": lambda v: v.number == 1,
    "a loop": lambda v: v.number == 1 and type(v.held) is Loop,
    "ring": _ring,
    "one inside": lambda v: type(v.held) is tuple and len(v.held) == 1,
    "a ring inside": lambda v: type(v.held) is tuple and type(v.held[0]) is Ring,
    "around": _around,
    "any number": lambda v: type(v.part) is Numbered and type(v.part.held) is Around,
    "any way back": lambda v: type(v.part) is Numbered and v.part.number == 3,
    "both places": lambda v: v == ((7,), (7,)),
    "first place": lambda v: len(v) == 2 and v[0] == (7,) and type(v[1]) is tuple,
    "second place": lambda v: len(v) == 2 and v[1] == (7,) and type(v[0]) is tuple,
    "not the deeper": lambda v: len(v) == 2 and v[0] == (7,) and _one_long(v[1]),
}


@final
@dataclass(frozen=True, slots=True)
class Judging(FieldType[object, object]):
    """Takes the values of one class that its rule names."""

    of: type
    rule: str

    @property
    @override
    def value_type(self) -> type[object]:
        return self.of

    @property
    @override
    def written_type(self) -> object:
        if self.of is frozenset:
            return frozenset[object]
        return tuple[object, ...] if self.of is tuple else self.of

    @override
    def validate(self, value: object) -> Accepted[object] | Rejected[object]:
        if value is MISSING:
            return Rejected((IsMissing(),))
        if value is None:
            return Rejected((IsNull(),))
        if type(value) is self.of and RULES[self.rule](value):
            return Accepted(value)
        return Rejected((WrongType(),))


MORE = ("good value 1: accepted with something else inside",)
INNER = (7,)

# A good value, the rule that looks everywhere, and rules that leave one place out.
# A value made again holds the old one where the good value held itself.
SELF_HOLDING = {
    "itself": (Loop(), "loop", ("any loop",)),
    "beside another part": (
        Numbered(1, Loop()),
        "number and loop",
        ("loop only", "number only", "a loop"),
    ),
    "through a tuple": (Ring(), "ring", ("one inside", "a ring inside")),
    "two steps down": (Around(), "around", ("any number", "any way back")),
}


@pytest.mark.usefixtures("time_limit")
@pytest.mark.parametrize("name", SELF_HOLDING)
def test_a_good_value_that_holds_itself_is_answered(name: str) -> None:
    good, everywhere, leaving = SELF_HOLDING[name]
    of = type(good)
    assert once(problems, Judging(of, everywhere), good=(good,), wrong=(1,)) == ()
    for rule in leaving:
        assert once(problems, Judging(of, rule), good=(good,), wrong=(1,)) == MORE


def test_a_part_that_stands_at_two_places_is_broken_at_each() -> None:
    both = (INNER, INNER)
    everywhere = Judging(tuple, "both places")
    assert once(problems, everywhere, good=(both,), wrong=(1,)) == ()
    for rule in ("first place", "second place", "not the deeper"):
        assert once(problems, Judging(tuple, rule), good=(both,), wrong=(1,)) == MORE


def untried(of: str, number: int = 1) -> str:
    return f"good value {number}: can't be tried with something else inside: {of}"


@dataclass(frozen=True)
class NeedsSetup:
    """Made only with something that it doesn't keep."""

    x: object
    setup: InitVar[int]


@dataclass(frozen=True)
class HasSetup:
    """The same, but what it doesn't keep has a default."""

    x: object
    setup: InitVar[int] = 0


@dataclass(frozen=True, slots=True)
class Reckoned:
    """One part is given to it, one it works out."""

    x: object
    seen: object = field(init=False, default=1)


@dataclass(frozen=True)
class TakesOnce:
    """Takes a number and keeps its text, so it can't be made again as it is."""

    x: object

    def __post_init__(self) -> None:
        if type(self.x) is not int:
            msg = "must be a number"
            raise TypeError(msg)
        object.__setattr__(self, "x", str(self.x))


@dataclass(frozen=True)
class OwnRule:
    """Refuses anything but a number: its own refusal."""

    x: object

    def __post_init__(self) -> None:
        if type(self.x) is not int:
            msg = "must be a number"
            raise ValueError(msg)


RULES |= {
    "any needs setup": lambda v: type(v) is NeedsSetup,
    "needs setup, a number": lambda v: type(v) is NeedsSetup and type(v.x) is int,
    "any has setup": lambda v: type(v) is HasSetup,
    "any reckoned": lambda v: type(v) is Reckoned,
    "any takes once": lambda v: type(v) is TakesOnce,
    "any own rule": lambda v: type(v) is OwnRule,
    "any tuple": lambda v: type(v) is tuple,
    "any box": lambda v: type(v) is Box,
}

CANT_BE_TRIED = {
    "a needed init variable": (NeedsSetup(1, 2), "any needs setup"),
    "though the kind looks": (NeedsSetup(1, 2), "needs setup, a number"),
    "a part that is worked out": (Reckoned(1), "any reckoned"),
    "a class that takes its part once": (TakesOnce(1), "any takes once"),
}


@pytest.mark.parametrize("name", CANT_BE_TRIED)
def test_what_can_not_be_made_again_is_said(name: str) -> None:
    good, rule = CANT_BE_TRIED[name]
    kind = Judging(type(good), rule)
    said_ = once(problems, kind, good=(good,), wrong=(1,))
    lacking = untried(type(good).__name__)
    assert lacking in said_, said_
    expected = {lacking}
    if rule == "any reckoned":  # its other part is tried, and taken
        expected.add(MORE[0])
    assert same(said_, expected), said_


@pytest.mark.parametrize(
    ("good", "rule"),
    [((NeedsSetup(1, 2),), "any tuple"), (Box(NeedsSetup(1, 2)), "any box")],
)
def test_it_is_said_however_deep_it_stands(good: object, rule: str) -> None:
    kind = Judging(type(good), rule)
    said_ = once(problems, kind, good=(good,), wrong=(1,))
    assert same(said_, {untried("NeedsSetup"), MORE[0]}), said_


@dataclass(frozen=True)
class Unclassed(Judging):
    """Its rule names what it takes, of whatever class."""

    __slots__ = ()

    @override
    def validate(self, value: object) -> Accepted[object] | Rejected[object]:
        if value is MISSING or value is None:
            return super().validate(value)
        if RULES[self.rule](value):
            return Accepted(value)
        return Rejected((WrongType(),))


# A kind may take data of a class it never met: nothing may stand for an untried place.
def test_what_stands_for_an_untried_place_is_not_judged() -> None:
    RULES["data without another x"] = lambda v: (
        is_dataclass(v) and getattr(v, "x", 0) == 0
    )
    kind = Unclassed(NeedsSetup, "data without another x")
    good, wrong = (NeedsSetup(0, 0),), (NeedsSetup(1, 0),)
    said_ = once(problems, kind, good=good, wrong=wrong, not_made_again=(NeedsSetup,))
    assert said_ == ()


def test_it_is_said_of_the_value_that_it_is() -> None:
    kind = Judging(tuple, "any tuple")
    said_ = once(problems, kind, good=((1,), (NeedsSetup(1, 2),)), wrong=(1,))
    second = untried("NeedsSetup", 2)
    third = "good value 2: accepted with something else inside"
    assert same(said_, {MORE[0], second, third}), said_


def test_what_a_class_refuses_itself_is_refused() -> None:
    kind = Judging(OwnRule, "any own rule")
    assert once(problems, kind, good=(OwnRule(1),), wrong=(1,)) == ()


def test_an_init_variable_with_a_default_is_tried() -> None:
    kind = Judging(HasSetup, "any has setup")
    assert once(problems, kind, good=(HasSetup(1),), wrong=(1,)) == MORE


@dataclass(frozen=True, slots=True)
class ReckonedNothing:
    """Its only part is worked out, and is nothing."""

    x: object = field(init=False, default=None)


RULES |= {
    "any reckoned nothing": lambda v: type(v) is ReckonedNothing,
    "any set that holds it": lambda v: type(v) is frozenset and MISSING in v,
}


# ``None`` as a part is a part like any other: it is no place to add something.
@pytest.mark.parametrize(
    ("good", "rule", "lines"),
    [
        (NeedsSetup(None, 2), "any needs setup", {untried("NeedsSetup")}),
        (ReckonedNothing(), "any reckoned nothing", {untried("ReckonedNothing")}),
        ((NeedsSetup(None, 2),), "any tuple", {untried("NeedsSetup"), MORE[0]}),
        (Box(NeedsSetup(None, 2)), "any box", {untried("NeedsSetup"), MORE[0]}),
    ],
    ids=["needs setup", "worked out", "in a tuple", "in a part"],
)
def test_a_part_that_is_nothing_is_tried_too(
    good: object, rule: str, lines: set[str]
) -> None:
    kind = Judging(type(good), rule)
    said_ = once(problems, kind, good=(good,), wrong=(1,))
    assert same(said_, lines), said_


def test_something_is_added_to_a_set_that_holds_what_marks_a_missing_value() -> None:
    kind = Judging(frozenset, "any set that holds it")
    good = frozenset({MISSING})
    assert once(problems, kind, good=(good,), wrong=(1,)) == MORE


@dataclass(frozen=True)
class SetUpFurther(NeedsSetup):
    """Another class, though it comes from a named one."""


RULES |= {
    "any set up further": lambda v: type(v) is SetUpFurther,
    "a box of a set up number": lambda v: (
        type(v) is Box
        and type(v.extra) is int
        and type(v.part) is NeedsSetup
        and type(v.part.x) is int
    ),
}


def unneeded(of: str, why: str) -> str:
    return f"named in not_made_again, but {why}: {of}"


NO_ONE = "no good value holds one"
EVERY_PLACE = "every place of it can be made again"


@pytest.mark.parametrize("rule", ["any needs setup", "needs setup, a number"])
def test_a_named_class_that_can_not_be_made_again_is_passed_over(rule: str) -> None:
    kind = Judging(NeedsSetup, rule)
    good = (NeedsSetup(1, 2),)
    assert once(problems, kind, good=good, wrong=(1,)) == (untried("NeedsSetup"),)
    named = once(problems, kind, good=good, wrong=(1,), not_made_again=(NeedsSetup,))
    assert named == ()


def test_the_places_of_a_named_class_that_can_be_made_are_still_tried() -> None:
    kind = Judging(Reckoned, "any reckoned")
    said_ = once(
        problems, kind, good=(Reckoned(1),), wrong=(1,), not_made_again=(Reckoned,)
    )
    assert said_ == MORE


@pytest.mark.parametrize(
    ("good", "rule", "of", "why"),
    [
        (1, "any tuple", NeedsSetup, NO_ONE),
        (HasSetup(1), "any has setup", HasSetup, EVERY_PLACE),
    ],
    ids=["not met", "can be made again"],
)
def test_a_class_named_without_need_is_a_problem(
    good: object, rule: str, of: type[object], why: str
) -> None:
    value = (good,) if rule == "any tuple" else good
    kind = Judging(type(value), rule)
    said_ = once(problems, kind, good=(value,), wrong=(1,), not_made_again=(of,))
    assert same(said_, {MORE[0], unneeded(of.__name__, why)}), said_


def test_a_class_is_met_in_any_good_value() -> None:
    kind = Judging(tuple, "any tuple")
    good = ((1,), (NeedsSetup(1, 2),))
    said_ = once(problems, kind, good=good, wrong=(1,), not_made_again=(NeedsSetup,))
    assert same(said_, {MORE[0], "good value 2: " + MORE[0].split(": ")[1]}), said_


def test_a_class_that_comes_from_a_named_one_is_not_named() -> None:
    kind = Judging(SetUpFurther, "any set up further")
    said_ = once(
        problems,
        kind,
        good=(SetUpFurther(1, 2),),
        wrong=(1,),
        not_made_again=(NeedsSetup,),
    )
    expected = {untried("SetUpFurther"), unneeded("NeedsSetup", NO_ONE)}
    assert same(said_, expected), said_


class Elsewhere:
    """Another author's, who took the same name."""

    @dataclass(frozen=True)
    class NeedsSetup:
        x: object
        setup: InitVar[int]


RULES |= {"any set up elsewhere": lambda v: type(v) is Elsewhere.NeedsSetup}


def test_a_class_is_named_itself_and_not_its_name() -> None:
    kind = Judging(Elsewhere.NeedsSetup, "any set up elsewhere")
    said_ = once(
        problems,
        kind,
        good=(Elsewhere.NeedsSetup(1, 2),),
        wrong=(1,),
        not_made_again=(NeedsSetup,),
    )
    lacking = untried("Elsewhere.NeedsSetup")
    assert same(said_, {lacking, unneeded("NeedsSetup", NO_ONE)}), said_


def test_a_named_class_inside_another_is_passed_over_and_the_other_tried() -> None:
    kind = Judging(Box, "a box of a set up number")
    good = (Box(NeedsSetup(1, 2)),)
    assert once(problems, kind, good=good, wrong=(1,)) == (untried("NeedsSetup"),)
    assert once(
        problems, kind, good=good, wrong=(1,), not_made_again=(NeedsSetup,)
    ) == (())
    said_ = once(problems, kind, good=good, wrong=(1,), not_made_again=(Box,))
    assert same(said_, {untried("NeedsSetup"), unneeded("Box", EVERY_PLACE)}), said_


def test_another_class_inside_a_named_one_is_said_as_before() -> None:
    kind = Judging(NeedsSetup, "any needs setup")
    good = (NeedsSetup(Reckoned(1), 2),)
    said_ = once(problems, kind, good=good, wrong=(1,), not_made_again=(NeedsSetup,))
    assert said_ == (untried("Reckoned"),)


def test_what_one_kind_names_says_nothing_of_the_kind_beside_it() -> None:
    first = Judging(NeedsSetup, "any needs setup")
    second = Judging(ReckonedNothing, "any reckoned nothing")
    one = (NeedsSetup(1, 2),)
    two = (ReckonedNothing(),)
    for _ in range(2):
        assert once(
            problems, first, good=one, wrong=(1,), not_made_again=(NeedsSetup,)
        ) == (())
        said_ = once(
            problems, second, good=two, wrong=(1,), not_made_again=(NeedsSetup,)
        )
        expected = {untried("ReckonedNothing"), unneeded("NeedsSetup", NO_ONE)}
        assert same(said_, expected), said_
        assert once(
            problems, second, good=two, wrong=(1,), not_made_again=(ReckonedNothing,)
        ) == (())


class Measure:
    """A host that changes what is taken for granted."""

    units: ClassVar[str] = "mm"


@dataclass(frozen=True)
class Reading:
    """Its units are asked of the host when it is made, and it is given none."""

    value: object
    units: str = field(init=False, default_factory=lambda: Measure.units)


@dataclass(frozen=True)
class Stamped:
    """The host's units are written over whatever is given."""

    value: object
    units: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "units", Measure.units)


@dataclass(frozen=True)
class Scaled:
    """Keeps what it was made by, which it isn't given again."""

    x: object
    shown: object = None
    factor: InitVar[int] = 1

    def __post_init__(self, factor: int) -> None:
        object.__setattr__(self, "shown", (self.x, factor))


@dataclass(frozen=True)
class Doubled:
    """One part is reckoned from the other, and is the same when made again."""

    x: object
    double: object = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "double", (self.x, self.x))


RULES |= {
    "read in mm": lambda v: v.units == "mm",
    "stamped in mm": lambda v: type(v) is Stamped and v.units == "mm",
    "scaled by ten": lambda v: type(v) is Scaled and v.shown[1] == 10,
    "any doubled": lambda v: type(v) is Doubled,
}


@pytest.mark.parametrize(
    ("of", "rule", "given"),
    [(Reading, "read in mm", {}), (Stamped, "stamped in mm", {})],
    ids=["a part it isn't given", "a part written over"],
)
def test_a_host_that_has_changed_leaves_the_place_untried(
    of: type, rule: str, given: dict[str, object], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(Measure, "units", "mm")
    good = once(of, 1, **given)
    monkeypatch.setattr(Measure, "units", "cm")
    wrong = once(of, 1, **given)
    kind = Judging(of, rule)
    said_ = once(problems, kind, good=(good,), wrong=(wrong,))
    assert said_ == (untried(of.__name__),)
    named = once(problems, kind, good=(good,), wrong=(wrong,), not_made_again=(of,))
    assert named == ()


def test_what_an_init_variable_left_behind_is_not_made_again() -> None:
    kind = Judging(Scaled, "scaled by ten")
    good = once(Scaled, 2, factor=10)
    said_ = once(problems, kind, good=(good,), wrong=(1,))
    assert said_ == (untried("Scaled"),)
    named = once(problems, kind, good=(good,), wrong=(1,), not_made_again=(Scaled,))
    assert named == ()


def test_the_part_that_another_is_reckoned_from_is_tried() -> None:
    kind = Judging(Doubled, "any doubled")
    good = once(Doubled, 1)
    said_ = once(problems, kind, good=(good,), wrong=(1,))
    assert same(said_, {untried("Doubled"), MORE[0]}), said_
    named = once(problems, kind, good=(good,), wrong=(1,), not_made_again=(Doubled,))
    assert named == MORE


def test_a_number_that_is_none_is_the_same_when_put_back() -> None:
    kind = Judging(HasSetup, "any has setup")
    said_ = once(problems, kind, good=(HasSetup(float("nan")),), wrong=(1,))
    assert said_ == MORE


@pytest.mark.usefixtures("time_limit")
def test_a_value_that_holds_itself_is_the_same_when_made_again() -> None:
    good = Numbered(1, Loop())
    kind = Judging(Numbered, "number only")
    said_ = once(problems, kind, good=(good,), wrong=(1,))
    assert same(said_, {MORE[0]}), said_


@dataclass(frozen=True)
class Unsaid:
    """``Reading`` with units that are no part of what it is equal by."""

    value: object
    _units: str = field(
        init=False, compare=False, default_factory=lambda: Measure.units
    )

    @property
    def units(self) -> str:
        return self._units


@dataclass(frozen=True)
class Overwritten:
    """``Stamped``, with units that equality doesn't look at."""

    value: object
    _units: str = field(default="", compare=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "_units", Measure.units)

    @property
    def units(self) -> str:
        return self._units


@dataclass(frozen=True)
class Quiet:
    _units: str = field(compare=False)

    @property
    def units(self) -> str:
        return self._units


@dataclass(frozen=True)
class Holding:
    """Writes over what it is given with something that carries the host's units."""

    value: object
    held: object = None
    shape: str = "part"

    def __post_init__(self) -> None:
        one = Quiet(Measure.units)
        held = {"part": one, "tuple": (one,), "set": frozenset({one})}
        object.__setattr__(self, "held", held[self.shape])

    @property
    def units(self) -> str:
        one = self.held
        if type(one) is not Quiet:
            assert isinstance(one, (tuple, frozenset))
            one = next(iter(one))
        assert isinstance(one, Quiet)
        return one.units


@dataclass(frozen=True)
class Noted:
    """What equality doesn't look at comes back as it was."""

    value: object
    _note: object = field(default=("n", Quiet("mm")), compare=False)


RULES |= {
    "unsaid in mm": lambda v: type(v) is Unsaid and v.units == "mm",
    "overwritten in mm": lambda v: type(v) is Overwritten and v.units == "mm",
    "holding mm": lambda v: type(v) is Holding and v.units == "mm",
    "any noted": lambda v: type(v) is Noted,
}


@dataclass(frozen=True)
class Sealed:
    """Its units are no part of what it is equal by, and it is given none."""

    _units: str = field(
        init=False, compare=False, default_factory=lambda: Measure.units
    )

    @property
    def units(self) -> str:
        return self._units


@dataclass(frozen=True)
class Sealing:
    """Writes over what it is given with a ``Sealed``, alone or in a tuple."""

    value: object
    held: object = None
    shape: str = "part"

    def __post_init__(self) -> None:
        one = Sealed()
        object.__setattr__(self, "held", one if self.shape == "part" else (one,))

    @property
    def units(self) -> str:
        one = self.held
        if type(one) is tuple:
            one = one[0]
        assert isinstance(one, Sealed)
        return one.units


RULES["sealed in mm"] = lambda v: type(v) is Sealing and v.units == "mm"


@pytest.mark.parametrize("shape", ["part", "tuple"])
def test_what_it_is_not_given_is_looked_at_however_deep(
    shape: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(Measure, "units", "mm")
    good = once(Sealing, 1, shape=shape)
    monkeypatch.setattr(Measure, "units", "cm")
    wrong = once(Sealing, 1, shape=shape)
    kind = Judging(Sealing, "sealed in mm")
    said_ = once(problems, kind, good=(good,), wrong=(wrong,))
    assert same(said_, {untried("Sealing"), untried("Sealed")})
    named = once(problems, kind, good=(good,), wrong=(wrong,), not_made_again=(Sealed,))
    assert named == (untried("Sealing"),)


@pytest.mark.parametrize(
    ("of", "rule", "given"),
    [
        (Unsaid, "unsaid in mm", {}),
        (Overwritten, "overwritten in mm", {}),
        (Holding, "holding mm", {"shape": "part"}),
        (Holding, "holding mm", {"shape": "tuple"}),
        (Holding, "holding mm", {"shape": "set"}),
    ],
    ids=["not given", "written over", "in a part", "in a tuple", "in a set"],
)
def test_what_equality_does_not_look_at_must_come_back_too(
    of: type, rule: str, given: dict[str, object], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(Measure, "units", "mm")
    good = once(of, 1, **given)
    monkeypatch.setattr(Measure, "units", "cm")
    wrong = once(of, 1, **given)
    kind = Judging(of, rule)
    said_ = once(problems, kind, good=(good,), wrong=(wrong,))
    assert said_ == (untried(of.__name__),)
    named = once(problems, kind, good=(good,), wrong=(wrong,), not_made_again=(of,))
    assert named == ()


def test_what_comes_back_as_it_was_is_tried_though_equality_passes_it_by() -> None:
    kind = Judging(Noted, "any noted")
    good = once(Noted, 1)
    said_ = once(problems, kind, good=(good,), wrong=(1,))
    assert said_ == MORE


@dataclass(frozen=True)
class Marked:
    """Puts the host's units beside its parts, or a mark while they are millimetres."""

    value: object
    how: str = "units"

    def __post_init__(self) -> None:
        if self.how == "units":
            object.__setattr__(self, "_units", Measure.units)
        elif Measure.units == "mm":
            object.__setattr__(self, "_mark", None)


@dataclass(frozen=True)
class Slotted:
    """The same in a slot that is no part."""

    __slots__ = ("_units", "value")
    value: object

    def __post_init__(self) -> None:
        object.__setattr__(self, "_units", Measure.units)


ONE_KEY = UUID(int=1)


@dataclass(frozen=True)
class Keyed:
    """Writes over its key with one that equality takes for the same."""

    value: object
    key: UUID = ONE_KEY

    def __post_init__(self) -> None:
        safe = SafeUUID.safe if Measure.units == "mm" else SafeUUID.unsafe
        object.__setattr__(self, "key", UUID(int=1, is_safe=safe))


def _carried(one: object) -> object:
    if type(one) is Keyed:
        key = once(getattr, one, "key")
        assert isinstance(key, UUID)
        return "mm" if key.is_safe is SafeUUID.safe else "cm"
    return getattr(one, "_units", "mm" if hasattr(one, "_mark") else "cm")


RULES["carries mm"] = lambda v: _carried(v) == "mm"


@pytest.mark.parametrize(
    ("of", "given"),
    [(Marked, {}), (Marked, {"how": "mark"}), (Slotted, {}), (Keyed, {})],
    ids=["an attribute", "one that is there at times", "a slot", "what a key carries"],
)
def test_all_that_a_value_carries_must_come_back(
    of: type, given: dict[str, object], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(Measure, "units", "mm")
    good = once(of, 1, **given)
    monkeypatch.setattr(Measure, "units", "cm")
    wrong = once(of, 1, **given)
    kind = Judging(of, "carries mm")
    said_ = once(problems, kind, good=(good,), wrong=(wrong,))
    assert said_ == (untried(of.__name__),)
    named = once(problems, kind, good=(good,), wrong=(wrong,), not_made_again=(of,))
    assert named == ()


@dataclass(frozen=True)
class Turned:
    """Keeps its set in the other order each time it is made."""

    value: object
    held: frozenset[int] = frozenset((0, 8))

    def __post_init__(self) -> None:
        inside = list(self.held)
        object.__setattr__(self, "held", frozenset(inside[::-1]))


RULES["any turned"] = lambda v: type(v) is Turned


def test_the_order_of_a_set_is_no_difference() -> None:
    kind = Judging(Turned, "any turned")
    good = once(Turned, 1)
    said_ = once(problems, kind, good=(good,), wrong=(1,))
    assert said_ == MORE


@final
@dataclass(frozen=True, slots=True)
class Narrow(FieldType[object, object]):
    """Takes a ``Reading``, and raises for all that is none."""

    @property
    @override
    def value_type(self) -> type[object]:
        return Reading

    @override
    def validate(self, value: object) -> Accepted[object] | Rejected[object]:
        if value is MISSING:
            return Rejected((IsMissing(),))
        if value is None:
            return Rejected((IsNull(),))
        if type(value) is not Reading:
            msg = "no reading"
            raise TypeError(msg)
        return Accepted(value) if value.value == 1 else Rejected((WrongType(),))


def test_the_kind_is_not_asked_about_the_mark_of_an_untried_place() -> None:
    good, wrong = once(Reading, 1), once(Reading, 2)
    said_ = once(problems, Narrow(), good=(good,), wrong=(wrong,))
    assert isinstance(said_, tuple)
    assert untried("Reading") in said_
    assert "good value 1: raised TypeError with something else inside" not in said_


@dataclass(frozen=True)
class Grown:
    """Has a mark only when it is made where the units are centimetres."""

    value: object

    def __post_init__(self) -> None:
        if Measure.units == "cm":
            object.__setattr__(self, "_mark", None)


RULES["not grown"] = lambda v: type(v) is Grown and not hasattr(v, "_mark")


def test_what_only_the_value_made_again_carries_is_seen(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(Measure, "units", "mm")
    good = once(Grown, 1)
    monkeypatch.setattr(Measure, "units", "cm")
    wrong = once(Grown, 1)
    kind = Judging(Grown, "not grown")
    said_ = once(problems, kind, good=(good,), wrong=(wrong,))
    assert said_ == (untried("Grown"),)
