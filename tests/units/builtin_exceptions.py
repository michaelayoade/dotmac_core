"""Every built-in exception, made: for the sentences about what raises.

Taken from ``builtins``, so that a new Python brings its own.
"""

import builtins

_WHY = "no number"
#: What a class takes that isn't made from a text alone.
_NEEDS: dict[type[BaseException], tuple[object, ...]] = {
    # A group needs what it groups. The one of every kind is given a stop, as a
    # group of exceptions alone is made an ``ExceptionGroup``.
    BaseExceptionGroup: (_WHY, [KeyboardInterrupt(_WHY)]),
    ExceptionGroup: (_WHY, [RuntimeError(_WHY)]),
    UnicodeDecodeError: ("utf-8", b"x", 0, 1, _WHY),
    UnicodeEncodeError: ("utf-8", "x", 0, 1, _WHY),
    UnicodeTranslateError: ("x", 0, 1, _WHY),
}


def exception_classes() -> list[type[BaseException]]:
    """Give every built-in exception class once, by its name."""
    found: set[type[BaseException]] = {
        one
        for one in vars(builtins).values()
        if isinstance(one, type) and issubclass(one, BaseException)
    }
    return sorted(found, key=lambda one: one.__name__)


def made(of: type[BaseException]) -> BaseException:
    """Make one of a built-in exception class."""
    return of(*_NEEDS.get(of, (_WHY,)))
