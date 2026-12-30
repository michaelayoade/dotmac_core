"""One required choice from a fixed list."""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import Enum, Flag
from functools import partial
from types import GetSetDescriptorType, MappingProxyType, MemberDescriptorType
from typing import Final, NamedTuple, Self, TypeGuard, final, override

from dotmac_core.fields import (
    MISSING,
    Absence,
    Accepted,
    DefinitionError,
    FieldType,
    Rejected,
    absence,
)

type ChoiceFault = Absence

#: Python's types whose values can never change, and hold nothing else.
_FIXED: Final[tuple[type[object], ...]] = (
    type(None),
    bool,
    int,
    float,
    str,
    bytes,
    Decimal,
    date,
    object,
)
_GROUPS: Final[tuple[type[object], ...]] = (tuple, frozenset)

# The same functions, with a result that has to be looked at before it is used.
_held_by: Final[Callable[[object], object]] = vars
_read: Final[Callable[[object, str, object], object]] = getattr
_type_of: Final[Callable[[object], type[object]]] = type

_ENUM: Final[type[object]] = Enum
#: What makes every enumeration class.
_MAKER: Final = _type_of(Enum)


def _is_one_of(this: object, those: Iterable[object]) -> bool:
    return any(this is one for one in those)


def _is_enumeration(kind: type[object]) -> bool:
    return issubclass(type(kind), _MAKER) and _is_one_of(_ENUM, kind.__mro__)


def _are_names(held: object) -> TypeGuard[Mapping[str, object]]:
    return _is_one_of(type(held), (dict, MappingProxyType))


def _is_tuple(value: object) -> TypeGuard[tuple[object, ...]]:
    return issubclass(type(value), tuple)


def _is_set(value: object) -> TypeGuard[frozenset[object]]:
    return issubclass(type(value), frozenset)


def _is_opposite(held: Mapping[str, object], kind: type[object]) -> bool:
    """Say whether a flag has a flag or a number as its opposite, or none yet."""
    return not issubclass(kind, Flag) or _is_one_of(
        type(held.get("_inverted_")), (type(None), int, kind)
    )


def _hides_something(kind: type[object]) -> bool:
    """Say whether a class has slots, or answers itself what an object holds."""
    for one in kind.__mro__:
        names = _held_by(one)
        if _is_one_of(one, (*_FIXED, *_GROUPS)) or not _are_names(names):
            continue
        if "__getattribute__" in names or any(
            type(value) is MemberDescriptorType for value in names.values()
        ):
            return True
        if type(names.get("__dict__")) not in (type(None), GetSetDescriptorType):
            return True
    return False


@final
class _Content(NamedTuple):
    """What one choice held at the moment of declaration."""

    choice: object
    held: tuple[tuple[str, object], ...]

    @classmethod
    def of(cls, choice: object) -> Self:
        """Look into a choice, and refuse one that doesn't show what it holds."""
        kind = type(choice)
        held = None if _hides_something(kind) else _held_by(choice)
        if (
            not _is_one_of(_read(kind, "_member_type_", None), (*_FIXED, *_GROUPS))
            or not _are_names(held)
            or "_value_" not in held
        ):
            raise _can_change()
        # Python itself fills this one, whenever it wants: it is no content.
        content = tuple(
            (name, held[name])
            for name in sorted(held)
            if name != "_inverted_" or not issubclass(kind, Flag)
        )
        if not _is_opposite(held, kind):
            raise _can_change()
        return cls(choice, content)

    def inside(self) -> list[object]:
        """Give what it holds, without the way back to its own enumeration."""
        back = type(self.choice)
        return [
            value
            for name, value in self.held
            if name != "__objclass__" or value is not back
        ]

    def marks(self) -> list[str | int]:
        """Say which objects these are."""
        named = [mark for name, one in self.held for mark in (name, id(one))]
        return [id(self.choice), *named]

    def is_unchanged(self) -> bool:
        """Say whether the choice still holds the very same things."""
        held = _held_by(self.choice)
        return (
            _are_names(held)
            and _is_opposite(held, type(self.choice))
            and all(name in held and held[name] is value for name, value in self.held)
        )


def _can_change() -> DefinitionError:
    return DefinitionError(setting="choices", rule="must hold only what can't change")


def _contents(choice: object) -> tuple[_Content, ...]:
    """Give what a choice holds, and every choice inside it; refuse the rest."""
    found: dict[int, _Content] = {}
    waiting = [choice]
    while waiting:
        value = waiting.pop()
        if _is_enumeration(type(value)):
            if id(value) not in found:
                found[id(value)] = _Content.of(value)
                waiting += found[id(value)].inside()
        elif not _is_one_of(type(value), (*_FIXED, *_GROUPS)):
            raise _can_change()
        # Asked in the way of Python itself: a choice could show a part only.
        if _is_tuple(value):
            waiting += tuple[object, ...].__iter__(value)
        elif _is_set(value):
            waiting += frozenset[object].__iter__(value)
    return tuple(found.values())


@final
class _Kept[E](NamedTuple):
    """A choice as it was declared."""

    choice: E
    contents: tuple[_Content, ...]

    def is_unchanged(self) -> bool:
        """Say whether it and every choice inside it hold the same as then."""
        return all(content.is_unchanged() for content in self.contents)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ChoiceField[E: Enum](FieldType[E, ChoiceFault]):
    """Accept one of the choices, unchanged, and nothing else."""

    choices: type[E]
    #: The choices at the moment of declaration: an enumeration can be changed.
    _kept: tuple[_Kept[E], ...] = field(init=False, repr=False, compare=False)
    #: Which objects these are: a choice can't be asked whether it is equal.
    _marks: tuple[str | int, ...] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense."""
        genuine = _is_enumeration(self.choices)
        members = tuple(self.choices.__members__.values()) if genuine else ()
        if not members or any(
            type(one) is not self.choices or _is_one_of(one, (MISSING,))
            for one in members
        ):
            raise DefinitionError(
                setting="choices", rule="must be an enumeration with choices"
            )
        kept = tuple(_Kept(one, _contents(one)) for one in members)
        marks: tuple[str | int, ...] = tuple(
            mark for one in kept for content in one.contents for mark in content.marks()
        )
        object.__setattr__(self, "_kept", kept)
        object.__setattr__(self, "_marks", marks)

    def __copy__(self) -> Self:
        """Give the field itself: it never changes."""
        return self

    def __deepcopy__(self, _: object) -> Self:
        """Give the field itself: it never changes."""
        return self

    @override
    def __reduce__(self) -> tuple[partial["ChoiceField[E]"], tuple[()]]:
        """Declare it again where it is read: a mark is good for one program only."""
        return partial(ChoiceField, choices=self.choices), ()

    @property
    @override
    def value_type(self) -> type[E]:
        """The type of an accepted value."""
        return self.choices

    @override
    def validate(self, value: object) -> Accepted[E] | Rejected[ChoiceFault]:
        """Say whether the value may be used, and if not, why."""
        for one in self._kept:
            if value is one.choice and one.is_unchanged():
                return Accepted(one.choice)
        return absence(value)
