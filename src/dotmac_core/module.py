"""What a module says of itself: its name, what it needs and what it brings.

Each rule that one module alone can show is judged when it is declared, so its
author is told. The rules go one after the other; in each the lowest comes first.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Final, TypeGuard, final

from dotmac_core.declared import check_name
from dotmac_core.doctype import AnyDocType
from dotmac_core.fields import DefinitionError
from dotmac_core.graph import check_waits, link_at
from dotmac_core.lifecycle import Life, Lifecycle, NoLifecycle
from dotmac_core.link import Pointer
from dotmac_core.registry import Owner, Registry
from dotmac_core.schema import Member
from dotmac_core.structure import Owned, Reverse, Structure, Tree

#: The source of a customer's fields; no module has this name.
CUSTOM: Final = "custom"
#: The owner of the Kernel's own DocTypes; no module has this name.
KERNEL: Final = "kernel"
_HIGHEST: Final = 999999999


def _check_module_name(name: object) -> None:
    check_name(name)
    if name in (CUSTOM, KERNEL):
        raise DefinitionError(str(name), "must not be the name of a module")


def _is_version(value: object) -> TypeGuard[int]:
    return type(value) is int and 1 <= value <= _HIGHEST


def _is_truth(value: object) -> bool:
    return type(value) is bool


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class Needs:
    """Which other module is needed, and from which version to which."""

    module: str
    lowest: int
    highest: int
    optional: bool = False

    def __post_init__(self) -> None:
        """Refuse a need that makes no sense."""
        _check_module_name(self.module)
        ends: tuple[object, object] = (self.lowest, self.highest)
        if not all(_is_version(end) for end in ends) or self.lowest > self.highest:
            rule = "must be needed from a lowest to a highest version, 1 to 999999999"
            raise DefinitionError(self.module, rule)
        if not _is_truth(self.optional):
            rule = "must be optional or not: True or False"
            raise DefinitionError(self.module, rule)


def _is_tuple(value: object) -> TypeGuard[tuple[object, ...]]:
    return type(value) is tuple


def _is_need(value: object) -> TypeGuard[Needs]:
    return type(value) is Needs


def _is_structure(value: object) -> TypeGuard[Structure]:
    return type(value) is Owned or type(value) is Tree or type(value) is Reverse


def _is_life(value: object) -> TypeGuard[Life]:
    return type(value) is Lifecycle or type(value) is NoLifecycle


def _all_of[T](
    name: str, said: object, is_one: Callable[[object], TypeGuard[T]], what: str
) -> tuple[T, ...]:
    """Give a tuple back if all in it are of the asked class."""
    if _is_tuple(said):
        found = tuple(one for one in said if is_one(one))
        if len(found) == len(said):
            return found
    raise DefinitionError(name, f"must have a tuple of {what}")


def _twice(said: list[str]) -> str | None:
    return min((one for one in said if said.count(one) > 1), default=None)


def _owner_of(key: str) -> str:
    return key.partition(".")[0]


def _sources(doctype: AnyDocType) -> str:
    """Name who added fields to a DocType; empty if nobody did."""
    return ", ".join(sorted({one.source for one in doctype.schema.members} - {""}))


def _check_plain(doctypes: Iterable[AnyDocType]) -> None:
    """Refuse a DocType that arrives extended, the lowest first."""
    found = [(one.key, _sources(one)) for one in doctypes if _sources(one)]
    if found:
        key, sources = min(found)
        raise DefinitionError(key, f"must come without the fields of {sources}")


def _described(one: Structure) -> AnyDocType:
    """Give the DocType that a structure is about: of a way back, its source."""
    return one.source if isinstance(one, Reverse) else one.doctype


def _check_brought(
    name: str, brought: tuple[AnyDocType, ...], described: Iterable[AnyDocType]
) -> None:
    others = [one.key for one in described if one not in brought]
    if others:
        rule = f"must bring the {min(others)} that it describes"
        raise DefinitionError(name, rule)


def _order(one: Structure) -> tuple[str, str, str, str, int]:
    """Key, link, kind and name; then what two of the same may differ in.

    A way back is called by its name, owned rows by the field of their order, and a
    tree by its link. No other end is extended here, so only its revision is left.
    """
    name = (
        one.name
        if isinstance(one, Reverse)
        else one.order
        if isinstance(one, Owned)
        else one.by
    )
    about = _described(one)
    return about.key, one.by, type(one).__name__, name, one.doctype.revision


def _doctype_key(one: Life) -> str:
    return one.doctype.key


def _check_lives(
    name: str, doctypes: tuple[AnyDocType, ...], lives: tuple[Life, ...]
) -> None:
    _check_brought(name, doctypes, [one.doctype for one in lives])
    said = [one.doctype.key for one in lives]
    twice = _twice(said)
    if twice:
        raise DefinitionError(twice, "must have one lifecycle")
    forgotten = [one.key for one in doctypes if one.key not in said]
    if forgotten:
        rule = "must have a lifecycle, or NoLifecycle"
        raise DefinitionError(min(forgotten), rule)


type _Link = tuple[str, Member, Pointer]


def _place_of(one: _Link) -> str:
    return one[0]


def _target_module(one: _Link) -> str:
    return _owner_of(one[2].target)


def _links(doctypes: tuple[AnyDocType, ...]) -> list[_Link]:
    """Give every link with its place; refuse a reference that is no ``Link``."""
    places = {
        f"{doctype.key}.{member.key}": member
        for doctype in doctypes
        for member in doctype.schema.members
    }
    found: list[_Link] = []
    for where in sorted(places):
        link = link_at(where, places[where])
        if link is not None:
            found.append((where, places[where], link))
    return found


def _check_pointing(
    name: str,
    links: list[_Link],
    needs: tuple[Needs, ...],
    structures: tuple[Structure, ...],
) -> None:
    """Refuse a link to another module that isn't right for what is needed.

    The links come in the order of their places.
    """
    abroad = [one for one in links if _target_module(one) != name]
    for where, _, link in abroad:
        if isinstance(link.to, str):
            rule = f"must be written without quotes, since {link.target}"
            owner = _owner_of(link.target)
            raise DefinitionError(where, f"{rule} belongs to {owner}")
    optional = {one.module: one.optional for one in needs}
    # By the module that is pointed to; within one, the places stay in their order.
    by_module = sorted(abroad, key=_target_module)
    unsaid = [one for one in by_module if _target_module(one) not in optional]
    if unsaid:
        owner = _target_module(unsaid[0])
        rule = f"must need {owner} to point there with {_place_of(unsaid[0])}"
        raise DefinitionError(name, rule)
    rows = [
        (_owner_of(one.owner), f"{one.doctype.key}.{one.by}")
        for one in structures
        if isinstance(one, Owned) and optional.get(_owner_of(one.owner))
    ]
    if rows:
        owner, where = min(rows)
        rule = f"must need {owner}, not optionally, since {where} says who owns"
        raise DefinitionError(name, f"{rule} each row")
    for where, member, link in by_module:
        if optional[_owner_of(link.target)]:
            check_waits(where, member, link.target)


def _need_name(one: Needs) -> str:
    return one.module


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class Module:
    """One module as its author declares it; each tuple is kept in one order."""

    name: str
    version: int
    stores: bool
    needs: tuple[Needs, ...] = ()
    doctypes: tuple[AnyDocType, ...] = ()
    structures: tuple[Structure, ...] = ()
    lives: tuple[Life, ...] = ()

    def __post_init__(self) -> None:
        """Refuse what this module alone can show to be wrong."""
        name = self.name
        _check_module_name(name)
        if not _is_version(self.version):
            rule = "must have a version from 1 to 999999999"
            raise DefinitionError(name, rule)
        if not _is_truth(self.stores):
            rule = "must store something or not: True or False"
            raise DefinitionError(name, rule)
        needs = _all_of(name, self.needs, _is_need, "needs")
        needed = [one.module for one in needs]
        if name in needed:
            raise DefinitionError(name, "must not need itself")
        twice = _twice(needed)
        if twice:
            raise DefinitionError(name, f"must need {twice} once")
        doctypes = Registry((Owner(name, self.doctypes),)).doctypes
        _check_plain(doctypes)
        structures = _all_of(name, self.structures, _is_structure, "structures")
        _check_brought(name, doctypes, [_described(one) for one in structures])
        _check_plain(one.doctype for one in structures if isinstance(one, Reverse))
        lives = _all_of(name, self.lives, _is_life, "lifecycles")
        _check_lives(name, doctypes, lives)
        _check_pointing(name, _links(doctypes), needs, structures)
        # Each is said with its type first: ``object`` would leave it open.
        needs = tuple(sorted(needs, key=_need_name))
        structures = tuple(sorted(structures, key=_order))
        lives = tuple(sorted(lives, key=_doctype_key))
        object.__setattr__(self, "needs", needs)
        object.__setattr__(self, "doctypes", doctypes)
        object.__setattr__(self, "structures", structures)
        object.__setattr__(self, "lives", lives)
