"""Under whom something is done: the actor, a delegation and what belongs together.

A gate of the application makes a context once, at the way in. It is handed on as an
argument: nothing here keeps or looks up a current one.
"""

import dataclasses
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from enum import Enum, auto
from typing import Final, Never, Self, TypeGuard, final, override
from uuid import UUID

from dotmac_core._asking import asked as _asked
from dotmac_core._unpicklable import unpicklable as _unpicklable
from dotmac_core.actor import (
    Actor,
    ActorKind,
    Clock,
    Entry,
    EntryError,
    NotSignedIn,
    Reason,
    Subject,
)
from dotmac_core.datetime_field import DateTimeField
from dotmac_core.declared import check_name
from dotmac_core.doctype import check_key
from dotmac_core.fields import Accepted, DefinitionError, Rejected, derives
from dotmac_core.same import is_set, is_tuple
from dotmac_core.snapshot import ID

_MOMENT: Final = DateTimeField()
_PAIR: Final = 2


def _check_id(setting: str, value: object) -> None:
    if isinstance(ID.validate(value), Rejected):
        raise DefinitionError(setting, "must be a UUID")


def _is_name(value: object) -> bool:
    try:
        check_name(value)
    except DefinitionError:
        return False
    return True


def _check_doctype_key(value: object) -> None:
    try:
        check_key(value)
    except DefinitionError:
        rule = "must be the key of a DocType"
        setting = "line.doctype"
        raise DefinitionError(setting, rule) from None


def _are_names(value: object) -> bool:
    return is_set(value) and all(map(_is_name, value))


class Reach(Enum):
    """On which records a line works: the own ones, or all."""

    OWN = "own"
    ALL = "all"


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class Line:
    """One action on one kind of record."""

    doctype: str
    action: str
    reach: Reach
    #: Each by its name; empty for an action that needs none.
    fields: frozenset[str]

    def __post_init__(self) -> None:
        """Refuse what storage may not say."""
        _check_doctype_key(self.doctype)
        if not _is_name(self.action):
            setting = "line.action"
            raise DefinitionError(setting, "must be a name")
        _check_reach(self.reach)
        if not _are_names(self.fields):
            setting = "line.fields"
            raise DefinitionError(setting, "must be a frozenset of names")


def _check_reach(value: object) -> None:
    # Not its text.
    if type(value) is not Reach:
        setting = "line.reach"
        raise DefinitionError(setting, "must be a Reach")


def _are_lines(value: object) -> bool:
    return is_tuple(value) and bool(value) and all(type(one) is Line for one in value)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class Delegation:
    """What a person lets a service do for him, as it is stored now."""

    id: UUID
    giver_id: UUID
    service_id: UUID
    tenant_id: UUID
    lines: tuple[Line, ...] = dataclasses.field(repr=False)
    valid_until: datetime
    withdrawn: bool

    def __post_init__(self) -> None:
        """Refuse what storage may not say."""
        _check_id("delegation.id", self.id)
        _check_id("delegation.giver_id", self.giver_id)
        _check_id("delegation.service_id", self.service_id)
        _check_id("delegation.tenant_id", self.tenant_id)
        if not _are_lines(self.lines):
            setting = "delegation.lines"
            raise DefinitionError(setting, "must be a tuple of Line, not empty")
        if isinstance(_MOMENT.validate(self.valid_until), Rejected):
            setting = "delegation.valid_until"
            raise DefinitionError(setting, "must be a datetime in UTC")
        _check_bool("delegation.withdrawn", self.withdrawn)


def _check_bool(setting: str, value: object) -> None:
    # The text "false" would count as true.
    if type(value) is not bool:
        raise DefinitionError(setting, "must be a bool")


#: A delegation with the subject of its giver.
type Given = tuple[Delegation, Subject]


class Delegations(ABC):
    """What the installation knows, as it is stored now."""

    @abstractmethod
    def find(self, delegation_id: UUID) -> Given | None:
        """Give the delegation and the subject of its giver, if there is one."""


class DelegationReason(Enum):
    """Why a delegation gives nothing: for the refusal record, not for the caller."""

    UNKNOWN = auto()
    OTHER_SERVICE = auto()
    WITHDRAWN = auto()
    EXPIRED = auto()
    GIVER = auto()


@final
@dataclass(frozen=True, slots=True)
class NotDelegated:
    """The delegation is refused."""

    reason: DelegationReason


@final
@dataclass(frozen=True, slots=True, eq=False)
class Context:
    """Under whom something is done. Only a gate makes one."""

    __reduce_ex__ = __setstate__ = _unpicklable

    actor: Actor
    correlation_id: UUID
    delegation: Delegation | None
    #: The mark of the gate that made it, compared by identity alone.
    origin: object = dataclasses.field(repr=False)

    @override
    def __init_subclass__(cls, **_: object) -> None:
        """Refuse at runtime too, where ``final`` alone says nothing."""
        setting = "context"
        raise DefinitionError(setting, "must not be built on")

    def __init__(self, seal: Never, /) -> None:
        """Refuse: no value is a ``Never``, so both type checkers refuse every call."""
        del seal
        setting = "context"
        raise DefinitionError(setting, "must be made by a Gate")

    def __copy__(self) -> Self:
        """Give itself: it never changes."""
        return self

    def __deepcopy__(self, memo: object, /) -> Self:
        """Give itself, and take nothing from the memo, such as another mark."""
        return self


def _made_by(
    mark: object, actor: Actor, correlation_id: UUID, delegation: Delegation | None
) -> Context:
    context = object.__new__(Context)
    object.__setattr__(context, "actor", actor)
    object.__setattr__(context, "correlation_id", correlation_id)
    object.__setattr__(context, "delegation", delegation)
    object.__setattr__(context, "origin", mark)
    return context


def _is_given(answer: object) -> TypeGuard[Given]:
    return (
        is_tuple(answer)
        and len(answer) == _PAIR
        and type(answer[0]) is Delegation
        and type(answer[1]) is Subject
    )


def _given_by(answer: object) -> Given | None:
    if answer is None:
        return None
    if _is_given(answer):
        return answer
    setting = "delegations"
    rule = "must answer with a Delegation and the Subject of its giver"
    raise DefinitionError(setting, rule)


def _fits(delegation: Delegation, giver: Subject, delegation_id: UUID) -> bool:
    # One rule for every answer that contradicts itself, before anything is used.
    return (delegation.id, giver.id) == (
        delegation_id,
        delegation.giver_id,
    ) and giver.id != delegation.service_id


def _judged(
    actor: Actor, delegation_id: UUID, given: Given | None, now: datetime
) -> Delegation | DelegationReason:
    """Say which delegation the actor acts on, or why it gives nothing."""
    if given is None or not _fits(*given, delegation_id):
        return DelegationReason.UNKNOWN
    delegation, giver = given
    service = (actor.kind, actor.subject_id)
    if service != (ActorKind.SERVICE, delegation.service_id):
        return DelegationReason.OTHER_SERVICE
    if delegation.withdrawn:
        return DelegationReason.WITHDRAWN
    if not now < delegation.valid_until:
        return DelegationReason.EXPIRED
    if not (giver.active and giver.kind is ActorKind.USER):
        return DelegationReason.GIVER
    return delegation


def _are_entries(value: object) -> bool:
    return is_tuple(value) and bool(value) and all(type(one) is Entry for one in value)


def _is_a_delegations(value: object) -> bool:
    # By its class: a reference to something that is gone can't be asked.
    return derives(type(value), Delegations)


def _is_function(value: object) -> bool:
    return callable(value)


@final
@dataclass(frozen=True, slots=True, eq=False)
class Gate:
    """The way in to a context, for the actors of these entries."""

    __reduce_ex__ = __setstate__ = _unpicklable

    # ``Entry[Never]`` is any entry: the gate gives it no evidence, it asks ``made``.
    _entries: tuple[Entry[Never], ...] = dataclasses.field(repr=False)
    _delegations: Delegations = dataclasses.field(repr=False)
    _clock: Clock = dataclasses.field(repr=False)
    _mark: object = dataclasses.field(repr=False)

    @override
    def __init_subclass__(cls, **_: object) -> None:
        """Refuse at runtime too: a subclass could take a mark in its constructor."""
        setting = "gate"
        raise DefinitionError(setting, "must not be built on")

    def __init__(
        self,
        entries: tuple[Entry[Never], ...],
        delegations: Delegations,
        clock: Clock,
    ) -> None:
        """Take the parts that the host gives."""
        if not _are_entries(entries):
            setting = "entries"
            raise DefinitionError(setting, "must be a tuple of Entry, not empty")
        if not _is_a_delegations(delegations):
            setting = "delegations"
            raise DefinitionError(setting, "must be a Delegations")
        if not _is_function(clock):
            setting = "clock"
            raise DefinitionError(setting, "must be a function")
        object.__setattr__(self, "_entries", entries)
        object.__setattr__(self, "_delegations", delegations)
        object.__setattr__(self, "_clock", clock)
        object.__setattr__(self, "_mark", object())

    def __copy__(self) -> Self:
        """Give itself: it never changes."""
        return self

    def __deepcopy__(self, memo: object, /) -> Self:
        """Give itself: the mark of a context is in sight, so a memo could swap it."""
        return self

    def own(
        self, actor: Actor, correlation_id: UUID
    ) -> Accepted[Context] | Rejected[NotSignedIn]:
        """Make a context in which the actor acts for himself."""
        _check_gate(self)
        self._check_actor(actor)
        _check_id("correlation_id", correlation_id)
        if not self._now() < actor.valid_until:
            return Rejected((NotSignedIn(Reason.EXPIRED),))
        return Accepted(_made_by(self._mark, actor, correlation_id, None))

    def delegated(
        self, actor: Actor, correlation_id: UUID, delegation_id: UUID
    ) -> Accepted[Context] | Rejected[NotSignedIn] | Rejected[NotDelegated]:
        """Make a context in which a service acts for the giver of a delegation."""
        _check_gate(self)
        self._check_actor(actor)
        _check_id("correlation_id", correlation_id)
        _check_id("delegation_id", delegation_id)
        now = self._now()
        if not now < actor.valid_until:
            return Rejected((NotSignedIn(Reason.EXPIRED),))
        answer = _asked(
            lambda: self._delegations.find(delegation_id), EntryError("delegations")
        )
        judged = _judged(actor, delegation_id, _given_by(answer), now)
        if isinstance(judged, DelegationReason):
            return Rejected((NotDelegated(judged),))
        return Accepted(_made_by(self._mark, actor, correlation_id, judged))

    def made(self, context: object) -> bool:
        """Say whether this very gate made the context."""
        _check_gate(self)
        return type(context) is Context and context.origin is self._mark

    def _check_actor(self, actor: object) -> None:
        if not any(entry.made(actor) for entry in self._entries):
            setting = "actor"
            raise DefinitionError(setting, "must be made by an entry of this gate")

    def _now(self) -> datetime:
        now = _asked(self._clock, EntryError("clock"))
        if isinstance(_MOMENT.validate(now), Rejected):
            setting = "clock"
            raise DefinitionError(setting, "must give a datetime in UTC")
        return now


def _check_gate(value: object) -> None:
    # The cause, whatever road led here: a class built on ``Gate`` may have a mark.
    if type(value) is not Gate:
        setting = "gate"
        raise DefinitionError(setting, "must be a Gate")
