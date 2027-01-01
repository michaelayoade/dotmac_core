"""The DocTypes of one application with every link looked up, or why there is none.

First all DocTypes are there, then all links are looked up, so the order in which
they are given doesn't count.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from enum import Enum
from itertools import combinations
from typing import TypeGuard, final

from dotmac_core.declared import check_name
from dotmac_core.doctype import AnyDocType, check_doctype
from dotmac_core.fields import MISSING, DefinitionError, derives, shown
from dotmac_core.link import Pointer, link_of, may_be_null
from dotmac_core.registry import Registry
from dotmac_core.schema import Member, Record
from dotmac_core.snapshot import Ref
from dotmac_core.structure import Owned, Reverse, Structure, Tree, check_structures


@final
class Bond(Enum):
    """What the end of a link is for its start; ``LINK`` is nothing more."""

    LINK = "link"
    OWNER = "owner"
    PARENT = "parent"


@final
@dataclass(frozen=True, slots=True)
class Connection:
    """A link with both its ends."""

    start: AnyDocType
    by: str
    end: AnyDocType
    bond: Bond
    order: str
    reverse: str


@final
@dataclass(frozen=True, slots=True)
class Inactive:
    """A link to a module that may be absent, and is."""

    start: AnyDocType
    by: str
    target: str
    reverse: str


def check_waits(where: str, member: Member, target: str) -> None:
    """Refuse a link that can't wait for its module: null first, then the default."""
    since = f"since {target.partition('.')[0]} may be absent"
    if not may_be_null(member):
        raise DefinitionError(where, f"must be optional, {since}")
    if member.default is not None and member.default is not MISSING:
        rule = f"must not have a reference as its default, {since}"
        raise DefinitionError(where, rule)


def link_at(where: str, member: Member) -> Pointer | None:
    """Give the link of a field; refuse a reference that is no ``Link``."""
    link = link_of(member)
    if link is None and derives(member.value_type, Ref):
        raise DefinitionError(where, "must be a Link, since its values are references")
    return link


#: What a link or a way back says of the class of a DocType: the class itself, or
#: the module and name that stand between quotes.
type _Claim = type[object] | tuple[str, str]


def _claim(record: type[Record], member: Member, link: Pointer) -> _Claim | None:
    """Give what a link says of its target; ``None`` if quotes can't be used there."""
    to = link.to
    if not isinstance(to, str):
        return to
    if member.source:
        return None
    around = record.__qualname__.split(".")[:-1]
    itself = to == record.__name__
    if "<locals>" in around:  # only directly in the function, and only itself
        return record if itself and around[-1] == "<locals>" else None
    return record if itself and not around else (record.__module__, to)


def _spot(claim: _Claim) -> tuple[str, str]:
    if isinstance(claim, tuple):
        return claim
    return claim.__module__, claim.__qualname__


def _differ(first: _Claim, second: _Claim) -> bool:
    if isinstance(first, tuple) or isinstance(second, tuple):
        return _spot(first) != _spot(second)
    return first is not second


@dataclass(eq=False)  # only read: never compared or hashed
class _Seen:
    """A link as the registry has it; ``end`` is ``None`` while it is inactive."""

    start: AnyDocType
    member: Member
    target: str
    end: AnyDocType | None
    claim: _Claim


def _is_frozenset(value: object) -> TypeGuard[frozenset[object]]:
    return type(value) is frozenset


def _check_absent(may_be_absent: object) -> None:
    setting, rule = "may_be_absent", "must be a frozen set of names"
    if not _is_frozenset(may_be_absent):
        raise DefinitionError(setting, rule)
    try:
        for one in may_be_absent:
            check_name(one)
    except DefinitionError:
        raise DefinitionError(setting, rule) from None


def _look_up(registry: Registry, may_be_absent: frozenset[str]) -> list[_Seen]:
    """Judge each link, all of one before the next."""
    kinds = {one.key: one for one in registry.doctypes}
    there = {owner.name for owner in registry.owners}
    spots = [_spot(one.record) for one in registry.doctypes]
    found: list[_Seen] = []
    for start in registry.doctypes:  # in the order of the keys
        for member in start.schema.members:
            where = f"{start.key}.{member.key}"
            link = link_at(where, member)
            if link is None:
                continue
            end = kinds.get(link.target)
            if end is None:
                owner = link.target.partition(".")[0]
                if owner in there or owner not in may_be_absent:
                    raise DefinitionError(where, f"must have its target {link.target}")
                check_waits(where, member, link.target)
            claim = _claim(start.record, member, link)
            fits = claim is not None
            if claim is not None and end is not None and claim is not Record:
                # A quoted name means one class of the registry, not one of two.
                fits = not _differ(claim, end.record) and (
                    not isinstance(claim, tuple) or spots.count(claim) == 1
                )
            if claim is None or not fits:
                rule = f"must be written as the class of {link.target}"
                raise DefinitionError(where, rule)
            found.append(_Seen(start, member, link.target, end, claim))
    return found


#: A DocType as a structure describes it, after the name of that structure.
type _Said = tuple[str, AnyDocType]
#: The revisions that don't agree, each with who says it, if any, and the rule
#: about the class. Numbers and no message: only the one told is made into words.
type _Broken = tuple[tuple[tuple[int, str], ...], str]


def _place(one: Structure) -> str:
    """Name a structure: by its way back, or by the link that it is about."""
    return f"{one.doctype.key}.{one.key if isinstance(one, Reverse) else one.by}"


def _lowest_saying(said: Sequence[_Said], number: int) -> tuple[int, str]:
    return number, min(place for place, one in said if one.revision == number)


def _check_present(one: AnyDocType, said: Sequence[_Said]) -> _Broken:
    """Give what the structures' descriptions of a DocType break."""
    others = sorted({other.revision for _, other in said} - {one.revision})
    revisions: tuple[tuple[int, str], ...] = ()
    if others:  # the number of the registry comes first, with nobody who says it
        revisions = ((one.revision, ""), _lowest_saying(said, others[0]))
    unlike = [place for place, other in said if other.record is not one.record]
    record = ""
    if unlike:
        rule = "must be described with the class that is in the registry"
        record = f"{rule}, unlike {min(unlike)}"
    return revisions, record


def _label(claim: tuple[str, _Claim]) -> str:
    return claim[0]


def _check_absent_kind(
    said: Sequence[_Said], claims: list[tuple[str, _Claim]]
) -> _Broken:
    """Give what the descriptions of an absent DocType break."""
    numbers = sorted({one.revision for _, one in said})
    two = numbers[:2] if len(numbers) > 1 else []
    revisions = tuple(_lowest_saying(said, number) for number in two)
    ordered = sorted(claims, key=_label)
    for (first, one), (second, other) in combinations(ordered, 2):
        if _differ(one, other):
            record = f"must be described with one class, not those of {first}"
            return revisions, f"{record} and {second}"
    return revisions, ""


def _revision_rule(said: tuple[tuple[int, str], ...]) -> str:
    (first, who), (other, whom) = said
    one, two = shown(first), shown(other)
    if not who:  # the number of the registry, which nobody has to say
        return f"must be described in revision {one}, not {two}, as {whom} says"
    rule = f"must be described in one revision, not {one}, as {who} says"
    return f"{rule}, and {two}, as {whom} says"


def _check_there(
    kinds: Mapping[str, AnyDocType],
    structures: tuple[Structure, ...],
    seen: list[_Seen],
) -> None:
    """Refuse a structure about what isn't there, and a way back that dangles."""
    missing = [
        one.doctype.key
        for one in structures
        if not isinstance(one, Reverse) and one.doctype.key not in kinds
    ]
    if missing:
        raise DefinitionError(min(missing), "must be in the registry")
    carried = {(one.start.key, one.member.key) for one in seen if one.end is None}
    dangling: list[tuple[str, str, str]] = []
    for way in (one for one in structures if isinstance(one, Reverse)):
        target, source = way.doctype.key, way.source.key
        if source in kinds and (target in kinds or (source, way.by) in carried):
            continue
        lost = min(end for end in (target, source) if end not in kinds)
        dangling.append((target, way.key, lost))
    if dangling:
        target, whole, lost = min(dangling)
        place, rule = (
            f"{target}.{whole}",
            f"must have both ends, and {lost} isn't there",
        )
        raise DefinitionError(place, rule)


def _check_described(
    kinds: Mapping[str, AnyDocType],
    structures: tuple[Structure, ...],
    seen: list[_Seen],
) -> None:
    """Refuse descriptions of one DocType that don't agree."""
    ways = [one for one in structures if isinstance(one, Reverse)]
    gone = [one for one in seen if one.end is None]
    named = [(_place(one), one.doctype) for one in structures]
    named += [(_place(way), way.source) for way in ways]
    rules: dict[str, _Broken] = {}
    for key in {one.key for _, one in named} | {one.target for one in gone}:
        said = [(place, one) for place, one in named if one.key == key]
        if key in kinds:
            rules[key] = _check_present(kinds[key], said)
            continue
        claims = [
            (f"{one.start.key}.{one.member.key}", one.claim)
            for one in gone
            if one.target == key and one.claim is not Record
        ]
        claims += [
            (f"{key}.{way.key}", way.doctype.record)
            for way in ways
            if way.doctype.key == key
        ]
        rules[key] = _check_absent_kind(said, claims)
    for key in sorted(rules):  # every revision before any class
        if rules[key][0]:
            raise DefinitionError(key, _revision_rule(rules[key][0]))
    for key in sorted(rules):
        if rules[key][1]:
            raise DefinitionError(key, rules[key][1])


def _check_fields(
    kinds: Mapping[str, AnyDocType], structures: tuple[Structure, ...]
) -> None:
    """Refuse a way back that has the name of a field in the registry."""
    taken = [
        (one.doctype.key, one.key)
        for one in structures
        if isinstance(one, Reverse)
        and one.doctype.key in kinds
        and any(part.key == one.key for part in kinds[one.doctype.key].schema.members)
    ]
    if taken:
        place = ".".join(min(taken))
        raise DefinitionError(place, "must not be a field too")


@final
@dataclass(frozen=True, slots=True)
class Graph:
    """Which DocType of a registry points to which."""

    registry: Registry = field(init=False)
    links: tuple[Connection, ...] = field(init=False)
    inactive: tuple[Inactive, ...] = field(init=False)

    def __init__(
        self,
        registry: Registry,
        structures: tuple[Structure, ...] = (),
        may_be_absent: frozenset[str] = frozenset(),
    ) -> None:
        """Refuse what doesn't fit together; there is no half of a graph."""
        given: object = registry
        if type(given) is not Registry:
            setting = "registry"
            raise DefinitionError(setting, "must be a Registry")
        _check_absent(may_be_absent)
        check_structures(structures)
        # From here on each structure is exactly one of the three.
        seen = _look_up(registry, may_be_absent)
        kinds = {one.key: one for one in registry.doctypes}
        _check_there(kinds, structures, seen)
        _check_described(kinds, structures, seen)
        _check_fields(kinds, structures)

        orders = {
            (one.doctype.key, one.by): one.order
            for one in structures
            if isinstance(one, Owned)
        }
        trees = {
            (one.doctype.key, one.by) for one in structures if isinstance(one, Tree)
        }
        backs = {
            (one.source.key, one.by): one.key
            for one in structures
            if isinstance(one, Reverse)
        }
        links: list[Connection] = []
        inactive: list[Inactive] = []
        for one in seen:
            at = (one.start.key, one.member.key)
            back = backs.get(at, "")
            if one.end is None:
                gone = Inactive(one.start, one.member.key, one.target, back)
                inactive.append(gone)
                continue
            bond = Bond.PARENT if at in trees else Bond.LINK
            bond = Bond.OWNER if at in orders else bond
            order = orders.get(at, "")
            links.append(
                Connection(one.start, one.member.key, one.end, bond, order, back)
            )
        object.__setattr__(self, "registry", registry)
        kept: tuple[Connection, ...] = tuple(links)
        absent: tuple[Inactive, ...] = tuple(inactive)
        object.__setattr__(self, "links", kept)
        object.__setattr__(self, "inactive", absent)

    def pointing_to(self, doctype: AnyDocType) -> tuple[Connection, ...]:
        """Give all links that end there."""
        check_doctype(doctype)
        if not any(
            one.key == doctype.key
            and one.revision == doctype.revision
            and one.record is doctype.record
            for one in self.registry.doctypes
        ):
            raise DefinitionError(doctype.key, "must be in the registry")
        return tuple(one for one in self.links if one.end.key == doctype.key)
