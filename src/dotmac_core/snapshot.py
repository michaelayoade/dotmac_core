"""Which record it is, and how often it was changed: what stands beside a record."""

import typing
from dataclasses import dataclass
from typing import Final, Protocol, TypeGuard, final, override
from uuid import UUID

from dotmac_core.doctype import DocType, check_doctype
from dotmac_core.fields import DefinitionError, Rejected
from dotmac_core.integer_field import IntegerField
from dotmac_core.record import values_of
from dotmac_core.same import is_same
from dotmac_core.schema import Member, Record, Schema
from dotmac_core.uuid_field import UuidField


class _Reader(Protocol):
    def __call__(self, holder: object, name: str, /) -> object:
        """Give what is held under a name."""


class _Call(Protocol):
    def __call__(self, *given: object) -> object:
        """Answer what was given."""


def _is_call(value: object) -> TypeGuard[_Call]:
    return callable(value)


# ``getattr`` with a result that has no ``Any`` in it.
_held: Final[_Reader] = getattr


def _called(holder: object, name: str, *given: object) -> object:
    """Call what is held: the class of ``list[int]``, and ``ForwardRef``."""
    (call,) = filter(_is_call, (_held(holder, name),))  # both can be called
    return call(*given)


def _forward(name: str) -> object:
    return _called(typing, "ForwardRef", name)


def _is_several(item: object) -> TypeGuard[tuple[object, ...]]:
    return type(item) is tuple


def _is_text(part: object) -> TypeGuard[str]:
    # By its class: a stand-in may claim to be a text.
    return issubclass(type(part), str)


def _as_written(part: object) -> object:
    """Give one part as ``typing`` would, but no text of a class of its own."""
    if part is None:
        return type(None)
    if not _is_text(part):
        return part
    if type(part) is not str:
        setting, rule = "Ref", "must be written with a record class or its name"
        raise DefinitionError(setting, rule)
    return _forward(part)


ID: Final[Member] = Member("id", UuidField())
_VERSION: Final = Member("version", IntegerField(minimum=1))
#: The only description of what stands beside a record.
BESIDE: Final[Schema] = Schema("Snapshot", (ID, _VERSION))


@final
@dataclass(frozen=True, slots=True)
class Ref[R: Record]:
    """Which record: the same one in every version."""

    target: str
    id: UUID

    def __class_getitem__(cls, item: object) -> object:
        """Make ``Ref[...]`` anew, past the cache that ``typing`` keeps.

        That cache finds by equality, and would give one writer what another wrote.
        """
        parts = item if _is_several(item) else (item,)
        return _called(list[int], "__class__", cls, tuple(map(_as_written, parts)))

    def __init__(self, doctype: DocType[R], identity: UUID) -> None:
        """Refer to a record of this kind."""
        check_doctype(doctype)
        if isinstance(ID.validate(identity), Rejected):
            raise DefinitionError(doctype.key, "must have a UUID as its ID")
        object.__setattr__(self, "target", doctype.key)
        object.__setattr__(self, "id", identity)

    def expect(self, doctype: DocType[R]) -> DocType[R]:
        """Give the DocType back, if this is a reference to one of its records."""
        check_doctype(doctype)
        if self.target != doctype.key:
            rule = f"must be a reference to {doctype.key}"
            raise DefinitionError(self.target, rule)
        return doctype

    def at(self, doctype: DocType[R], version: int, record: R) -> "Snapshot[R]":
        """Give one version of this record, and refuse what doesn't belong together."""
        self.expect(doctype)
        if isinstance(_VERSION.validate(version), Rejected):
            raise DefinitionError(doctype.key, "must have a version from 1")
        kind: type[Snapshot[R]] = Snapshot
        made = object.__new__(kind)
        object.__setattr__(made, "doctype", doctype)
        object.__setattr__(made, "ref", self)
        object.__setattr__(made, "version", version)
        object.__setattr__(made, "record", doctype.checked(record))
        return made


@final
@dataclass(frozen=True, slots=True)
class Snapshot[R: Record]:
    """One version of a record."""

    doctype: DocType[R]
    ref: Ref[R]
    version: int
    record: R

    def __init__(self) -> None:
        """Refuse: the reference makes it, so that both type checkers know the kind."""
        setting = "snapshot"
        raise DefinitionError(setting, "must be made by Ref.at")

    def next(self, record: R) -> "Snapshot[R]":
        """Give the next version of the same record; this one stays."""
        return self.ref.at(self.doctype, self.version + 1, record)

    @override
    def __eq__(self, other: object) -> bool:
        """Compare all it says, and the values by what a field may tell apart."""
        return (
            _is_snapshot(other)
            and (self.doctype, self.ref) == (other.doctype, other.ref)
            and self.version == other.version
            and is_same(_said(self.record), _said(other.record))
        )

    @override
    def __hash__(self) -> int:
        """Agree with what is equal."""
        return hash((self.doctype, self.ref, self.version))


def _is_snapshot(value: object) -> TypeGuard[Snapshot[Record]]:
    return type(value) is Snapshot


def _said(record: Record) -> tuple[object, ...]:
    # Whether a value was given doesn't count, as for two records.
    return tuple(one.value for one in values_of(record).items)
