"""One question for every definition and answer: does it stay as it was made?"""

from collections.abc import Callable
from dataclasses import FrozenInstanceError, fields


def tried[**P, T](
    call: Callable[P, T], /, *args: P.args, **kwargs: P.kwargs
) -> T | Exception:
    """Give what one call gives, or what it raised: an assertion then says which.

    The call is given with its arguments ready, so that a failure in making them
    is an exception of the test and no answer of the call.
    """
    try:
        return call(*args, **kwargs)
    except Exception as raised:  # noqa: BLE001
        return raised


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
