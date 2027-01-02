"""One application from the modules that the host hands over.

It judges what is said between them. It stores, runs and grants nothing.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import TypeGuard, final

from dotmac_core.declared import check_name
from dotmac_core.fields import DefinitionError
from dotmac_core.graph import Graph
from dotmac_core.module import Module
from dotmac_core.registry import Owner, Registry


@final
class Presence(Enum):
    """Whether a module is there, and whether it is on."""

    ABSENT = auto()
    INSTALLED = auto()
    ENABLED = auto()


def _is_tuple(value: object) -> TypeGuard[tuple[object, ...]]:
    return type(value) is tuple


def _is_frozenset(value: object) -> TypeGuard[frozenset[object]]:
    return type(value) is frozenset


def _is_module(value: object) -> TypeGuard[Module]:
    return type(value) is Module


def _is_name(value: object) -> TypeGuard[str]:
    try:
        check_name(value)
    except DefinitionError:
        return False
    return True


def _name_of(module: Module) -> str:
    return module.name


def _modules(said: object) -> tuple[Module, ...]:
    if _is_tuple(said):
        found = tuple(one for one in said if _is_module(one))
        if len(found) == len(said):
            return found
    setting = "installed"
    raise DefinitionError(setting, "must be a tuple of modules")


def _names(said: object) -> frozenset[str]:
    if _is_frozenset(said):
        found = frozenset(one for one in said if _is_name(one))
        if len(found) == len(said):
            return found
    setting = "enabled"
    raise DefinitionError(setting, "must be a frozen set of names")


def _check_there(modules: tuple[Module, ...], on: frozenset[str]) -> None:
    """Refuse a module that is there twice, or on without being there."""
    names = [one.name for one in modules]
    twice = min((one for one in names if names.count(one) > 1), default=None)
    if twice:
        raise DefinitionError(twice, "must be installed once")
    unknown = on.difference(names)
    if unknown:
        raise DefinitionError(min(unknown), "must be installed to be enabled")


def _check_needs(installed: Mapping[str, Module], on: frozenset[str]) -> None:
    """Refuse a need that isn't met; ``installed`` is in the order of the names."""
    needs = [(one.name, need) for one in installed.values() for need in one.needs]
    required = [(who, need.module) for who, need in needs if not need.optional]
    missing = [module for _, module in required if module not in installed]
    if missing:
        first = min(missing)
        who = ", ".join(who for who, module in required if module == first)
        raise DefinitionError(first, f"must be installed, needed by {who}")
    unfit = [
        (need.module, who, f"{who} ({need.lowest} to {need.highest})")
        for who, need in needs
        if need.module in installed
        and not need.lowest <= installed[need.module].version <= need.highest
    ]
    if unfit:
        first = min(unfit)[0]
        whom = ", ".join(said for module, _, said in unfit if module == first)
        rule = f"must have a version that fits, not {installed[first].version}"
        raise DefinitionError(first, f"{rule}, for {whom}")
    off = [(who, module) for who, module in required if who in on and module not in on]
    if off:
        first = min(module for _, module in off)
        who = ", ".join(who for who, module in off if module == first)
        raise DefinitionError(first, f"must be enabled, needed by {who}")


def _reached(start: str, needed: Mapping[str, list[str]]) -> set[str]:
    """Give all that a module needs, by way of others too."""
    found: set[str] = set()
    waiting = list(needed[start])
    while waiting:
        one = waiting.pop()
        if one not in found:
            found.add(one)
            waiting += needed[one]
    return found


def _check_circle(installed: Mapping[str, Module]) -> None:
    """Refuse required needs that go round; name the circle with the lowest name."""
    needed = {
        name: [need.module for need in one.needs if not need.optional]
        for name, one in installed.items()
    }
    reached = {name: _reached(name, needed) for name in needed}
    for name in needed:
        if name in reached[name]:
            circle = sorted(one for one in reached[name] if name in reached[one])
            raise DefinitionError(", ".join(circle), "must not need each other")


def _graph(modules: tuple[Module, ...]) -> Graph:
    """Let these modules fit together, or say why not."""
    registry = Registry(tuple(Owner(one.name, one.doctypes) for one in modules))
    structures = tuple(part for one in modules for part in one.structures)
    absent = frozenset(
        need.module for one in modules for need in one.needs if need.optional
    )
    return Graph(registry, structures, absent)


@final
@dataclass(frozen=True, slots=True)
class Assembly:
    """The modules of one application, and the graph of those that are on."""

    # So ``replace`` is refused: another choice is another assembly.
    installed: tuple[Module, ...] = field(init=False)
    enabled: tuple[Module, ...] = field(init=False)
    graph: Graph = field(init=False)

    def __init__(
        self, installed: tuple[Module, ...], *, enabled: frozenset[str]
    ) -> None:
        """Refuse what doesn't fit together; there is no half of an application."""
        modules = _modules(installed)
        on = _names(enabled)
        _check_there(modules, on)
        ordered = tuple(sorted(modules, key=_name_of))
        by_name = {one.name: one for one in ordered}
        _check_needs(by_name, on)
        _check_circle(by_name)
        _graph(ordered)  # all that is installed has to fit, also what is off
        chosen = tuple(one for one in ordered if one.name in on)
        graph = _graph(chosen)
        object.__setattr__(self, "installed", ordered)
        object.__setattr__(self, "enabled", chosen)
        object.__setattr__(self, "graph", graph)

    def presence(self, module: str) -> Presence:
        """Say whether a module is absent, installed or on."""
        check_name(module)
        if any(one.name == module for one in self.enabled):
            return Presence.ENABLED
        if any(one.name == module for one in self.installed):
            return Presence.INSTALLED
        return Presence.ABSENT
