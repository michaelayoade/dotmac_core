"""The checks that every shown line rests on."""

from collections.abc import Callable

from dotmac_core.fields import DefinitionError


class NotAsExpected(Exception):
    """Something shown here did not behave as it should."""


def expect(actual: object, expected: object) -> None:
    if actual != expected:
        raise NotAsExpected(f"expected {expected!r}, got {actual!r}")


def refused(message: str, action: Callable[[], object]) -> None:
    """Expect a DefinitionError that reads `setting: rule`, as the papers write it."""
    try:
        action()
    except DefinitionError as error:
        expect(f"{error.setting}: {error.rule}", message)
    else:
        raise NotAsExpected(f"nothing was refused, expected {message!r}")


def python_refuses(
    kinds: tuple[type[Exception], ...], action: Callable[[], object]
) -> None:
    """Expect Python's own error, where a paper promises that and no DefinitionError."""
    try:
        action()
    except kinds:
        return
    raise NotAsExpected(f"nothing was raised, expected one of {kinds!r}")


def shown(what: str) -> None:
    print(f"shown {what}")


def wrongly(
    function: Callable[..., object], *given: object, **named: object
) -> Callable[[], object]:
    """A call that no type checker would let through, made to see it refused when it runs.

    This is the only place where the program steps around the types.
    """
    return lambda: function(*given, **named)
