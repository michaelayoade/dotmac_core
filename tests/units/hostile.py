"""What a host that fails or answers wrongly does, for K11a and K11b.

The secret stands for what a host's text may hold, such as another tenant's data
(DEC-035). The parts here carry only what a test says.
"""

import builtins
import traceback
from functools import partial
from typing import Final, override

from fixed import gives, read

from dotmac_core.actor import EntryError
from dotmac_core.fields import DefinitionError

HELD: Final = "tenant-b-secret-8f2c"


class Own(Exception):  # noqa: N818  # the host's own class, with whatever name
    """An exception that the core has never seen."""


def noted() -> Own:
    one = Own()
    one.add_note(HELD)
    return one


def of_python(one: type[Exception]) -> Exception:
    """Make an exception of one of Python's classes, with the secret in it."""
    if one is UnicodeDecodeError:
        return UnicodeDecodeError("utf-8", HELD.encode(), 0, 1, HELD)
    if one is UnicodeEncodeError:
        return UnicodeEncodeError("utf-8", HELD, 0, 1, HELD)
    if one is UnicodeTranslateError:
        return UnicodeTranslateError(HELD, 0, 1, HELD)
    if issubclass(one, BaseExceptionGroup):
        return one(HELD, [ValueError(HELD)])
    return one(HELD)


#: Every class of exception that Python has built in, found and not listed.
OF_PYTHON: Final = tuple(
    dict.fromkeys(
        one
        for one in vars(builtins).values()
        if isinstance(one, type) and issubclass(one, Exception)
    )
)
#: Every kind that a later builder might treat apart from the others.
RAISED: Final = {
    **{f"python {one.__name__}": partial(of_python, one) for one in OF_PYTHON},
    "runtime": lambda: RuntimeError(HELD),
    "key": lambda: KeyError(HELD),
    "attribute": lambda: AttributeError(HELD),
    "type": lambda: TypeError(HELD),
    "value": lambda: ValueError(HELD),
    "a definition error": partial(DefinitionError, HELD, HELD),
    "an entry error": partial(EntryError, HELD),
    "a group": lambda: ExceptionGroup(HELD, [ValueError(HELD)]),
    "with a note": noted,
}


class Hostile:
    """An answer that fails, with the secret, whatever it is asked but its class."""

    def _fail(self, *_: object) -> object:
        raise RuntimeError(HELD)

    __eq__ = __ne__ = __bool__ = __len__ = __iter__ = _fail  # type: ignore[assignment]
    __getitem__ = _fail
    __hash__ = __str__ = __format__ = __contains__ = __call__ = _fail  # type: ignore[assignment]

    @override
    def __repr__(self) -> str:
        raise RuntimeError(HELD)

    @override
    def __getattribute__(self, name: str) -> object:
        raise RuntimeError(HELD)


def shown(error: Exception) -> str:
    """Give all that a log could get from an exception."""
    texts = [
        gives(str, error),
        gives(repr, error),
        gives(repr, read(error, "args")),
        gives(repr, gives(vars, error)),
        "".join(gives(traceback.format_exception, error)),
    ]
    return "\n".join(texts)


def kept_nothing(error: Exception, part: str) -> None:
    """Judge the refusal for a failed part (K11a: "If a part of the host fails")."""
    got = (
        gives(type, error),
        read(error, "part"),
        gives(str, error),
        read(error, "__cause__"),
        read(error, "__context__"),
        gives(vars, error),
    )
    same = got == (
        EntryError,
        part,
        f"{part}: gave no answer",
        None,
        None,
        {"part": part},
    )
    assert same, part
    leaked = HELD in shown(error)
    assert not leaked, part
