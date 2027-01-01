"""The checks that every printed line rests on."""

from collections.abc import Callable

from dotmac_core.fields import DefinitionError


class NotAsExpected(Exception):
    """Something shown here did not behave as it should."""


def expect(actual: object, expected: object) -> None:
    if actual != expected:
        raise NotAsExpected(f"expected {expected!r}, got {actual!r}")


def refuses(
    setting: str, wrong: Callable[[], object], corrected: Callable[[], object]
) -> None:
    """The wrong declaration names this setting, and the corrected one is accepted.

    The English rule is not looked at: 0.1 promises no wording.
    """
    try:
        wrong()
    except DefinitionError as error:
        expect(error.setting, setting)
    else:
        raise NotAsExpected(f"nothing was refused, expected {setting!r}")
    corrected()


def shown(word: str) -> None:
    print(f"shown {word}")


def refused(word: str) -> None:
    print(f"refused {word}")
