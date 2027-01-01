"""The kinds of field that data may choose in one application."""

from abc import abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Final, Protocol, TypeGuard, final

from dotmac_core.boolean_field import BooleanField
from dotmac_core.date_field import DateField
from dotmac_core.datetime_field import DateTimeField
from dotmac_core.decimal_field import DecimalField
from dotmac_core.declared import Declared, check_name, field
from dotmac_core.fields import (
    Accepted,
    Caught,
    DefinitionError,
    Field,
    FieldType,
    KeepsIdentity,
    Rejected,
    is_class,
    judge,
    shown,
)
from dotmac_core.integer_field import HIGHEST, LOWEST, IntegerField
from dotmac_core.nullable import Nullable
from dotmac_core.record import record_from
from dotmac_core.schema import (
    Record,
    Schema,
    SchemaFault,
    UnknownField,
    check_kind,
    schema_of,
)
from dotmac_core.text_field import TextField
from dotmac_core.uuid_field import UuidField


@final
@dataclass(frozen=True, slots=True)
class UnknownKind:
    """The application doesn't have this kind, or doesn't allow it.

    A code that isn't text is given as empty: the value itself is not kept.
    """

    code: str


@final
@dataclass(frozen=True, slots=True)
class WrongSetting:
    """The settings don't go together, or break a rule of the kind."""

    setting: str
    rule: str


type KindFault = UnknownKind | WrongSetting | SchemaFault
type Built = Accepted[Field[object, object]] | Rejected[KindFault]

#: A source and a name.
_PARTS: Final = 2


def _check_code(code: object) -> None:
    parts = code.split(".") if type(code) is str else []
    if not 1 <= len(parts) <= _PARTS:
        raise DefinitionError(shown(code), "must be a name, or a source and a name")
    for part in parts:
        check_name(part)


#: What data may say about a kind is judged by one of these.
_OURS: Final[tuple[type[object], ...]] = (
    TextField,
    IntegerField,
    DecimalField,
    BooleanField,
    DateField,
    DateTimeField,
    UuidField,
)


#: What is said of a kind that takes null of itself.
_CHOSEN: Final = "null is chosen when the kind is used"


def _check_made(code: str, made: Field[object, object]) -> None:
    if check_kind(code, made).takes_null:
        raise DefinitionError(code, _CHOSEN)


def _is_dictionary(settings: object) -> TypeGuard[dict[object, object]]:
    return type(settings) is dict


def _said(settings: object) -> dict[str, object] | None:
    """Give names with values; ``None`` if it is something else."""
    if not _is_dictionary(settings):
        return None
    said = {name: one for name, one in settings.items() if type(name) is str}
    return said if len(said) == len(settings) else None


def _asked(settings: object, null: object) -> tuple[dict[str, object], bool] | Built:
    """Give settings and null as every ``build`` takes them, or what is wrong."""
    if type(null) is not bool:
        return Rejected((WrongSetting("null", "must be true or false"),))
    said = _said(settings)
    if said is None:
        return Rejected((WrongSetting("settings", "must be a dictionary of names"),))
    return said, null


def _made_by[S, T, F](
    make: Callable[[S], FieldType[T, F]], settings: S
) -> Accepted[FieldType[T, F]] | Rejected[KindFault]:
    """Ask the factory of a kind; what it raises is an answer, not its text."""
    with Caught():
        try:
            return Accepted(make(settings))
        except DefinitionError as wrong:
            return Rejected((WrongSetting(wrong.setting, wrong.rule),))
    rule = "no field can be made of these settings"
    return Rejected((WrongSetting("settings", rule),))


def _is_nullable(kind: object) -> TypeGuard[Nullable[object, object]]:
    return type(kind) is Nullable


def _is_ours(kind: object) -> bool:
    of = type(kind.field if _is_nullable(kind) else kind)
    return any(of is one for one in _OURS)


def _is_record(kind: object) -> bool:
    return is_class(kind) and issubclass(kind, Record)


def _wrapped[T, F](made: FieldType[T, F], *, null: bool) -> Built:
    return Accepted(Nullable(made) if null else made)


class Kind(Protocol):
    """What ``ReadyKind`` and ``KindWithSettings`` have in common."""

    @property
    @abstractmethod
    def code(self) -> str:
        """What data calls it: ``map.point``, or ``text`` for one of our own."""

    @property
    @abstractmethod
    def settings(self) -> Schema | None:
        """What data may say about it, if anything."""

    @abstractmethod
    def build(self, given: object, *, null: object) -> Built:
        """Make the field, or say everything that is wrong with the settings."""


@final
@dataclass(frozen=True, slots=True)
class ReadyKind[T, F](KeepsIdentity):
    """A field that is ready for use; data can't say anything about it."""

    code: str
    ready: FieldType[T, F]

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense."""
        _check_code(self.code)
        _check_made(self.code, self.ready)

    @property
    def settings(self) -> Schema | None:
        """None at all."""
        return None

    def build(self, given: object, *, null: object) -> Built:
        """Give the field; any setting is one too many."""
        asked = _asked(given, null)
        if not isinstance(asked, tuple):
            return asked
        said, takes_null = asked
        if said:
            return Rejected(tuple(UnknownField(name) for name in said))
        # It was judged when this was made; null may not have come in since.
        if not takes_null and isinstance(judge(self.ready, None), Accepted):
            raise DefinitionError(self.code, _CHOSEN)
        return _wrapped(self.ready, null=takes_null)


@final
@dataclass(frozen=True, slots=True)
class KindWithSettings[R: Record, T, F](KeepsIdentity):
    """A kind that data may say something about: what stands in a record."""

    code: str
    record: type[R]
    make: Callable[[R], FieldType[T, F]]

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense."""
        _check_code(self.code)
        if not _is_record(self.record):
            raise DefinitionError(self.code, "must have a record of settings")
        if not callable(self.make):
            raise DefinitionError(self.code, "must be made by a function")
        for one in schema_of(self.record).members:
            if not _is_ours(one.field):
                rule = "a setting must be of one of our own kinds"
                raise DefinitionError(one.name, rule)

    @property
    def settings(self) -> Schema | None:
        """What data may say."""
        return schema_of(self.record)

    def build(self, given: object, *, null: object) -> Built:
        """Judge the settings by their schema, and then by the kind itself."""
        asked = _asked(given, null)
        if not isinstance(asked, tuple):
            return asked
        said, takes_null = asked
        answer = record_from(self.record, said)
        if isinstance(answer, Rejected):
            return Rejected(answer.errors)
        built = _made_by(self.make, answer.value)
        if isinstance(built, Rejected):
            return built
        made = built.value
        _check_made(self.code, made)
        return _wrapped(made, null=takes_null)


class _Text(Record):
    max_length: Declared[int] = field(IntegerField())
    min_length: Declared[int] = field(IntegerField(), default=1)


class _Integer(Record):
    minimum: Declared[int] = field(IntegerField(), default=LOWEST)
    maximum: Declared[int] = field(IntegerField(), default=HIGHEST)


_LIMIT: Final = Nullable(DecimalField(max_digits=1000, decimal_places=500))


class _Decimal(Record):
    max_digits: Declared[int] = field(IntegerField())
    decimal_places: Declared[int] = field(IntegerField())
    minimum: Declared[Decimal | None] = field(_LIMIT, default=None)
    maximum: Declared[Decimal | None] = field(_LIMIT, default=None)


class _Date(Record):
    minimum: Declared[date | None] = field(Nullable(DateField()), default=None)
    maximum: Declared[date | None] = field(Nullable(DateField()), default=None)


class _DateTime(Record):
    minimum: Declared[datetime | None] = field(Nullable(DateTimeField()), default=None)
    maximum: Declared[datetime | None] = field(Nullable(DateTimeField()), default=None)


def _text(said: _Text) -> TextField:
    return TextField(max_length=said.max_length, min_length=said.min_length)


def _integer(said: _Integer) -> IntegerField:
    return IntegerField(minimum=said.minimum, maximum=said.maximum)


def _decimal(said: _Decimal) -> DecimalField:
    return DecimalField(
        max_digits=said.max_digits,
        decimal_places=said.decimal_places,
        minimum=said.minimum,
        maximum=said.maximum,
    )


def _date(said: _Date) -> DateField:
    return DateField(minimum=said.minimum, maximum=said.maximum)


def _datetime(said: _DateTime) -> DateTimeField:
    return DateTimeField(minimum=said.minimum, maximum=said.maximum)


#: Our own kinds, made as every other; an application takes them or leaves them.
BUILT_IN: Final[tuple[Kind, ...]] = (
    KindWithSettings("text", _Text, _text),
    KindWithSettings("integer", _Integer, _integer),
    KindWithSettings("decimal", _Decimal, _decimal),
    ReadyKind("boolean", BooleanField()),
    KindWithSettings("date", _Date, _date),
    KindWithSettings("datetime", _DateTime, _datetime),
    ReadyKind("uuid", UuidField()),
)


@final
@dataclass(frozen=True, slots=True)
class Kinds:
    """The kinds of one application. There is no other list anywhere."""

    kinds: tuple[Kind, ...]

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense."""
        if type(self.kinds) is not tuple or not all(
            issubclass(type(one), (ReadyKind, KindWithSettings)) for one in self.kinds
        ):
            raise DefinitionError(setting="kinds", rule="must be a tuple of kinds")
        seen: set[str] = set()
        for one in self.kinds:
            if one.code in seen:
                raise DefinitionError(one.code, "must be there once")
            if "." not in one.code and not any(one is ours for ours in BUILT_IN):
                rule = "only our own kinds have a code without a source"
                raise DefinitionError(one.code, rule)
            seen.add(one.code)

    @property
    def codes(self) -> tuple[str, ...]:
        """What data may choose from."""
        return tuple(one.code for one in self.kinds)

    def build(self, code: object, settings: object, *, null: object = False) -> Built:
        """Make the field that data asks for, or say everything that is wrong."""
        asked = _asked(settings, null)
        if not isinstance(asked, tuple):
            return asked
        said, takes_null = asked
        if type(code) is not str:
            return Rejected((UnknownKind(""),))
        for one in self.kinds:
            if one.code == code:
                return one.build(said, null=takes_null)
        return Rejected((UnknownKind(code),))
