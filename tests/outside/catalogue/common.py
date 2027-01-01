"""The checks that every printed line rests on, and what the application puts together."""

from collections.abc import Callable

from dotmac_core.doctype import AnyDocType
from dotmac_core.fields import DefinitionError
from dotmac_core.registry import Owner, Registry
from dotmac_core.structure import Structure
from outside_catalogue.assembly import OWNERS
from outside_catalogue.base import structures as base_structures
from outside_catalogue.lending import structures as lending_structures
from outside_catalogue.stock import structures as stock_structures

STRUCTURES: tuple[Structure, ...] = (
    *base_structures.STRUCTURES,
    *stock_structures.STRUCTURES,
    *lending_structures.STRUCTURES,
)


class NotAsExpected(Exception):
    """Something shown here did not behave as it should."""


def composed(*changed: AnyDocType) -> Registry:
    """The application with these types in it: in place of those of the same key, or more."""
    types = {one.key: one for owner in OWNERS for one in owner.doctypes}
    types.update((one.key, one) for one in changed)
    names = sorted({key.split(".")[0] for key in types})
    return Registry(
        tuple(
            Owner(
                name,
                tuple(one for key, one in types.items() if key.split(".")[0] == name),
            )
            for name in names
        )
    )


def expect(actual: object, expected: object) -> None:
    if actual != expected:
        raise NotAsExpected(f"expected {expected!r}, got {actual!r}")


def refuses(
    setting: str, wrong: Callable[[], object], corrected: Callable[[], object]
) -> None:
    """The wrong declaration names this setting, and the corrected one is accepted.

    The English rule is not looked at: no wording is promised.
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
