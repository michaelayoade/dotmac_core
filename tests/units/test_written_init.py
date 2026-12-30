"""Data classes with a written ``__init__`` behave as made ones do."""

import copy
import dataclasses
import pickle
from collections.abc import Callable
from enum import Enum

import pytest
from fixed import assert_fixed

from dotmac_core.fields import Accepted, Rejected, TooLarge, TooSmall
from dotmac_core.lifecycle import Move


class State(Enum):
    NEW = 1


#: From Python 3.13 there is ``copy.replace`` too.
REPLACERS: list[Callable[..., object]] = [dataclasses.replace]
REPLACERS += [copy.replace] if hasattr(copy, "replace") else []

MADE: list[tuple[type, dict[str, object], str]] = [
    (Accepted, {"value": 1}, "Accepted(value=1)"),
    (Rejected, {"errors": (1,)}, "Rejected(errors=(1,))"),
    (TooSmall, {"minimum": 1}, "TooSmall(minimum=1)"),
    (TooLarge, {"maximum": 1}, "TooLarge(maximum=1)"),
    (
        Move,
        {"code": "go", "before": State.NEW, "after": State.NEW, "needs": ("a",)},
        "Move(go: NEW -> NEW, needs ('a',))",
    ),
]


@pytest.mark.parametrize(("kind", "parts", "shown"), MADE)
def test_it_behaves_as_before(kind: type, parts: dict[str, object], shown: str) -> None:
    one = kind(*parts.values())
    assert repr(one) == shown
    assert kind.__match_args__ == kind.__slots__ == tuple(parts)
    assert [getattr(one, name) for name in parts] == list(parts.values())
    for other in (kind(**parts), copy.copy(one), copy.deepcopy(one)):
        assert other == one
        assert hash(other) == hash(one)
    assert pickle.loads(pickle.dumps(one)) == one  # noqa: S301
    for replace in REPLACERS:
        assert replace(one) == one
    assert_fixed(one)


def test_parts_are_matched_by_position_and_replaced() -> None:
    match Accepted(1), Rejected((2,)), TooSmall(3), TooLarge(4):
        case Accepted(value), Rejected(errors), TooSmall(low), TooLarge(high):
            assert (value, errors, low, high) == (1, (2,), 3, 4)
        case _:
            pytest.fail("not matched")
    for replace in REPLACERS:
        assert replace(Accepted(1), value=2) == Accepted(2)
        assert replace(Accepted(1), value=2) != Accepted(1)


def test_needs_may_be_left_out() -> None:
    assert Move("go", State.NEW, State.NEW).needs == ()
