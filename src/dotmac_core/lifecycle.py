"""Which states a record may have, and which moves there are between them."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from enum import Enum
from typing import Final, Self, TypeGuard, final, override

from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declared, check_name
from dotmac_core.doctype import AnyDocType, check_doctype
from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
    Rejected,
    shown,
)

# The same function, with a result that has to be looked at before it is used.
_held_by: Final[Callable[[object], Mapping[str, object]]] = vars


@final
@dataclass(frozen=True, slots=True)
class UnknownState:
    """What the record is said to be in is no state of its lifecycle."""


@final
@dataclass(frozen=True, slots=True)
class UnknownMove:
    """No move has this code."""


@final
@dataclass(frozen=True, slots=True)
class NotFromHere:
    """There is such a move, but not from this state."""


@final
@dataclass(frozen=True, slots=True)
class Blocked:
    """What has to be so before the move may happen, and isn't said to be."""

    needs: tuple[str, ...]


type MoveFault = UnknownState | UnknownMove | NotFromHere | Blocked


def _is_state(value: object) -> TypeGuard[Enum]:
    # By its class: a reference to something that is gone can't be asked.
    return issubclass(type(value), Enum)


def _named(value: object) -> str:
    # From the members themselves: ``name`` may be the program's own, and fail, and a
    # choice may hold a number that Python refuses to show.
    if _is_state(value):
        for name, member in type(value).__members__.items():
            if member is value:
                return name
    return shown(value)


@final
@dataclass(frozen=True, slots=True)
class Move[B: Enum, A: Enum]:
    """One way from a state to a state, and what must be so before."""

    code: str
    before: B
    after: A
    needs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense; the states are judged later."""
        _check_move(self)

    def __copy__(self) -> Self:
        """Give itself: it never changes."""
        return self

    def __deepcopy__(self, memo: object, /) -> Self:
        """Give itself, and take nothing from the memo, such as a list of needs."""
        return self

    @override
    def __eq__(self, other: object) -> bool:
        """Compare code and needs, and the states by which they are."""
        return (
            _is_move(other)
            and (self.code, self.needs) == (other.code, other.needs)
            and self.before is other.before
            and self.after is other.after
        )

    @override
    def __hash__(self) -> int:
        """Agree with what is equal, and ask no state."""
        return hash((self.code, self.needs))

    @override
    def __repr__(self) -> str:
        """Show the states by name: Python can't show every value."""
        way = f"{_named(self.before)} -> {_named(self.after)}"
        return f"Move({self.code}: {way}, needs {self.needs})"


def _is_move(value: object) -> TypeGuard[Move[Enum, Enum]]:
    return type(value) is Move


def _check_move(move: Move[Enum, Enum]) -> None:
    """Say what a right move is, when it is made and when a lifecycle takes it."""
    check_name(move.code)
    if type(move.needs) is not tuple:
        raise DefinitionError(move.code, "must have a tuple of needs")
    for need in move.needs:
        check_name(need)
    for need in move.needs:
        if move.needs.count(need) > 1:
            raise DefinitionError(need, "must be there once")


def _field_of(doctype: AnyDocType, state: object) -> tuple[str, object]:
    """Give name and default of the state, a choice that the record itself has."""
    held = _held_by(doctype.record)
    for member in doctype.schema.members:
        own = not member.source and held.get(member.name) is state
        if own and type(member.field) is ChoiceField:
            return member.name, member.default
    rule = "must have a choice of its own as its state"
    raise DefinitionError(doctype.key, rule)


def _check_moves[E: Enum](start: E, moves: tuple[Move[E, E], ...]) -> None:
    """Refuse moves that leave the states, or a code with two ends from one."""
    states = tuple(type(start).__members__.values())
    left: list[tuple[str, int]] = []
    for move in moves:
        # Again: a copy may have been given other parts than it was made with.
        _check_move(move)
        ends: tuple[object, ...] = (move.before, move.after)
        # By which they are: another choice may have an equal value.
        if not all(any(end is state for state in states) for end in ends):
            rule = f"must go from a state to a state of {type(start).__name__}"
            raise DefinitionError(move.code, rule)
        way = (move.code, id(move.before))
        if way in left:
            rule = f"must leave {_named(move.before)} once"
            raise DefinitionError(move.code, rule)
        left.append(way)


@final
@dataclass(frozen=True, slots=True)
class Lifecycle[E: Enum]:
    """The states of one kind of record, and the moves between them.

    It says what may follow, and changes nothing itself.
    """

    doctype: AnyDocType
    # So ``replace`` is refused: Pyright doesn't look at what that is given.
    state: str = field(init=False)
    start: E
    moves: tuple[Move[E, E], ...]

    def __init__(
        self,
        doctype: AnyDocType,
        state: Declared[E],
        *,
        start: E,
        moves: tuple[Move[E, E], ...],
    ) -> None:
        """Refuse a definition that makes no sense."""
        check_doctype(doctype)
        name, default = _field_of(doctype, state)
        # ``MISSING`` stands for no default, and would otherwise be its own start.
        if default is MISSING or default is not start:
            rule = f"must have its start as the default of {name}"
            raise DefinitionError(doctype.key, rule)
        if (
            type(moves) is not tuple
            or not moves
            or not all(type(move) is Move for move in moves)
        ):
            raise DefinitionError(doctype.key, "must have a tuple of moves")
        _check_moves(start, moves)
        object.__setattr__(self, "doctype", doctype)
        object.__setattr__(self, "state", name)
        object.__setattr__(self, "start", start)
        object.__setattr__(self, "moves", moves)

    def __copy__(self) -> Self:
        """Give itself: it never changes."""
        return self

    def __deepcopy__(self, memo: object, /) -> Self:
        """Give itself, and take nothing from the memo, such as other moves."""
        return self

    def after(
        self, code: object, now: object, met: frozenset[str] = frozenset()
    ) -> Accepted[E] | Rejected[MoveFault]:
        """Say which state follows, or the first thing that is in the way."""
        _check_life(self)
        if not any(now is state for state in type(self.start).__members__.values()):
            return Rejected((UnknownState(),))
        named = [move for move in self.moves if type(code) is str and move.code == code]
        if not named:
            return Rejected((UnknownMove(),))
        # Only a plain text says it: others may answer ``in`` in their own way.
        texts = met if type(met) is frozenset else frozenset[str]()
        said = {text for text in texts if type(text) is str}
        for move in named:
            if move.before is now:
                missing = tuple(need for need in move.needs if need not in said)
                if missing:
                    return Rejected((Blocked(missing),))
                return Accepted(move.after)
        return Rejected((NotFromHere(),))

    @override
    def __eq__(self, other: object) -> bool:
        """Compare DocType, field and moves; the start is the field's default."""
        return (
            _is_lifecycle(other)
            and (self.doctype, self.state) == (other.doctype, other.state)
            and self.moves == other.moves
        )

    @override
    def __hash__(self) -> int:
        """Agree with what is equal."""
        return hash((self.doctype, self.state, self.moves))

    @override
    def __repr__(self) -> str:
        """Show key, state and moves, and no default of the schema."""
        return f"Lifecycle({self.doctype.key}.{self.state}: {self.moves})"


def _check_life(value: object) -> None:
    # A class built on ``Lifecycle`` may have a constructor that judges nothing.
    if type(value) is not Lifecycle:
        setting = "lifecycle"
        raise DefinitionError(setting, "must be a Lifecycle")


def _is_lifecycle(value: object) -> TypeGuard[Lifecycle[Enum]]:
    return type(value) is Lifecycle


@final
@dataclass(frozen=True, slots=True)
class NoLifecycle:
    """A kind without states, said rather than forgotten."""

    doctype: AnyDocType

    def __post_init__(self) -> None:
        """Refuse what is no kind of record."""
        check_doctype(self.doctype)

    def __copy__(self) -> Self:
        """Give itself: it never changes."""
        return self

    def __deepcopy__(self, memo: object, /) -> Self:
        """Give itself, and take nothing from the memo, such as another DocType."""
        return self


type Life = Lifecycle[Enum] | NoLifecycle
