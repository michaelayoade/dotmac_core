"""One question for every definition and answer: does it stay as it was made?"""

import re
from collections.abc import Callable
from dataclasses import FrozenInstanceError, fields
from itertools import product
from operator import eq, ne


def gives[**P, T](call: Callable[P, T], /, *args: P.args, **kwargs: P.kwargs) -> T:
    """Give what a valid call answers; that it raises is a failed claim about it.

    An exception that is returned is no answer either. The record names the line
    of the test that called: this frame is left out of it.
    """
    __tracebackhide__ = True
    try:
        answer = call(*args, **kwargs)
    except Exception as raised:
        message = f"{type(raised).__name__}: {raised}"
        raise AssertionError(message) from raised
    assert not isinstance(answer, BaseException), (
        "an exception was returned, not raised"
    )
    return answer


def said[**P](call: Callable[P, object], /, *args: P.args, **kwargs: P.kwargs) -> str:
    """Name what one call raised, with its message; ``made`` if nothing was.

    A returned exception is told apart from both: it was not raised.
    """
    try:
        answer = call(*args, **kwargs)
    except Exception as raised:  # noqa: BLE001  # its text is what is asserted
        return f"{type(raised).__name__}: {raised}"
    if isinstance(answer, BaseException):
        return "an exception was returned, not raised"
    return "made"


def assert_fixed(answer: object) -> None:
    __tracebackhide__ = True
    for name in ["extra", *(field.name for field in fields(answer))]:
        refused: object = None
        try:
            setattr(answer, name, 1)
        except Exception as raised:  # noqa: BLE001  # its class is asserted
            refused = raised
        assert isinstance(refused, (FrozenInstanceError, TypeError)), repr(refused)
    assert not hasattr(answer, "__dict__")


def anew(text: str) -> str:
    """An equal text in an object of its own, as one read at runtime is."""
    again = "".join(list(text))
    assert again == text
    assert again is not text
    return again


def again(words: str, bad: Callable[[], object], good: Callable[[], object]) -> None:
    """Refuse the very same call twice running, and again after a good one."""
    __tracebackhide__ = True
    first, second = said(bad), said(bad)
    assert (first, second) == (words, words)
    gives(good)
    assert said(bad) == words


def told_apart(*pairs: tuple[object, object], hashed: bool = True) -> None:
    """Equality and hash of a class, asked the same way for every class.

    Each pair is two equal ones made apart, and no pair equals another; write the
    pairs so that each differs from the first in exactly one part. Equal ones have
    one hash and are one key; unequal ones stay two keys, whatever their hashes.
    ``hashed=False`` is for a class that the paper gives no hash.
    """
    __tracebackhide__ = True
    for (i, (one, _)), (j, (_, two)) in product(enumerate(pairs), repeat=2):
        assert gives(eq, one, two) is (i == j), (i, j)
        assert gives(ne, one, two) is (i != j), (i, j)
        if not hashed:
            continue
        assert len(gives(set, (one, two))) == (1 if i == j else 2), (i, j)
        held = gives(dict, ((one, i),))
        assert gives(held.get, two) == (i if i == j else None), (i, j)
        if i == j:
            assert gives(hash, one) == gives(hash, two), i


def namesake(one: type[object]) -> object:
    """Give an object of another class with the same name, as two modules may have."""
    return type(one.__name__, (), {})()


def refuses[**P](
    kind: type[Exception] | tuple[type[Exception], ...],
    call: Callable[P, object],
    /,
    *args: P.args,
    **kwargs: P.kwargs,
) -> Exception:
    """Give the refusal of a call that the paper refuses with this kind of exception.

    Any other exception, or none, is a failed claim: ``pytest.raises`` would let
    another one through as a crash.
    """
    __tracebackhide__ = True
    try:
        call(*args, **kwargs)
    except kind as raised:
        return raised
    except Exception as raised:
        message = f"{type(raised).__name__}, not the refusal"
        raise AssertionError(message) from raised
    message = "made, not refused"
    raise AssertionError(message)


def read(one: object, name: str) -> object:
    """Give a property of an object; that reading it raises is a failed claim."""
    __tracebackhide__ = True
    return gives(getattr, one, name)


#: Letters, digits and marks that look like ASCII ones, or show as nothing.
_ODD = "\u00e9\u0430\u0660\u2010\u200b\u212a\uff0e\uff4e"
_NAME = r"[A-Za-z][A-Za-z0-9_]*"


def neighbours(right: str) -> list[str]:
    """Every text one character away: added, replaced or removed, at each place."""
    chars = [*map(chr, range(128)), *_ODD]
    places = range(len(right) + 1)
    near = {right[:at] + one + right[at:] for at in places for one in chars}
    near |= {right[:at] + one + right[at + 1 :] for at in places for one in chars}
    near |= {right[:at] + right[at + 1 :] for at in places}
    near.discard(right)
    return sorted(near)


def is_name(text: str) -> bool:
    """A name of K04, said by the paper and not asked of the program."""
    return re.fullmatch(_NAME, text) is not None


def is_key(text: str) -> bool:
    """An owner and a name, as K06a says it."""
    return re.fullmatch(f"{_NAME}[.]{_NAME}", text) is not None
