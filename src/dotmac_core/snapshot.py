"""Which record it is, and how often it was changed: what stands beside a record."""

from dataclasses import dataclass
from typing import Final, TypeGuard, final, override
from uuid import UUID

from dotmac_core.doctype import DocType, check_doctype
from dotmac_core.fields import DefinitionError, Rejected, is_class, method_of
from dotmac_core.integer_field import IntegerField
from dotmac_core.record import values_of
from dotmac_core.same import is_same
from dotmac_core.schema import Member, Record, Schema
from dotmac_core.uuid_field import UuidField

#: Where Python's own forms of a type are from; no instance of them equals a text.
_PYTHONS_OWN: Final = ("builtins", "types", "typing", "collections.abc")


def _could_equal_a_text(item: object) -> bool:
    """Say whether what is no exact ``str`` could be taken for one.

    Python keeps what stands between brackets and finds it again by equality and hash.
    """
    kind = type(item)
    if issubclass(kind, str):
        return kind is not str
    if is_class(item) or kind.__eq__ is object.__eq__:
        return False
    return kind.__module__ not in _PYTHONS_OWN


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
        """Refuse what could pass for a text before Python keeps what is written."""
        if _could_equal_a_text(item):
            setting, rule = "Ref", "must be written with a record class or its name"
            raise DefinitionError(setting, rule)
        return method_of(super(Ref, cls), "__class_getitem__")(item)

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
