"""Which record it is, and how often it was changed: what stands beside a record."""

from dataclasses import dataclass
from typing import Final, Self, TypeGuard, final, override
from uuid import UUID

from dotmac_core.doctype import DocType, check_doctype
from dotmac_core.fields import DefinitionError, Rejected
from dotmac_core.integer_field import IntegerField
from dotmac_core.record import values_of
from dotmac_core.same import is_same
from dotmac_core.schema import Member, Record, Schema
from dotmac_core.uuid_field import UuidField

ID: Final[Member] = Member("id", UuidField())
_VERSION: Final = Member("version", IntegerField(minimum=1))
#: The only description of what stands beside a record.
BESIDE: Final[Schema] = Schema("Snapshot", (ID, _VERSION))


def _check_target(target: str, key: str) -> None:
    if target != key:
        raise DefinitionError(target, f"must be a reference to {key}")


@final
@dataclass(frozen=True, slots=True)
class Ref[R: Record]:
    """Which record: the same one in every version."""

    target: str
    id: UUID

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
        _check_target(self.target, doctype.key)
        return doctype


def _check_ref(ref: object, key: str) -> None:
    if type(ref) is not Ref:
        setting = "ref"
        raise DefinitionError(setting, "must be a Ref")
    _check_target(ref.target, key)


def _is_of(record: object, doctype: DocType[Record]) -> bool:
    return (
        isinstance(record, Record)
        and type(record) is doctype.record
        and is_same(record.__described__, doctype.schema)
    )


@final
@dataclass(frozen=True, slots=True)
class Snapshot[R: Record]:
    """One version of a record."""

    doctype: DocType[R]
    ref: Ref[R]
    version: int
    record: R

    def __init__(
        self, doctype: DocType[R], ref: Ref[R], version: int, record: R
    ) -> None:
        """Refuse what doesn't belong together."""
        check_doctype(doctype)
        _check_ref(ref, doctype.key)
        if isinstance(_VERSION.validate(version), Rejected):
            raise DefinitionError(doctype.key, "must have a version from 1")
        if not _is_of(record, doctype):
            raise DefinitionError(doctype.key, "must have a record of this DocType")
        object.__setattr__(self, "doctype", doctype)
        object.__setattr__(self, "ref", ref)
        object.__setattr__(self, "version", version)
        object.__setattr__(self, "record", record)

    def next(self, record: R) -> Self:
        """Give the next version of the same record; this one stays."""
        return type(self)(self.doctype, self.ref, self.version + 1, record)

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
