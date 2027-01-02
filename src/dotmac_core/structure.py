"""Rows that are owned, records under each other, and the way back of a link.

They stand beside the DocTypes, which know nothing of them.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import TypeGuard, final

from dotmac_core.declared import Declared, check_name
from dotmac_core.doctype import AnyDocType, DocType, check_doctype
from dotmac_core.fields import DefinitionError, shown
from dotmac_core.integer_field import IntegerField
from dotmac_core.link import Pointer, link_of, may_be_null
from dotmac_core.schema import Member, Record, schema_of, whole_name
from dotmac_core.snapshot import Ref


def _own(record: type[Record], declared: object) -> Member | None:
    """Find the field that the record itself declares with exactly this."""
    held: Mapping[str, object] = vars(record)
    for member in schema_of(record).members:
        if held[member.name] is declared:
            return member
    return None


def _own_link(record: type[Record], declared: object) -> tuple[Member, Pointer] | None:
    member = _own(record, declared)
    if member is None:
        return None
    link = link_of(member)
    return None if link is None else (member, link)


@final
@dataclass(frozen=True, slots=True)
class Owned:
    """Rows that belong to one record, and stand there in an order."""

    doctype: AnyDocType
    by: str
    order: str
    owner: str = field(init=False)

    # The names are kept: Pyright reads a kept declaration as its value.
    def __init__[P: Record](
        self, doctype: AnyDocType, *, by: Declared[Ref[P]], order: Declared[int]
    ) -> None:
        """Refuse a wrong link or order, and a DocType that owns itself."""
        check_doctype(doctype)
        found = _own_link(doctype.record, by)
        if found is None or may_be_null(found[0]) or not found[0].required:
            raise DefinitionError(doctype.key, "by must be a required link of its own")
        member, link = found
        if link.target == doctype.key:
            raise DefinitionError(doctype.key, "must not own itself")
        number = _own(doctype.record, order)
        if (
            number is None
            or type(number.field) is not IntegerField
            or not number.required
        ):
            rule = "order must be a required whole number of its own"
            raise DefinitionError(doctype.key, rule)
        object.__setattr__(self, "doctype", doctype)
        object.__setattr__(self, "by", member.name)
        object.__setattr__(self, "order", number.name)
        object.__setattr__(self, "owner", link.target)


@final
@dataclass(frozen=True, slots=True)
class Tree:
    """Records of one kind that stand under each other."""

    doctype: AnyDocType
    by: str

    def __init__[R: Record](
        self, doctype: DocType[R], *, by: Declared[Ref[R] | None]
    ) -> None:
        """Refuse what is no optional link of the DocType to itself."""
        check_doctype(doctype)
        found = _own_link(doctype.record, by)
        if found is None or not may_be_null(found[0]) or found[1].target != doctype.key:
            rule = "by must be an optional link of its own to itself"
            raise DefinitionError(doctype.key, rule)
        object.__setattr__(self, "doctype", doctype)
        object.__setattr__(self, "by", found[0].name)


def _called(doctype: AnyDocType, name: str, source: AnyDocType) -> str:
    """Give the whole name of a way back: from another module it carries that one."""
    here, there = (one.key.partition(".")[0] for one in (doctype, source))
    return whole_name("" if there == here else there, name)


@final
@dataclass(frozen=True, slots=True)
class Reverse:
    """What a link is called from the side that it points to."""

    doctype: AnyDocType
    name: str
    source: AnyDocType
    by: str

    def __init__[P: Record](
        self,
        doctype: DocType[P],
        name: str,
        source: AnyDocType,
        *,
        by: Declared[Ref[P]] | Declared[Ref[P] | None],
    ) -> None:
        """Refuse a name that is taken, and a link that doesn't come here."""
        check_doctype(doctype)
        try:
            check_doctype(source)
        except DefinitionError:
            setting = "source"
            raise DefinitionError(setting, "must be a DocType") from None
        check_name(name)
        whole = _called(doctype, name, source)
        called = f"{doctype.key}.{whole}"
        if any(member.name == whole for member in schema_of(doctype.record).members):
            raise DefinitionError(called, "must not be a field too")
        found = _own_link(source.record, by)
        if found is None or found[1].target != doctype.key:
            rule = f"by must be a link of its own from {source.key} to {doctype.key}"
            raise DefinitionError(called, rule)
        object.__setattr__(self, "doctype", doctype)
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "by", found[0].name)

    @property
    def key(self) -> str:
        """The name in the whole, as ``Member.key`` is that of a field."""
        return _called(self.doctype, self.name, self.source)


type Structure = Owned | Tree | Reverse


def _is_tuple(value: object) -> TypeGuard[tuple[object, ...]]:
    return type(value) is tuple


def _lowest_twice(said: list[str]) -> str | None:
    return min((one for one in said if said.count(one) > 1), default=None)


def _joined(ordered: list[str]) -> str:
    """Give them as a sentence says them: ``a, b and c``."""
    head, last = ordered[:-1], ordered[-1]
    return f"{', '.join(head)} and {last}" if head else last


def _listed(said: set[str]) -> str:
    """Give each once, in order."""
    return _joined(sorted(said))


def _owners(owned: list[Owned]) -> str:
    """Name what owns one DocType: its links, or what differs for the one link."""
    links = {f"{one.doctype.key}.{one.by} to {one.owner}" for one in owned}
    orders = {f"{one.doctype.key}.{one.order}" for one in owned}
    if len(links) > 1:
        return f"by {_listed(links)}"
    if len(orders) > 1:
        return f"by {_listed(links)} in the orders {_listed(orders)}"
    revisions = sorted({one.doctype.revision for one in owned})
    if len(revisions) > 1:
        said = _joined([shown(revision) for revision in revisions])
        return f"by {_listed(links)} in revisions {said}"
    return f"again by {_listed(links)}"


def _circle(owners: Mapping[str, str]) -> list[str]:
    """Give the keys of the circle that holds the lowest key of any."""
    for start in sorted(owners):
        met: list[str] = []
        current = start
        while current in owners and current not in met:
            met = [*met, current]  # one step: it can't be taken without this
            current = owners[current]
        if current == start:  # not so for one that only leads into a circle
            return sorted(met)
    return []


def check_structures(structures: tuple[Structure, ...]) -> None:
    """Refuse what can't stand side by side; what isn't given isn't judged."""
    setting, rule = "structures", "must be a tuple of structures"
    parts: object = structures
    if not _is_tuple(parts):
        raise DefinitionError(setting, rule)
    owned: list[Owned] = []
    ways: list[Reverse] = []
    for part in parts:
        # By its class, again: a class built on one may have judged nothing.
        if type(part) is Owned:
            owned.append(part)
        elif type(part) is Reverse:
            ways.append(part)
        elif type(part) is not Tree:
            raise DefinitionError(setting, rule)
    # A DocType is its key: two revisions of one are still one.
    twice = _lowest_twice([one.doctype.key for one in owned])
    if twice:
        those = [one for one in owned if one.doctype.key == twice]
        raise DefinitionError(twice, f"must be owned once, not {_owners(those)}")
    circle = _circle({one.doctype.key: one.owner for one in owned})
    if circle:
        raise DefinitionError(", ".join(circle), "must not own each other")
    twice = _lowest_twice([f"{one.doctype.key}.{one.key}" for one in ways])
    if twice:
        links = {
            f"{one.source.key}.{one.by}"
            for one in ways
            if f"{one.doctype.key}.{one.key}" == twice
        }
        again = "" if len(links) > 1 else "again "
        rule = f"must be there once, not {again}for {_listed(links)}"
        raise DefinitionError(twice, rule)
    twice = _lowest_twice([f"{one.source.key}.{one.by}" for one in ways])
    if twice:
        # Two names at least: one name twice is told by the rule before.
        names = {
            f"{one.doctype.key}.{one.key}"
            for one in ways
            if f"{one.source.key}.{one.by}" == twice
        }
        rule = f"must have one way back, not {_listed(names)}"
        raise DefinitionError(twice, rule)
