"""Several fields together: the description of a record."""

from collections.abc import Callable, Iterator, Mapping, MutableMapping
from contextlib import suppress
from dataclasses import KW_ONLY, dataclass
from dataclasses import field as part
from threading import RLock
from types import MappingProxyType
from typing import (
    Final,
    TypeGuard,
    dataclass_transform,
    final,
    override,
)

from dotmac_core.declared import Body, Declared, check_name, field, is_declared
from dotmac_core.fields import (
    MISSING,
    Accepted,
    Caught,
    DefinitionError,
    Field,
    FieldType,
    IsMissing,
    KeepsIdentity,
    Missing,
    Rejected,
    WrongType,
    before_brackets,
    derives,
    in_brackets,
    is_text,
    judge,
    needs_brackets,
    shown,
)
from dotmac_core.same import is_same, is_same_type, is_union, part_of
from dotmac_core.unchangeable import (
    Said,
    cannot_change,
    is_fixed_as_declared,
    makes_unchangeable,
)
from dotmac_core.values import Holder, Value, Values

_NONE_WRITTEN: Final[Mapping[str, object]] = MappingProxyType({})
#: Held while a class that was judged writes on its declarations. No kind, default,
#: comparison or ``repr`` is called under it; a finalizer can run there at any
#: instruction, and it may take the lock again.
_WRITING: Final = RLock()
#: The declarations of the classes that are being written, the outermost first.
_BEING_WRITTEN: Final[list[tuple[tuple[object, "Member"], ...]]] = []

#: Python puts this on ``Record`` after making it, for the type checkers only.
_TOLD_TO_CHECKERS: Final = "__dataclass_transform__"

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


def _is_field(kind: object) -> TypeGuard[Field[object, object]]:
    return derives(type(kind), FieldType)


def _asked[T](name: str, question: Callable[[], T]) -> T:
    """Ask a kind about itself; what it raises is a refusal, without its text."""
    with Caught():
        return question()
    raise DefinitionError(name, "must say what it is without raising")


def check_kind(name: str, kind: object) -> Said:
    """Refuse what is no field, or could change; give what it says of itself.

    Each is asked here and never again: what is judged and compared is what is kept.
    A kind without a ``written_type`` of its own says ``value_type`` again there; one
    that then says something else is refused by the comparison.
    """
    if not _is_field(kind):
        raise DefinitionError(name, "must be a field")
    if not is_fixed_as_declared(kind):
        raise DefinitionError(name, "must be a field that can't change")
    value_type = _asked(name, lambda: kind.value_type)
    if not makes_unchangeable(value_type):
        raise DefinitionError(name, "must have values that can't change")
    written = _asked(name, lambda: kind.written_type)
    if needs_brackets(written) or not (
        written is value_type or before_brackets(written) is value_type
    ):
        raise DefinitionError(name, "must be written as its own type")
    basic = _asked(name, lambda: kind.basic)
    if basic is not kind and not (_is_field(basic) and is_fixed_as_declared(basic)):
        raise DefinitionError(name, "must have a basic field that can't change")
    said = object.__new__(Said)
    for part_name, one in (
        ("value_type", value_type),
        ("written_type", written),
        ("basic", basic),
        ("takes_null", isinstance(judge(kind, None), Accepted)),
    ):
        object.__setattr__(said, part_name, one)
    return said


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


#: ``WrongType`` alone: what was given holds no names with values.
type SchemaFault = Refused | UnknownField | WrongType


def _is_mapping(given: object) -> TypeGuard[Mapping[object, object]]:
    return isinstance(given, Mapping)


def _copied(given: object) -> dict[str, object] | None:
    """Copy names with values into our own dictionary; ``None`` for all else.

    It is looked at once, here. What a mapping raises while it is copied is its own.
    """
    if not _is_mapping(given):
        return None
    # Asked entry by entry: a dictionary of the host may answer in its own way.
    copy = {name: given[name] for name in given}
    said = {name: one for name, one in copy.items() if is_text(name)}
    return said if len(said) == len(copy) else None


def _told(fault: SchemaFault) -> list[str]:
    if isinstance(fault, WrongType):
        return [type(fault).__name__]
    ones = fault.errors if isinstance(fault, Refused) else (fault,)
    return [f"{fault.name} {type(one).__name__}" for one in ones]


@final
class RecordError(ValueError):
    """The values for a record were refused. It names no value."""

    def __init__(self, record: str, errors: tuple[SchemaFault, ...]) -> None:
        """Say everything that is wrong."""
        said = [one for fault in errors for one in _told(fault)]
        super().__init__(f"{record}: {', '.join(said)}")
        self.errors: Final = errors


def whole_name(source: str, name: str) -> str:
    """Give the name in the whole: what another source adds carries its name."""
    return f"{source}.{name}" if source else name


@final
@dataclass(frozen=True, slots=True)
class Member(KeepsIdentity):
    """A field under its name, its default, and the source that added it."""

    name: str
    field: Field[object, object]
    _: KW_ONLY
    default: object | Missing = MISSING
    source: str = ""
    _said: Said = part(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense, also one made from data."""
        check_name(self.name)
        if type(self.source) is not str or self.source != "":
            check_name(self.source)
        object.__setattr__(self, "_said", check_kind(self.name, self.field))
        if self.default is not MISSING and (
            isinstance(self.validate(self.default), Rejected)
            or not self._may_hold(self.default, self.default)
            or not is_fixed_as_declared(self.default)
        ):
            rule = "the default must be a value that the field accepts"
            raise DefinitionError(self.name, rule)

    @property
    def key(self) -> str:
        """The name in the whole schema: that of an added field has its source."""
        return whole_name(self.source, self.name)

    @property
    def value_type(self) -> type[object]:
        """The type of a value that is there."""
        return self._said.value_type

    @property
    def written_type(self) -> type[object]:
        """The type as a declaration says it, before ``| None``."""
        return self._said.written_type

    @property
    def basic(self) -> Field[object, object]:
        """The field without the parts around it; its settings are the constraints."""
        return self._said.basic

    @property
    def takes_null(self) -> bool:
        """Whether ``None`` is an answer."""
        return self._said.takes_null

    @property
    def required(self) -> bool:
        """Whether leaving it out is refused."""
        return self.default is MISSING

    def validate(self, value: object) -> Accepted[object] | Rejected[object]:
        """Judge the value, or the default in the same way if it is missing."""
        judged = self.default if value is MISSING else value
        if judged is MISSING:  # no kind decides whether a value is needed
            return Rejected((IsMissing(),))
        answer = judge(self.field, judged)
        if isinstance(answer, Accepted) and not self._may_hold(judged, answer.value):
            return Rejected((WrongType(),))
        return answer

    def _may_hold(self, judged: object, value: object) -> bool:
        # A mistake in a kind must not put a wrong value in a record; null is an
        # answer to null only, and only where it was taken when declared.
        if judged is None and not self.takes_null:
            return False
        if value is None:
            return judged is None
        return type(value) is self.value_type and cannot_change(value)


def _under(member: Member, source: str) -> Member:
    """Give a judged member under another source, without judging it again.

    What came to a choice since the declaration is the program's own.
    """
    made = object.__new__(Member)
    for name, value in (
        ("name", member.name),
        ("field", member.field),
        ("default", member.default),
        ("source", source),
        ("_said", part_of(member, "_said")),
    ):
        object.__setattr__(made, name, value)
    return made


@final
@dataclass(frozen=True, slots=True)
class Schema:
    """The description of a record."""

    name: str
    members: tuple[Member, ...]

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense, also one made from data."""
        if type(self.name) is not str or not self.name.isidentifier():
            raise DefinitionError(shown(self.name), "must be a name")
        if type(self.members) is not tuple or not all(
            type(member) is Member for member in self.members
        ):
            raise DefinitionError(self.name, "must have a tuple of members")
        if not self.members:
            raise DefinitionError(self.name, "must have a field")
        seen: set[str] = set()
        for member in self.members:
            if member.key in seen:
                raise DefinitionError(member.key, "must be there once")
            seen.add(member.key)

    def extended(self, source: str, more: "Schema") -> "Schema":
        """Give a new schema with the fields of another source added."""
        check_name(source)
        # Its members are taken as judged, so it has to be one that judged them.
        if type(more) is not Schema:
            raise DefinitionError(source, "must be a schema")
        if self.part(source):
            raise DefinitionError(source, "is already a source")
        if any(member.source for member in more.members):
            raise DefinitionError(source, "must not have sources itself")
        added = tuple(_under(one, source) for one in more.members)
        return Schema(self.name, self.members + added)

    def part(self, source: str) -> tuple[Member, ...]:
        """Give the members of one source as they were declared there."""
        return tuple(_under(one, "") for one in self.members if one.source == source)

    def validate(self, given: object) -> Accepted[Values] | Rejected[SchemaFault]:
        """Say whether the values may be used, and if not, everything wrong."""
        said = _copied(given)
        if said is None:
            return Rejected((WrongType(),))
        values: list[Value] = []
        faults: list[SchemaFault] = []
        for member in self.members:
            value = said.get(member.key, MISSING)
            answer = member.validate(value)
            if isinstance(answer, Accepted):
                was_given = value is not MISSING
                values.append(Value(member.key, answer.value, given=was_given))
            else:
                faults.append(Refused(member.key, answer.errors))
        known = {member.key for member in self.members}
        faults += [UnknownField(name) for name in said if name not in known]
        return Rejected(tuple(faults)) if faults else Accepted(Values(tuple(values)))


def extends(schema: Schema, own: Schema) -> bool:
    """Say whether a schema is that of a record, or that one extended."""
    # As they stand: making them again would ask every kind about its default.
    first = tuple(one for one in schema.members if not one.source)
    return schema.name == own.name and is_same(first, own.members)


def _are_types(written: object) -> TypeGuard[Mapping[str, object]]:
    return type(written) is dict


def _is_written_as(written: object, member: Member) -> bool:
    try:
        return _says(written, member)
    except ReferenceError:  # what is written holds something that is gone
        return False


def _says(written: object, member: Member) -> bool:
    if is_text(written):  # what is between the brackets can't be known
        before, _, after = written.partition("[")
        return before.rpartition(".")[2] == "Declared" and after.endswith("]")
    if before_brackets(written) is not Declared:
        return False
    parts = in_brackets(written)
    if len(parts) != 1:
        return False
    (said,) = parts
    # Read, not built: Python may give another union that it knows. ``None | None``
    # is ``None``.
    if member.takes_null and member.written_type is not type(None):
        rest = [one for one in in_brackets(said) if one is not type(None)]
        if not is_union(said) or len(rest) != 1:
            return False
        (said,) = rest
    return is_same_type(said, member.written_type)


def _name(member: Member) -> str:
    written = member.written_type
    if before_brackets(written) is None:
        return written.__name__
    with suppress(Exception):  # it shows what the program put there, which may fail
        return str(written)
    return f"{member.value_type.__name__}[...]"


def _members(body: dict[str, object]) -> Iterator[tuple[object, Member]]:
    types = body.get("__annotations__")
    written = types if _are_types(types) else _NONE_WRITTEN
    place = body.place if isinstance(body, Body) else object()
    used: list[object] = []
    names = [
        one
        for one in body
        if one not in _PYTHONS_OWN or one in written or is_declared(body[one])
    ]
    for name in names + [one for one in written if one not in body]:
        one = body.get(name)
        if not is_declared(one):
            raise DefinitionError(name, "must be declared with field(...)")
        if one.place is not place:
            rule = "must be made by field(...) in this class itself"
            raise DefinitionError(name, rule)
        # A class that was made has written on it: its body isn't declared again.
        if any(one is other for other in used) or part_of(one, "_of") is not None:
            raise DefinitionError(name, "must not be used a second time")
        used.append(one)
        member = Member(name, one.field, default=one.default)
        if not _is_written_as(written.get(name), member):
            null = " | None" if member.takes_null else ""
            type_ = f"Declared[{_name(member)}{null}]"
            raise DefinitionError(name, f"must have its type written as {type_}")
        yield one, member


def _used(
    declared: tuple[tuple[object, Member], ...],
    outer: list[tuple[tuple[object, Member], ...]],
) -> list[Member]:
    """Give the members whose declaration is used: written on, or being written."""
    held = [found for one in outer for found, _ in one]
    return [
        member
        for found, member in declared
        if part_of(found, "_of") is not None or any(found is other for other in held)
    ]


def _write_on(declared: tuple[tuple[object, Member], ...]) -> None:
    """Write on the declarations of a class, on all of them or on none.

    A declaration may have been used since it was looked at: by a class made while
    its kind was asked, or in another thread.
    """
    with _WRITING:
        try:
            # Listed before it is asked: a class made from here on is refused, and one
            # made before has written. So it is right wherever a finalizer comes in.
            _BEING_WRITTEN.append(declared)
            # A function of its own, so don't fold it back: a comprehension inside
            # a ``try`` can let a signal handler's exception skip ``with`` on 3.13.
            used = _used(declared, _BEING_WRITTEN[:-1])
            if not used:
                # All are used before a name is dropped, which may run a finalizer.
                for declaration, member in declared:
                    object.__setattr__(declaration, "_of", member.value_type)
                for declaration, member in declared:
                    object.__setattr__(declaration, "name", member.name)
                return
        finally:
            # No call in here, so that nothing can come between.
            if _BEING_WRITTEN and _BEING_WRITTEN[-1] is declared:
                del _BEING_WRITTEN[-1]
    raise DefinitionError(used[0].name, "must not be used a second time")


class _Definition(type):
    """Makes the schema when a record is defined, and keeps both as they are."""

    __schema__: Schema | None = None

    @classmethod
    @override
    def __prepare__(
        cls, name: str, bases: tuple[type, ...], /, **_: object
    ) -> MutableMapping[str, object]:
        return Body()

    def __new__(
        cls, name: str, bases: tuple[type, ...], body: dict[str, object]
    ) -> "_Definition":
        """Make a class whose records hold accepted values and nothing else."""
        # By identity, as everywhere: a class may call itself equal to ``Record``.
        (base,) = bases if len(bases) == 1 else (None,)
        if base is Holder:  # ``Record`` itself
            return super().__new__(cls, name, bases, body)
        if base is not Record:
            raise DefinitionError(name, "must stand directly on Record")
        slotted: dict[str, object] = {**body, "__slots__": ()}
        return super().__new__(cls, name, bases, slotted)

    def __init__(
        cls, name: str, bases: tuple[type, ...], body: dict[str, object]
    ) -> None:
        (base,) = bases
        if base is not Holder:
            declared = tuple(_members(body))
            schema = Schema(name, tuple(member for _, member in declared))
            # Last, when all is judged: what a record reads later.
            _write_on(declared)
            super().__setattr__("__schema__", schema)

    @override
    def __setattr__(cls, name: str, value: object) -> None:
        if hasattr(cls, _TOLD_TO_CHECKERS) or name != _TOLD_TO_CHECKERS:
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
    field_specifiers=(field,),
)
class Record(Holder, metaclass=_Definition):
    """What every record stands on. It holds accepted values, and never changes."""

    __slots__ = ("__described__",)
    __described__: Schema

    def __init__(self, /, **given: object) -> None:
        """Take the values, or refuse with everything that is wrong."""
        schema = schema_of(type(self))
        answer = schema.validate(given)
        if isinstance(answer, Rejected):
            raise RecordError(type(self).__name__, answer.errors)
        self.__described__ = schema
        self.__values__ = answer.value

    @override
    def __eq__(self, other: object) -> bool:
        """Compare class and values; whether a value was given doesn't count."""
        return (
            isinstance(other, Record)
            and type(other) is type(self)
            and _by_name(other) == _by_name(self)
        )

    @override
    def __hash__(self) -> int:
        """Agree with ``__eq__``."""
        return hash(frozenset(_by_name(self).items()))

    @override
    def __repr__(self) -> str:
        """Show the names only: values don't belong in a log."""
        names = ", ".join(_by_name(self))
        return f"{type(self).__name__}({names})"


def _by_name(record: Holder) -> dict[str, object]:
    return {one.name: one.value for one in record.__values__.items}


def schema_of(record: type[Record]) -> Schema:
    """Give the description of a record."""
    schema = record.__schema__
    if schema is None:
        raise DefinitionError(record.__name__, "must have a field")
    return schema
