"""The checks that every printed line rests on."""

from collections.abc import Callable

from dotmac_core.fields import DefinitionError
from dotmac_core.structure import Structure
from outside_catalogue.lending import structures as lending_structures
from outside_catalogue.library import structures as library_structures
from outside_catalogue.stock import structures as stock_structures

# What the application has: every author's structures, and what it may leave out.
STRUCTURES: tuple[Structure, ...] = (
    *library_structures.STRUCTURES,
    *stock_structures.STRUCTURES,
    *lending_structures.STRUCTURES,
)
ABSENT = frozenset({"restore"})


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
