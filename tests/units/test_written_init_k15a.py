"""What ``test_written_init.py`` asks that needs K15a: a move."""

from enum import Enum
from operator import eq

import pytest
from fixed import gives
from test_written_init import test_it_behaves_as_before as behaves

from dotmac_core.lifecycle import Move


class State(Enum):
    NEW = 1


@pytest.mark.parametrize(
    ("kind", "parts", "shown"),
    [
        (
            Move,
            {"code": "go", "before": State.NEW, "after": State.NEW, "needs": ("a",)},
            "Move(go: NEW -> NEW, needs ('a',))",
        )
    ],
    ids=["Move-parts4-Move(go: NEW -> NEW, needs ('a',))"],
)
def test_it_behaves_as_before(kind: type, parts: dict[str, object], shown: str) -> None:
    behaves(kind, parts, shown)


def test_needs_may_be_left_out() -> None:
    claim = gives(eq, gives(Move, "go", State.NEW, State.NEW).needs, ())
    assert claim
