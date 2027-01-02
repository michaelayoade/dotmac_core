"""Each sentence about what raises, asked of every built-in exception.

A paper says of some step that it takes an exception for an answer, or that it
lets it through: D-133 to D-135. Here each such step is asked of all of them.
"""

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from typing import ClassVar, NoReturn, cast, override

import pytest
from builtin_exceptions import exception_classes, made
from fixed import gives
from test_outside_input import (
    UNKNOWN_ZZ,
    Box,
    BoxField,
    CarelessField,
    GetRaises,
    IterRaises,
    NextRaises,
    Pairs,
    StopClass,
    W,
    answer,
    boom,
    comes_out,
    held,
)
from test_world_conformance import FLAGGED, Picky, Whole

from dotmac_core.conformance import problems
from dotmac_core.fields import Accepted, Rejected, absence


def _each(classes: list[type[BaseException]]) -> list[object]:
    return [pytest.param(of, id=of.__name__) for of in classes]


ALL = _each(exception_classes())
STOPS = _each([of for of in exception_classes() if not issubclass(of, Exception)])


def _got(call: Callable[[], object]) -> object:
    """Give what the call answers, or the very exception that it raises."""
    try:
        return call()
    except BaseException as raised:  # noqa: BLE001  # which one it is, is asserted
        return raised


@pytest.mark.parametrize("of", ALL)
def test_what_a_mapping_raises_comes_out(of: type[BaseException]) -> None:
    raised = made(of)
    comes_out(GetRaises, raised)
    comes_out(IterRaises, raised)
    # From the next name, a ``StopIteration`` ends the walk: nothing is raised.
    if not issubclass(of, StopIteration):
        comes_out(NextRaises, raised)


@pytest.mark.parametrize("of", ALL)
def test_what_it_raises_when_asked_what_it_is(of: type[BaseException]) -> None:
    raised = made(of)
    if issubclass(of, Exception):
        judged = answer(StopClass(raised))
        assert judged == W
    else:
        comes_out(StopClass, raised)


class Raises:
    """Raises what it was told when it is compared."""

    def __init__(self, raised: BaseException) -> None:
        self.raised = raised

    @override
    def __eq__(self, other: object) -> bool:
        raise self.raised

    __hash__ = object.__hash__


@dataclass(frozen=True)
class FaultRaises(CarelessField):
    raised: ClassVar[BaseException]

    @override
    def validate(self, value: object) -> Accepted[str] | Rejected[object]:
        if type(value) is str:
            return Accepted(value)
        return Rejected((Raises(FaultRaises.raised),))


@pytest.mark.parametrize("of", ALL)
def test_what_a_fault_raises_when_compared(of: type[BaseException]) -> None:
    FaultRaises.raised = raised = made(of)
    got = _got(partial(problems, FaultRaises(), good=("a",), wrong=(1,)))
    if issubclass(of, Exception):
        assert type(got) is tuple, got
        told = gives(lambda: "nothing given: IsMissing is expected" in got)
        assert told, got
    else:
        assert got is raised


@dataclass(frozen=True)
class AnswersRaises(BoxField):
    """Answers with a new value, which raises when it is compared."""

    raised: ClassVar[BaseException]

    @override
    def validate(self, value: object) -> Accepted[Box] | Rejected[object]:
        if type(value) is not Box:
            return absence(value)
        return Accepted(Box(Raises(AnswersRaises.raised)))


@pytest.mark.parametrize("of", ALL)
def test_what_an_answer_raises_when_compared(of: type[BaseException]) -> None:
    # The third limit of K05.1c: the part compared here is no data class.
    AnswersRaises.raised = raised = made(of)
    good = (Box(Raises(raised)),)
    got = _got(partial(problems, AnswersRaises(), good=good, wrong=("x",)))
    if issubclass(of, ReferenceError):
        told = gives(lambda: "good value 1: changed" in cast("tuple[str, ...]", got))
        assert told, got
    elif issubclass(of, StopIteration):
        assert type(got) is RuntimeError, got
        assert got.__cause__ is raised
    else:
        assert got is raised


@pytest.mark.parametrize("of", STOPS)
def test_a_stop_is_never_a_refusal_of_a_class(of: type[BaseException]) -> None:
    for on_its_own in (False, True):
        raised = made(of)
        # ``Picky`` is told what to raise; here that is no ``Exception``.
        Picky.raised = cast("Exception", raised)
        Picky.on_its_own = False
        good = Picky()
        Picky.on_its_own = on_its_own
        got = _got(partial(problems, Whole(Picky), good=(good,), wrong=(None,)))
        assert got is raised, on_its_own


#: How a class says no to a part (K05.1c): these and all that stand under them.
REFUSALS = (
    ArithmeticError,
    AssertionError,
    AttributeError,
    LookupError,
    ReferenceError,
    TypeError,
    ValueError,
)


@pytest.mark.parametrize(
    "of", _each([of for of in exception_classes() if issubclass(of, REFUSALS)])
)
def test_each_refusal_is_one_at_both_places(of: type[BaseException]) -> None:
    untried = "good value 1: can't be tried with something else inside: Picky"
    # Where making it again is refused, that is said, and what else is made is taken.
    for on_its_own, wanted in ((False, ()), (True, (untried, FLAGGED))):
        Picky.raised = cast("Exception", made(of))
        Picky.on_its_own = False
        good = Picky()
        Picky.on_its_own = on_its_own
        got = _got(partial(problems, Whole(Picky), good=(good,), wrong=(None,)))
        assert got == wanted, on_its_own


#: What a class of classes has that it needs to be one, or that is no question.
_KEPT = frozenset(
    f"__{name}__"
    for name in (
        "new",
        "init",
        "class",
        "doc",
        "prepare",
        "init_subclass",
        "subclasshook",
        "call",
        "setattr",
        "dict",
        "mro",
        "base",
        "bases",
        "basicsize",
        "itemsize",
        "flags",
        "weakrefoffset",
        "dictoffset",
        "name",
        "qualname",
        "module",
        "text_signature",
        "abstractmethods",
        "annotations",
        "type_params",
    )
)


def test_nothing_of_the_class_of_the_class_of_a_text_is_asked() -> None:
    # The list comes from ``dir(type)``: a new Python can add a name that ``type``
    # needs, and turn this red without a fault of ours.
    def raises(*_: object, **__: object) -> NoReturn:
        boom("a class was asked")

    asked = {name for name in dir(type) if name.startswith("__")} - _KEPT
    asked |= {"__bool__", "__len__", "__iter__", "__contains__"}
    meta = type("Meta", (type,), dict.fromkeys(asked, raises))
    loud = cast("type[str]", type.__new__(meta, "Loud", (str,), {"__slots__": ()}))
    known = answer(Pairs((str.__new__(loud, "name"), "a")))
    wanted = held("a")
    assert known == wanted
    unknown = answer(Pairs(("name", "a"), (str.__new__(loud, "zz"), "a")))
    assert unknown == UNKNOWN_ZZ
