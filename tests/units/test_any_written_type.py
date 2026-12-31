"""Whatever a kind gives as its written type, the answer is one of the two.

Every public name of some modules of Python stands there, also as a proxy, as
something gone, as an instance, and between the brackets of ``tuple``. Each
entrance accepts it or raises its own refusal; nothing else comes out.
"""

import builtins
import collections.abc
import dataclasses
import enum
import functools
import gc
import types
import typing
import warnings
import weakref
from collections.abc import Callable, Iterator

import pytest
from fixed import tried
from test_gone_types import ENTRANCES, kind_of

from dotmac_core.conformance import problems
from dotmac_core.fields import DefinitionError, needs_brackets
from dotmac_core.unchangeable import makes_unchangeable
from dotmac_core.values import Value, Values

MODULES = (builtins, types, typing, collections.abc, weakref, enum, dataclasses)
# A call of these asks, ends, writes or waits.
NOT_CALLED = frozenset(
    {
        "input",
        "exit",
        "quit",
        "breakpoint",
        "open",
        "help",
        "print",
        "license",
        "copyright",
        "credits",
    }
)


def public_names() -> Iterator[tuple[str, object]]:
    for module in MODULES:
        for name, one in sorted(vars(module).items()):
            if not name.startswith("_"):
                yield f"{module.__name__}.{name}", one


def proxy_of(one: object) -> object:
    """Give a proxy, or ``None`` where Python makes none."""
    made = tried(weakref.proxy, one)
    if isinstance(made, Exception):
        assert isinstance(made, TypeError)
        return None
    return made


def instance_of(name: str, one: object) -> object:
    """Give what a call without arguments makes, or ``None``."""
    if name.rpartition(".")[2] in NOT_CALLED or not callable(one):
        return None
    made = tried(one)
    # Most need arguments. An exception class gives an exception of its own.
    if isinstance(made, Exception) and type(made) is not one:
        return None
    return made


def gone_from(one: object, instance: object) -> object:
    """Give a proxy for something of this kind that goes away, or ``None``."""
    if isinstance(one, type):
        passing = tried(type, "Passing", (one,), {})
        if not isinstance(passing, Exception):  # else it can't be built on
            return weakref.proxy(passing)
    return proxy_of(instance)


def written_types() -> Iterator[tuple[str, object]]:
    found: list[tuple[str, object]] = []
    for name, one in public_names():
        instance = instance_of(name, one)
        found += [(name, one), (f"proxy {name}", proxy_of(one))]
        found += [(f"instance {name}", instance)]
        found += [(f"gone {name}", gone_from(one, instance_of(name, one)))]
    del instance
    gc.collect()
    for name, one in found:
        if one is not None or name.endswith(("builtins.None", "types.NoneType")):
            yield name, one
            yield f"tuple of {name}", types.GenericAlias(tuple, (one,))


def value_type_for(written: object) -> type[object]:
    """Give the class that the written type is most likely to be taken for."""
    if type(written) is types.GenericAlias:
        return tuple
    return written if makes_unchangeable(written) else tuple


def answer(entrance: Callable[[], object], refusal: type[Exception]) -> str:
    said = tried(entrance)
    if isinstance(said, refusal):
        return "refused"
    if isinstance(said, Exception):  # what must never come out
        return type(said).__name__
    return "refused" if said and type(said) is tuple else "accepted"


def answers() -> list[tuple[str, str, str]]:
    """Give each written type, entrance and answer."""
    with warnings.catch_warnings():  # some names are to be removed from Python
        warnings.simplefilter("ignore", DeprecationWarning)
        return list(_answers())


def _answers() -> Iterator[tuple[str, str, str]]:
    for name, written in written_types():
        kind = kind_of(written, value_type_for(written))
        for entrance, (enter, _) in ENTRANCES.items():
            call = enter(kind)
            yield name, entrance, answer(call, DefinitionError)
        said = answer(
            functools.partial(problems, kind, good=(), wrong=()), DefinitionError
        )
        yield name, "problems", said
        for entrance, value in (("Values.read", object()), ("Values.read null", None)):
            values = Values((Value("x", value, True),))  # noqa: FBT003
            read = functools.partial(values.read, "x", written)
            yield name, entrance, answer(read, TypeError)


def test_every_answer_is_accepted_or_the_refusal() -> None:
    seen = answers()
    assert len({name for name, _, _ in seen}) > 1000
    others = [one for one in seen if one[2] not in ("accepted", "refused")]
    assert others == []


UNTOLD = "doesn't say what is inside: use read_by"


@pytest.mark.parametrize(
    ("make", "said"),
    [  # made when needed: pytest can't hold the gone one
        (lambda: tuple[int, int], "x is not of type tuple"),
        (typing.IO, f"IO {UNTOLD}"),
        (lambda: weakref.proxy(int), "x is not of type int"),
        (
            lambda: weakref.proxy(type("Passing", (), {})),
            f"CallableProxyType {UNTOLD}",
        ),
    ],
)
def test_the_message_of_a_value_that_is_not_read_comes_out(
    make: Callable[[], type[object]], said: str
) -> None:
    kind = make()
    gc.collect()
    values = Values((Value("x", 1, True),))  # noqa: FBT003
    refused = tried(values.read, "x", kind)
    assert isinstance(refused, TypeError)
    assert str(refused) == said


class Named(tuple[object, ...]):
    """A tuple of another class."""

    __slots__ = ()


@pytest.mark.parametrize("held", [[], {}, "", Named()])
def test_only_an_exact_tuple_is_between_brackets(held: object) -> None:
    class Part:
        __args__ = held

    assert needs_brackets(types.GenericAlias(tuple, (Part(),)))
