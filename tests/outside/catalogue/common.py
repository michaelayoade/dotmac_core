"""The checks that every printed line rests on, and what the application puts together."""

import re
from collections.abc import Callable

from dotmac_core.doctype import AnyDocType
from dotmac_core.fields import DefinitionError
from dotmac_core.graph import Graph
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


def contents(graph: Graph) -> tuple[list[tuple[object, ...]], ...]:
    """What a graph holds, written down as texts and numbers of our own."""
    links: list[tuple[object, ...]] = [
        (
            one.start.key,
            one.start.revision,
            one.by,
            one.end.key,
            one.end.revision,
            one.bond.name,
            one.order,
            one.reverse,
        )
        for one in graph.links
    ]
    inactive: list[tuple[object, ...]] = [
        (one.start.key, one.start.revision, one.by, one.target, one.reverse)
        for one in graph.inactive
    ]
    types: list[tuple[object, ...]] = [
        (one.key, one.revision, id(one.record), *(m.key for m in one.schema.members))
        for one in graph.registry.doctypes
    ]
    return links, inactive, types


def at(text: str, name: str) -> int:
    """Where the name first stands by itself, not as a part of a longer one; -1: nowhere."""
    found = re.search(rf"(?<![\w.]){re.escape(name)}(?!\w|\.\w)", text)
    return -1 if found is None else found.start()


def names_whole(text: str, name: str) -> bool:
    return at(text, name) >= 0


def refuses(
    earlier: Graph,
    setting: str,
    wrong: Callable[[], object],
    corrected: Callable[[], object],
    names: tuple[str, ...] = (),
    ordered: tuple[str, ...] = (),
    unnamed: tuple[str, ...] = (),
) -> None:
    """The wrong declaration names this setting and these, and corrected it is accepted.

    `ordered` are named too, each first standing in this order; `unnamed` are not named.
    The earlier graph is looked at as soon as the refusal is there. The English rule
    is not looked at: no wording is promised.
    """
    noted = contents(earlier)
    try:
        wrong()
    except DefinitionError as error:
        expect(contents(earlier), noted)
        expect(error.setting, setting)
        wanted = (*names, *ordered)
        expect([name for name in wanted if not names_whole(str(error), name)], [])
        expect(sorted(ordered, key=lambda name: at(str(error), name)), list(ordered))
        expect([name for name in unnamed if names_whole(str(error), name)], [])
    else:
        raise NotAsExpected(f"nothing was refused, expected {setting!r}")
    corrected()


def shown(word: str) -> None:
    print(f"shown {word}")


def refused(word: str) -> None:
    print(f"refused {word}")
