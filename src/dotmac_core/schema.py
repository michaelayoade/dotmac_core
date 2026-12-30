"""Several fields together: the description of a record."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import (
    Final,
    Protocol,
    TypeGuard,
    dataclass_transform,
    final,
    override,
    runtime_checkable,
)

from dotmac_core.boolean_field import BooleanField
from dotmac_core.choice_field import ChoiceField
from dotmac_core.date_field import DateField
from dotmac_core.datetime_field import DateTimeField
from dotmac_core.decimal_field import DecimalField
from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
    Field,
    Missing,
    Rejected,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.optional import Optional, WithDefault
from dotmac_core.text_field import TextField
from dotmac_core.uuid_field import UuidField

#: What may stand in a record. ``Record`` repeats it, because the type checkers
#: only read a list that is written out there; a test keeps the two equal.
FIELD_KINDS: Final[tuple[type[object], ...]] = (
    TextField,
    IntegerField,
    DecimalField,
    BooleanField,
    DateField,
    DateTimeField,
    UuidField,
    ChoiceField,
    Optional,
    WithDefault,
)

_NONE_WRITTEN: Final[Mapping[str, object]] = MappingProxyType({})

#: What Python itself puts into every class.
_PYTHONS_OWN: Final = frozenset(
    {
        "__annotations__",
        "__doc__",
        "__firstlineno__",
        "__module__",
        "__qualname__",
        "__static_attributes__",
    }
)


def _is_field(member: object) -> TypeGuard[Field[object, object]]:
    return type(member) in FIELD_KINDS


def _is_exactly[T](value: object, kind: type[T]) -> TypeGuard[T]:
    return type(value) is kind


def _check_name(name: object) -> None:
    if (
        type(name) is not str
        or not name.isascii()
        or not name.isidentifier()
        or name.startswith("_")
    ):
        rule = "must be ASCII letters, digits and _, starting with a letter"
        raise DefinitionError(str(name), rule)


@final
@dataclass(frozen=True, slots=True)
class Value:
    """An accepted value, and whether somebody gave it or it was filled in."""

    name: str
    value: object
    given: bool


@final
@dataclass(frozen=True, slots=True)
class Values:
    """The accepted values of all fields, in the order of the schema."""

    items: tuple[Value, ...]

    def read[T](self, name: str, kind: type[T]) -> T | None:
        """Give a value of a field that the type checkers don't know."""
        for item in self.items:
            if item.name == name:
                if item.value is None or _is_exactly(item.value, kind):
                    return item.value
                msg = f"{name} is not of type {kind.__name__}"
                raise TypeError(msg)
        raise KeyError(name)


@final
@dataclass(frozen=True, slots=True)
class Refused:
    """What a field said about its value."""

    name: str
    errors: tuple[object, ...]


@final
@dataclass(frozen=True, slots=True)
class UnknownField:
    """A name that the schema doesn't have."""

    name: str


type SchemaFault = Refused | UnknownField


@final
@dataclass(frozen=True, slots=True)
class Member:
    """A field under its name, and the source that added it."""

    name: str
    field: Field[object, object]
    source: str = ""

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense, also one made from data."""
        if not _is_field(self.field):
            raise DefinitionError(self.name, "must be a field of a known kind")
        _check_name(self.name)
        if self.source:
            _check_name(self.source)

    @property
    def key(self) -> str:
        """The name in the whole schema: that of an added field has its source."""
        return f"{self.source}.{self.name}" if self.source else self.name

    @property
    def value_type(self) -> type[object]:
        """The type of a value that is there."""
        return self.field.value_type

    @property
    def basic(self) -> Field[object, object]:
        """The field without the parts around it; its settings are the constraints."""
        return self.field.basic()

    @property
    def takes_null(self) -> bool:
        """Whether ``None`` is an answer."""
        return isinstance(self.field.validate(None), Accepted)

    @property
    def required(self) -> bool:
        """Whether leaving it out is refused."""
        return isinstance(self.field.validate(MISSING), Rejected)

    @property
    def default(self) -> object | Missing:
        """The default, or ``MISSING`` if there is none."""
        inside: object = self.field
        answer = self.field.validate(MISSING)
        if isinstance(inside, WithDefault) and isinstance(answer, Accepted):
            return answer.value
        return MISSING


@final
@dataclass(frozen=True, slots=True)
class Schema:
    """The description of a record."""

    name: str
    members: tuple[Member, ...]

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense, also one made from data."""
        if not self.members:
            raise DefinitionError(self.name, "must have a field")
        seen: set[str] = set()
        for member in self.members:
            if member.key in seen:
                raise DefinitionError(member.key, "must be there once")
            seen.add(member.key)

    def extended(self, source: str, more: "Schema") -> "Schema":
        """Give a new schema with the fields of another source added."""
        _check_name(source)
        if self.part(source):
            raise DefinitionError(source, "is already a source")
        if any(member.source for member in more.members):
            raise DefinitionError(source, "must not have sources itself")
        added = tuple(Member(one.name, one.field, source) for one in more.members)
        return Schema(self.name, self.members + added)

    def part(self, source: str) -> tuple[Member, ...]:
        """Give the members of one source as they were declared there."""
        return tuple(
            Member(one.name, one.field) for one in self.members if one.source == source
        )

    def validate(
        self, given: Mapping[str, object]
    ) -> Accepted[Values] | Rejected[SchemaFault]:
        """Say whether the values may be used, and if not, everything wrong."""
        values: list[Value] = []
        faults: list[SchemaFault] = []
        for member in self.members:
            value = given.get(member.key, MISSING)
            answer = member.field.validate(value)
            if isinstance(answer, Accepted):
                was_given = value is not MISSING
                values.append(Value(member.key, answer.value, given=was_given))
            else:
                faults.append(Refused(member.key, answer.errors))
        known = {member.key for member in self.members}
        faults += [UnknownField(name) for name in given if name not in known]
        return Rejected(tuple(faults)) if faults else Accepted(Values(tuple(values)))


@runtime_checkable
class _WithBrackets(Protocol):
    __origin__: object


def _are_types(written: object) -> TypeGuard[Mapping[str, object]]:
    return type(written) is dict


def _is_written_as(written: object, field: object) -> bool:
    if isinstance(written, str):
        return written.partition("[")[0].rpartition(".")[2] == type(field).__name__
    if isinstance(written, _WithBrackets):
        written = written.__origin__
    return written is type(field)


def _member(name: str, field: object, written: Mapping[str, object]) -> Member:
    if not _is_field(field):
        raise DefinitionError(name, "must be a field of a known kind")
    if name not in written:
        raise DefinitionError(name, "must have its type written beside it")
    if not _is_written_as(written[name], field):
        raise DefinitionError(name, f"must be written as {type(field).__name__}")
    return Member(name, field)


class _Definition(type):
    """Makes the schema when a record is defined, and keeps both as they are."""

    __schema__: Schema | None = None

    def __init__(
        cls, name: str, bases: tuple[type, ...], body: dict[str, object]
    ) -> None:
        if not bases:  # ``Record`` itself
            return
        if bases != (Record,):
            raise DefinitionError(name, "must stand directly on Record")
        types = body.get("__annotations__")
        written = types if _are_types(types) else _NONE_WRITTEN
        found = [one for one in body if one not in _PYTHONS_OWN]
        found += [one for one in written if one not in body]
        members = tuple(_member(one, body.get(one), written) for one in found)
        cls.__schema__ = Schema(name, members)

    @override
    def __setattr__(cls, name: str, value: object) -> None:
        if cls.__schema__ is not None:
            msg = "a finished record stays as it is"
            raise AttributeError(msg)
        super().__setattr__(name, value)

    @override
    def __delattr__(cls, name: str) -> None:
        msg = "a finished record stays as it is"
        raise AttributeError(msg)


@dataclass_transform(
    kw_only_default=True,
    frozen_default=True,
    field_specifiers=(
        TextField,
        IntegerField,
        DecimalField,
        BooleanField,
        DateField,
        DateTimeField,
        UuidField,
        ChoiceField,
        Optional,
        WithDefault,
    ),
)
class Record(metaclass=_Definition):
    """What every record stands on."""

    def __init__(self, **_: object) -> None:
        """Refuse: making a record comes with K05."""
        msg = "making a record comes with K05"
        raise TypeError(msg)


def schema_of(record: type[Record]) -> Schema:
    """Give the description of a record."""
    schema = record.__schema__
    if schema is None:
        raise DefinitionError(record.__name__, "must have a field")
    return schema
