"""One question for every definition and answer: does it stay as it was made?"""

from collections.abc import Callable
from dataclasses import FrozenInstanceError, fields
from typing import Protocol

from ready import judge


def tried[**P, T](
    call: Callable[P, T], /, *args: P.args, **kwargs: P.kwargs
) -> T | Exception:
    """Give what one call gives, or what it raised: an assertion then says which.

    The call is given with its arguments ready, so that a failure in making them
    is an exception of the test and no answer of the call. What is handed over is
    judged first, outside the ``try``, with what its step names in the tests: see
    ``ready.py``. Not judged: calls that the program's code makes back into them.
    """
    judge(call, args, dict(kwargs))
    try:
        return call(*args, **kwargs)
    except Exception as raised:  # noqa: BLE001
        return raised


class BadgeReader[T](Protocol):
    def read_badge(self, text: bytes) -> T: ...


def badge_read[T](reader: BadgeReader[T], text: bytes) -> T | None:
    """Read a badge for the stand-in verifier: ``None`` for what is no badge.

    No assertion is made from this. It can't be handed any other call, and
    catches only what reading text raises.
    """
    try:
        return reader.read_badge(text)
    except (ValueError, RecursionError, OverflowError):
        return None


def said[**P](call: Callable[P, object], /, *args: P.args, **kwargs: P.kwargs) -> str:
    """Name what one call raised, with its message; ``made`` if nothing was."""
    answer = tried(call, *args, **kwargs)
    if isinstance(answer, Exception):
        return f"{type(answer).__name__}: {answer}"
    return "made"


def assert_fixed(answer: object) -> None:
    for name in ["extra", *(field.name for field in fields(answer))]:
        refused = tried(setattr, answer, name, 1)
        assert isinstance(refused, (FrozenInstanceError, TypeError))
    assert not hasattr(answer, "__dict__")


def anew(text: str) -> str:
    """An equal text in an object of its own, as one read at runtime is."""
    again = "".join(list(text))
    assert again == text
    assert again is not text
    return again
