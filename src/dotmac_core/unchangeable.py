"""What can't change once it was made: the settings of a field, and values."""

from collections.abc import Callable, Iterator, Mapping
from dataclasses import Field, dataclass, fields
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from enum import Enum, Flag, IntEnum, IntFlag, ReprEnum, StrEnum
from functools import cached_property
from types import MemberDescriptorType
from typing import Final, Protocol, TypeGuard, final, runtime_checkable
from uuid import UUID

from dotmac_core.fields import Field as KindOfField
from dotmac_core.fields import is_class

#: Python's types whose values never change, and hold nothing else.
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
#: The same, though a choice doesn't hold them.
_FIXED_TOO: Final[tuple[type[object], ...]] = (complex, timedelta)

# The same functions, with a result that has to be looked at before it is used.
_held_by: Final[Callable[[object], Mapping[str, object]]] = vars
#: What computes something once, and keeps it.
_LATER: Final[type[object]] = cached_property
_read: Final[Callable[[MemberDescriptorType, object, type[object]], object]] = (
    MemberDescriptorType.__get__
)
#: Classes of Python whose room holds nothing that can change, or what can be asked.
_STAYS: Final[tuple[type[object], ...]] = (
    *_FIXED,
    *_FIXED_TOO,
    datetime,
    time,
    tuple,
    frozenset,
)
#: Classes of Python's own under a choice or a data class: none keeps a result. By
#: number, which none of them gives up, for they are never gone.
_PYTHONS: Final = frozenset(
    map(id, (*_STAYS, Enum, ReprEnum, StrEnum, IntEnum, Flag, IntFlag))
)
#: The size of one place for a value: that of an item of a tuple.
_POINTER: Final = tuple.__itemsize__
#: Those among them that keep something.
_ASKED: Final[tuple[type[object], ...]] = (tuple, frozenset, datetime, time)
#: What a base of Python's own keeps is asked of that base, past the program.
_walker: Final[Callable[[object, str], Callable[[object], Iterator[object]]]] = getattr
_reader: Final[Callable[[object, str], Callable[[object], object]]] = getattr
_names_in: Final[Callable[[object, str, dict[str, object]], dict[str, object]]] = (
    getattr
)


@final
@dataclass(frozen=True, slots=True)
class Spelling:
    """``Ref[...]`` as it was written to a link, after the link has judged it.

    It is kept, not built again: Python may give the alias of another class that it
    remembers. Nothing is looked into here, so only ``Link`` makes one.
    """

    alias: type[object]

    def __init__(self) -> None:
        """Refuse: what is in it is not judged here."""
        msg = "only Link makes a spelling"
        raise TypeError(msg)


@final
@dataclass(frozen=True, slots=True)
class Said:
    """What a kind said of itself when it was declared, after it was judged.

    Its written type is not looked into, so only ``check_kind`` makes one.
    """

    value_type: type[object]
    written_type: type[object]
    basic: KindOfField[object, object]
    takes_null: bool

    def __init__(self) -> None:
        """Refuse: what is in it is not judged here."""
        msg = "only check_kind makes it"
        raise TypeError(msg)


@runtime_checkable
class _Rules(Protocol):
    """How a data class was made."""

    frozen: bool
    eq: bool


@dataclass
class _Data:
    """Stands for any data class."""


def _is_one_of(kind: type[object], kinds: tuple[type[object], ...]) -> bool:
    # By identity: a class may compare itself in its own way, or have no hash.
    return any(kind is one for one in kinds)


def _is_choice(value: object) -> TypeGuard[Enum]:
    # By its class: a reference to something that is gone can't be asked.
    return issubclass(type(value), Enum)


def _is_group(value: object) -> TypeGuard[tuple[object, ...] | frozenset[object]]:
    return _is_one_of(type(value), (tuple, frozenset))


def _in_python(value: object) -> tuple[object, ...] | None:
    """Give what Python's own values hold; ``None`` for all others."""
    if _is_one_of(type(value), _FIXED):
        return ()
    if type(value) is UUID:
        # Python takes anything for ``is_safe``, a list too.
        return value.int, value.is_safe
    return tuple(value) if _is_group(value) else None


def _in_time(value: object) -> tuple[object, ...] | None:
    """Give what a time or its zone holds; ``None`` for all others."""
    if type(value) is timezone:
        return value.utcoffset(None), value.tzname(None)
    if type(value) is datetime or type(value) is time:
        # Another zone, a class too, may answer in its own way each time.
        fixed = value.tzinfo is None or type(value.tzinfo) is timezone
        return (value.tzinfo,) if fixed else None
    return None


def _remembers(kind: type[object]) -> bool:
    """Say whether a value of this class keeps a result on itself later."""
    # Not through Python's own, which have many names: asked for every record.
    own = (base for base in kind.__mro__ if id(base) not in _PYTHONS)
    held = (one for base in own for one in _held_by(base).values())
    # By its class: a reference to something that is gone can't be asked.
    return any(issubclass(type(one), _LATER) for one in held)


def _is_slot(one: object, of: type[object]) -> TypeGuard[MemberDescriptorType]:
    # One that was borrowed from another class can't be asked about a value.
    return type(one) is MemberDescriptorType and one.__objclass__ is of


def _in_slots(value: object) -> list[tuple[str, object]]:
    """Give what every filled slot of a value holds, read from the slot itself.

    One may stand under another of the same name, and asking the value by name
    would run the program's code.
    """
    found: list[tuple[str, object]] = []
    for base in type(value).__mro__:
        for name, one in _held_by(base).items():
            if _is_slot(one, base):
                try:
                    found.append((name, _read(one, value, base)))
                except AttributeError:
                    continue  # never filled
    return found


def _has_hidden_room(kind: type[object]) -> bool:
    """Say whether a value of this class has room that can't be looked at.

    A class keeps something on its values only where they have room for it. Down to
    one of ``_STAYS``, every byte has to be a slot that a class statement named: the
    ``__dict__`` and ``__weakref__`` of such a class take none of that room. A class
    written in C that has more keeps it out of sight.
    """
    base, slots = kind, 0
    while not _is_one_of(base, _STAYS):
        held = _held_by(base)
        if "__slots__" in held:  # the members of a class in C are no such names
            # Each slot once: one may stand under more than one name.
            slots += len({id(one) for one in held.values() if _is_slot(one, base)})
        base = base.__base__ or object
    room = base.__basicsize__ + slots * _POINTER
    return kind.__basicsize__ > room or kind.__itemsize__ > base.__itemsize__


def _is_pythons(choice: Enum, name: str, value: object) -> bool:
    """Say whether Python put it there and it may not be fixed."""
    # The class of the choice, and the name it was given, which may be of a class
    # of its own: what that keeps is read with the names.
    if name == "__objclass__":
        return value is type(choice)
    return name == "_name_" and _is_a_name_of(choice, value)


def _is_a_name_of(choice: Enum, value: object) -> bool:
    return any(value is one for one in type(choice).__members__)


def _kept_under(choice: Enum, wanted: str) -> tuple[object, ...]:
    """Give what a choice keeps under one of Python's names."""
    held = _held_by(choice)
    if wanted in held:
        return (held[wanted],)
    # Kept in a slot: this road is that of every record, so look there only now.
    return tuple(one for name, one in _in_slots(choice) if name == wanted)


def _keeps_unseen(kind: type[object]) -> bool:
    """Say whether an object of this class can keep what can't be seen now.

    Whatever looks into an object that a program made asks this of its class first.
    """
    return _has_hidden_room(kind) or _remembers(kind)


def _standing_on(value: object) -> list[tuple[str, object]]:
    """Give what stands in the slots and the ``__dict__`` of a value, by name."""
    return [*_in_slots(value), *_names_in(value, "__dict__", {}).items()]


def _read_all(
    value: object, *names: object
) -> tuple[list[tuple[str, object]], list[object]]:
    """Read what stands on a value, and what its names keep, at every depth.

    A name may be of a class of its own, and keep things as any object does, under
    names that may keep things too. Each is read once. A choice, and a name that could
    keep what can't be seen now, are given whole, to be judged with the rest: a choice
    by what it keeps, such a name by being refused.
    """
    own = _standing_on(value)
    waiting = [*names, *(name for name, _ in own)]
    beside: list[object] = []
    # Every one of them is held by what was read, so no number is used again.
    seen: set[int] = set()
    while waiting:
        name = waiting.pop()
        if type(name) is str or id(name) in seen:  # nearly every name: one look
            continue
        seen.add(id(name))
        if _is_choice(name) or _keeps_unseen(type(name)):
            beside.append(name)
        else:
            for under, one in _standing_on(name):
                waiting.append(under)
                beside.append(one)
    return own, beside


def _in_bases(choice: Enum) -> tuple[object, ...] | None:
    """Give what the classes under a choice keep for it; ``None`` if it can change.

    A list, a dictionary, a set and whatever stands on them keep what they hold out
    of sight, and so does any class with room of that kind. A ``cached_property``
    keeps its result on the choice once it is read, as on a data class, and one of
    the class of its name on the name.
    """
    kind: type[object] = type(choice)
    if _keeps_unseen(kind):
        return None
    for name in _kept_under(choice, "_name_"):
        if type(name) is not str and _keeps_unseen(type(name)):
            return None
    if not issubclass(kind, _ASKED):  # asked for every record: one look, mostly
        return ()
    for base in (tuple, frozenset):
        if issubclass(kind, base):
            return tuple(_walker(base, "__iter__")(choice))
    timed = datetime if issubclass(kind, datetime) else time
    zone = _reader(_held_by(timed)["tzinfo"], "__get__")(choice)
    # The zone is judged as on any value: its name may be of a class of its own.
    fixed = zone is None or (type(zone) is timezone and cannot_change(zone))
    return () if fixed else None


def _on_choice(choice: Enum) -> tuple[object, ...] | None:
    """Give all that a choice keeps at this moment: bases, value, attributes, slots."""
    below = _in_bases(choice)
    if below is None:
        return None
    given = _kept_under(choice, "_name_")
    own, beside = _read_all(
        choice, *(one for one in given if _is_a_name_of(choice, one))
    )
    kept = (one for name, one in own if not _is_pythons(choice, name, one))
    return (*below, *beside, *kept)


def _walk(value: object, inside: Callable[[object], tuple[object, ...] | None]) -> bool:
    """Look at a value and all that ``inside`` finds in it, each thing once."""
    waiting = [value]
    # Kept with the values themselves: a number is used again once one is gone.
    seen: dict[int, object] = {}
    while waiting:
        one = waiting.pop()
        parts = () if id(one) in seen else inside(one)
        if parts is None:
            return False
        seen[id(one)] = one
        waiting += parts
    return True


def _in_chosen(value: object) -> tuple[object, ...] | None:
    return _on_choice(value) if _is_choice(value) else _in_python(value)


def holds_only_fixed(choice: object) -> bool:
    """Judge what a ``ChoiceField`` takes: Python's fixed values and choices only.

    Its choices are given together, so each thing is looked at once.
    """
    return _walk(choice, _in_chosen)


def _is_made_frozen(kind: type[object]) -> TypeGuard[type[_Data]]:
    # Its own rules, not inherited ones: a class on a frozen one isn't frozen.
    rules = _held_by(kind).get("__dataclass_params__")
    return isinstance(rules, _Rules) and rules.frozen and rules.eq


def _parts(kind: type[object]) -> tuple[str, ...] | None:
    """Name the parts of a frozen data class; ``None`` if it is something else.

    One on a class that keeps something out of sight, as a decoder of Python does,
    changes as that class does.
    """
    # On a list, for instance, it is made by the list, and can change as one.
    if not _is_made_frozen(kind) or kind.__new__ is not object.__new__:
        return None
    if _keeps_unseen(kind):
        return None
    parts: tuple[Field[object], ...] = fields(kind)
    if all(part.compare or part.name.startswith("_") for part in parts):
        return tuple(part.name for part in parts)
    return None


def _carried_by(value: object, parts: tuple[str, ...]) -> tuple[object, ...] | None:
    """Give all that is on the value; ``None`` if a part is only on its class."""
    # A part that is only on the class can be changed there.
    own, beside = _read_all(value)
    if not {name for name, _ in own} >= {*parts}:
        return None
    return (*(one for _, one in own), *beside)


def _is_frozen_set(value: object) -> TypeGuard[frozenset[object]]:
    return _is_one_of(type(value), (frozenset,))


def carried(value: object) -> dict[object, object]:
    """Name everything on a value, as ``cannot_change`` looks at it.

    A member of a frozen set is named by itself, what Python's own values hold by its
    place, and everything else by its slots and attributes. A class and a choice
    stay the program's: nothing is given for them.
    """
    if _is_frozen_set(value):
        return {one: one for one in value}
    if _is_choice(value) or is_class(value):
        return {}
    for look in (_in_python, _in_time):
        inside = look(value)
        if inside is not None:
            return dict(enumerate(inside))
    named: dict[object, object] = {}
    for name, one in _standing_on(value):
        named[(name, len(named)) if name in named else name] = one
    return named


def _inside(value: object) -> tuple[object, ...] | None:
    """Give what a value holds; ``None`` if it can change itself."""
    if _is_choice(value):
        # What the program puts on a choice afterwards is its own; what its class
        # stands on is not something put there.
        below = _in_bases(value)
        return None if below is None else (*below, *_kept_under(value, "_value_"))
    if type(value) is Spelling:
        return ()
    if type(value) is Said:
        # Its ``basic`` is read for its settings, so it is looked into. The class is
        # the program's own. The written type only says which class that is, was
        # judged so, and no rule is read from it; Python's alias with brackets would
        # count as changeable, whatever stands in it.
        return (value.basic,)
    if _is_one_of(type(value), _FIXED_TOO) or is_class(value):
        return ()
    for look in (_in_python, _in_time):
        inside = look(value)
        if inside is not None:
            return inside
    parts = _parts(type(value))
    return None if parts is None else _carried_by(value, parts)


def cannot_change(value: object) -> bool:
    """Say whether a value, and everything inside it, stays as it is.

    For a value that is given while the program runs: its enumeration was judged
    when it was declared, and what was put on a choice since is the program's own.
    """
    return _walk(value, _inside)


def _declared_inside(value: object) -> tuple[object, ...] | None:
    return _on_choice(value) if _is_choice(value) else _inside(value)


def is_fixed_as_declared(value: object) -> bool:
    """Judge what stands in a declaration: every choice by all it keeps now."""
    return _walk(value, _declared_inside)


def makes_unchangeable(kind: object) -> bool:
    """Say whether something is a type whose values can't change themselves."""
    if not is_class(kind):
        return False
    if issubclass(kind, Enum):
        return is_fixed_as_declared(tuple(kind.__members__.values()))
    python = _FIXED + _FIXED_TOO + (datetime, time, timezone, UUID, tuple, frozenset)
    return _is_one_of(kind, python) or _parts(kind) is not None
