"""Data classes with a written ``__init__`` behave as made ones do."""

import copy
import dataclasses
import pickle
from collections.abc import Callable
from enum import Enum
from operator import eq, ne

import pytest
from fixed import assert_fixed, gives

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
    one = gives(kind, *parts.values())
    claim = gives(repr, one)
    assert claim == shown
    assert kind.__match_args__ == kind.__slots__ == tuple(parts)
    assert [getattr(one, name) for name in parts] == list(parts.values())
    others = (gives(kind, **parts), gives(copy.copy, one), gives(copy.deepcopy, one))
    for other in others:
        same = gives(eq, other, one)
        assert same
        claim_1_8 = gives(hash, other)
        claim_2_8 = gives(hash, one)
        assert claim_1_8 == claim_2_8
    loaded = gives(pickle.loads, gives(pickle.dumps, one))
    same = gives(eq, loaded, one)
    assert same
    for replace in REPLACERS:
        replaced = gives(replace, one)
        same = gives(eq, replaced, one)
        assert same
    assert_fixed(one)


def test_parts_are_matched_by_position_and_replaced() -> None:
    match (
        gives(Accepted, 1),
        gives(Rejected, (2,)),
        gives(TooSmall, 3),
        gives(TooLarge, 4),
    ):
        case Accepted(value), Rejected(errors), TooSmall(low), TooLarge(high):
            assert (value, errors, low, high) == (1, (2,), 3, 4)
        case _:
            pytest.fail("not matched")
    for replace in REPLACERS:
        claim_1_8 = gives(eq, replace(gives(Accepted, 1), value=2), gives(Accepted, 2))
        assert claim_1_8
        claim_2_8 = gives(ne, replace(gives(Accepted, 1), value=2), gives(Accepted, 1))
        assert claim_2_8


def test_needs_may_be_left_out() -> None:
    claim = gives(eq, gives(Move, "go", State.NEW, State.NEW).needs, ())
    assert claim
