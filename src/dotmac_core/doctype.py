"""Which kind of thing a record is, under a name that stays."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Final, Never, Self, TypeGuard, final, override

from dotmac_core.declared import check_name
from dotmac_core.fields import DefinitionError, is_class, shown
from dotmac_core.same import is_same
from dotmac_core.schema import Record, Schema, extends, schema_of

#: What only the application says, beside a record.
_KEPT: Final = frozenset({"tenant", "version"})


def check_key(key: object) -> None:
    """Refuse what is not an owner and its own name for something."""
    rule = "must be an owner and a name"
    if type(key) is not str:
        raise DefinitionError(shown(key), rule)
    owner, _, name = key.partition(".")
    try:
        check_name(owner)
        check_name(name)  # empty without a point, not a name with two
    except DefinitionError:
        raise DefinitionError(key, rule) from None


def _has_fields(record: object) -> bool:
    # Only ``Record`` itself is made on ``Record`` without fields.
    return is_class(record) and issubclass(record, Record) and record is not Record


def _is_schema_of(schema: object, own: Schema) -> bool:
    return type(schema) is Schema and extends(schema, own)


@dataclass(frozen=True, slots=True)
class AnyDocType(ABC):
    """What may be read of a DocType without knowing its record.

    ``DocType`` is the only one: what merely looks like it is none.
    """

    key: str
    revision: int
    record: type[Record]
    schema: Schema

    @abstractmethod
    def _is_one(self) -> None:
        """Only a DocType has this: the name is no business of a program."""


@final
@dataclass(frozen=True, slots=True)
class DocType[R: Record](AnyDocType):
    """A kind of record: its key, its revision, its class and its schema.

    ``define`` makes it.
    """

    record: type[R]

    def __init__(self, seal: Never, /) -> None:
        """Refuse: no value is a ``Never``, so both type checkers refuse every call.

        Mypy would read a record class that is given here as the wider one that the
        code around asks for. Behind the second step of ``define`` it can't.
        """
        del seal
        setting = "doctype"
        raise DefinitionError(setting, "must be made by define")

    def checked(self, record: R) -> R:
        """Give the record back if it is one of this kind.

        It takes and gives ``R``, so a kind of one record is never taken for a kind of
        another, or of any. What holds different kinds takes ``AnyDocType``.
        """
        if type(record) is not self.record or not is_same(
            record.__described__, self.schema
        ):
            raise DefinitionError(self.key, "must have a record of this DocType")
        return record

    @override
    def __eq__(self, other: object) -> bool:
        """Compare all it says, and a schema as ``record_from`` does."""
        return (
            _is_doctype(other)
            and (self.key, self.revision) == (other.key, other.revision)
            and self.record is other.record
            and is_same(self.schema, other.schema)
        )

    @override
    def __hash__(self) -> int:
        """Agree with what is equal."""
        return hash((self.key, self.revision, self.record))

    @override
    def _is_one(self) -> None:
        """Say so."""

    @override
    def __repr__(self) -> str:
        """Show which kind, and no default of its schema."""
        return f"DocType({self.key}, revision {shown(self.revision)})"


def _is_doctype(value: object) -> TypeGuard[AnyDocType]:
    return type(value) is DocType


def check_doctype(doctype: object) -> None:
    """Refuse what is no kind of record."""
    if not _is_doctype(doctype):
        setting = "doctype"
        raise DefinitionError(setting, "must be a DocType")


@final
@dataclass(frozen=True, slots=True)
class Defined[R: Record]:
    """A kind that was made. It is read from here, in a second step."""

    # So ``replace`` is refused: Pyright doesn't look at what that is given.
    doctype: DocType[R] = field(init=False)

    def __init__(self, doctype: DocType[R]) -> None:
        """Refuse what is no kind of record."""
        check_doctype(doctype)
        object.__setattr__(self, "doctype", doctype)

    def __copy__(self) -> Self:
        """Give itself: it never changes."""
        return self

    def __deepcopy__(self, memo: object, /) -> Self:
        """Give itself, and take nothing from the memo, such as another kind."""
        return self


def define[R: Record](
    key: str, revision: int, record: type[R], *, schema: Schema | None = None
) -> Defined[R]:
    """Make a kind of record; refuse what makes no sense, also if made from data."""
    check_key(key)
    if type(revision) is not int or revision < 1:
        raise DefinitionError(key, "must have a whole number from 1")
    if not _has_fields(record):
        raise DefinitionError(key, "must have a record with fields")
    own = schema_of(record)
    for member in own.members:
        if member.name in _KEPT:
            name = f"{key}.{member.name}"
            raise DefinitionError(name, "must not be a field of a record")
    given = own if schema is None else schema
    if not _is_schema_of(given, own):
        rule = f"must have the schema of {record.__name__}, extended"
        raise DefinitionError(key, rule)
    kind: type[DocType[R]] = DocType
    made = object.__new__(kind)
    object.__setattr__(made, "key", key)
    object.__setattr__(made, "revision", revision)
    object.__setattr__(made, "record", record)
    object.__setattr__(made, "schema", given)
    return Defined(made)
