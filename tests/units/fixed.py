"""One question for every definition and answer: does it stay as it was made?"""

from collections.abc import Callable
from dataclasses import FrozenInstanceError, fields
from functools import partial


def tried[T](make: Callable[[], T]) -> T | Exception:
    """Give what was made, or what was raised: an assertion then says which."""
    try:
        return make()
    except Exception as raised:  # noqa: BLE001
        return raised


def said(make: Callable[[], object]) -> str:
    """Name what was raised, with its message; ``made`` if nothing was."""
    answer = tried(make)
    if isinstance(answer, Exception):
        return f"{type(answer).__name__}: {answer}"
    return "made"


def assert_fixed(answer: object) -> None:
    for name in ["extra", *(field.name for field in fields(answer))]:
        refused = tried(partial(setattr, answer, name, 1))
        assert isinstance(refused, (FrozenInstanceError, TypeError))
    assert not hasattr(answer, "__dict__")


def anew(text: str) -> str:
    """An equal text in an object of its own, as one read at runtime is."""
    again = "".join(list(text))
    assert again == text
    assert again is not text
    return again
