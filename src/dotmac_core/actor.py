"""Who acts: a person or a program, whose evidence was verified just now."""

import dataclasses
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from enum import Enum, auto
from typing import Final, Never, Self, TypeGuard, final, override
from uuid import UUID

from dotmac_core._asking import asked as _asked
from dotmac_core._unpicklable import unpicklable as _unpicklable
from dotmac_core.choice_field import ChoiceField
from dotmac_core.datetime_field import DateTimeField
from dotmac_core.declared import Declared, field
from dotmac_core.fields import Accepted, DefinitionError, Rejected, derives
from dotmac_core.same import is_tuple
from dotmac_core.schema import Record, SchemaFault
from dotmac_core.snapshot import ID
from dotmac_core.text_field import TextField

#: One line of at most 512 characters: every text that says who.
_LINE: Final = TextField(max_length=512)
_MOMENT: Final = DateTimeField()
_PAIR: Final = 2


class ActorKind(Enum):
    """A person or a program."""

    USER = "user"
    SERVICE = "service"


class Verified(Record):
    """What a verifier found in evidence."""

    issuer: Declared[str] = field(_LINE)
    outside_id: Declared[str] = field(_LINE)
    kind: Declared[ActorKind] = field(ChoiceField(choices=ActorKind))
    evidence_id: Declared[str] = field(_LINE)
    #: When the holder proved who they are, to begin this session or get this key.
    proved_since: Declared[datetime] = field(_MOMENT)
    valid_from: Declared[datetime] = field(_MOMENT)
    valid_until: Declared[datetime] = field(_MOMENT)


@final
@dataclass(frozen=True, slots=True)
class Forged:
    """The evidence isn't what it says."""


@final
@dataclass(frozen=True, slots=True)
class IssuedInFuture:
    """The evidence says that it was issued later than now."""


type EvidenceFault = Forged | IssuedInFuture | SchemaFault
type Clock = Callable[[], datetime]


class Verifier[E](ABC):
    """Judges the evidence of one issuer."""

    @property
    @abstractmethod
    def issuer(self) -> str:
        """Who the evidence comes from."""

    @abstractmethod
    def verify(
        self, evidence: E, now: datetime
    ) -> Accepted[Verified] | Rejected[EvidenceFault]:
        """Say what the evidence proves, or why it proves nothing."""


def _check_id(setting: str, value: object) -> None:
    if isinstance(ID.validate(value), Rejected):
        raise DefinitionError(setting, "must be a UUID")


def _check_line(setting: str, value: object) -> None:
    if isinstance(_LINE.validate(value), Rejected):
        raise DefinitionError(setting, "must be one line of at most 512 characters")


def _check_moment_or_none(setting: str, value: object) -> None:
    if value is not None and isinstance(_MOMENT.validate(value), Rejected):
        raise DefinitionError(setting, "must be a datetime in UTC, or None")


def _check_bool(setting: str, value: object) -> None:
    # The text "false" would count as true.
    if type(value) is not bool:
        raise DefinitionError(setting, "must be a bool")


def _check_kind(setting: str, value: object) -> None:
    # Not its text.
    if type(value) is not ActorKind:
        raise DefinitionError(setting, "must be an ActorKind")


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class Subject:
    """A person or program known to the installation."""

    id: UUID
    kind: ActorKind
    active: bool

    def __post_init__(self) -> None:
        """Refuse what storage may not say."""
        _check_id("subject.id", self.id)
        _check_kind("subject.kind", self.kind)
        _check_bool("subject.active", self.active)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class Identity:
    """How one issuer's name belongs to one subject."""

    id: UUID
    issuer: str
    outside_id: str
    subject_id: UUID
    #: Proof counts only if it is later; ``None``: no such moment applies.
    needs_proof_after: datetime | None
    withdrawn: bool

    def __post_init__(self) -> None:
        """Refuse what storage may not say."""
        _check_id("identity.id", self.id)
        _check_line("identity.issuer", self.issuer)
        _check_line("identity.outside_id", self.outside_id)
        _check_id("identity.subject_id", self.subject_id)
        _check_moment_or_none("identity.needs_proof_after", self.needs_proof_after)
        _check_bool("identity.withdrawn", self.withdrawn)


type Known = tuple[Identity, Subject]


class Directory(ABC):
    """What the installation knows, as it is stored now."""

    @abstractmethod
    def find(self, issuer: str, outside_id: str) -> tuple[Known, ...]:
        """Give every identity that the pair ever had, with its subject."""

    @abstractmethod
    def ended(self, issuer: str, evidence_id: str) -> bool:
        """Say whether this session or key of the issuer was ended."""


class Reason(Enum):
    """Why nobody is signed in: for the refusal record, not for the caller."""

    MISSING = auto()
    REFUSED = auto()
    WRONG_ISSUER = auto()
    NOT_YET_VALID = auto()
    EXPIRED = auto()
    UNKNOWN = auto()
    WITHDRAWN = auto()
    TOO_OLD = auto()
    ENDED = auto()
    INACTIVE = auto()
    OTHER_KIND = auto()


@final
@dataclass(frozen=True, slots=True)
class NotSignedIn:
    """Nobody is signed in."""

    reason: Reason


@final
@dataclass(frozen=True, slots=True)
class Actor:
    """Who acts. Only an entry makes one."""

    __reduce_ex__ = __setstate__ = _unpicklable

    subject_id: UUID
    kind: ActorKind
    identity_id: UUID
    evidence_id: str = dataclasses.field(repr=False)
    valid_until: datetime
    #: The mark of the entry that made it, compared by identity alone.
    origin: object = dataclasses.field(repr=False, compare=False)

    @override
    def __init_subclass__(cls, **_: object) -> None:
        """Refuse at runtime too: a subclass could take a mark in its constructor."""
        setting = "actor"
        raise DefinitionError(setting, "must not be built on")

    def __init__(self, seal: Never, /) -> None:
        """Refuse: no value is a ``Never``, so both type checkers refuse every call."""
        del seal
        setting = "actor"
        raise DefinitionError(setting, "must be made by Entry.actor")

    def __copy__(self) -> Self:
        """Give itself: it never changes."""
        return self

    def __deepcopy__(self, memo: object, /) -> Self:
        """Give itself, and take nothing from the memo, such as another mark."""
        return self


@final
class EntryError(Exception):
    """A part that the host gave has not answered."""

    def __init__(self, part: str) -> None:
        """Name the part, and nothing that it said."""
        super().__init__(f"{part}: gave no answer")
        self.part: Final = part


def _is_accepted(answer: object) -> TypeGuard[Accepted[object]]:
    return type(answer) is Accepted


def _is_verified(value: object) -> TypeGuard[Verified]:
    return type(value) is Verified


def _found_by(answer: object) -> Verified | None:
    """Give what a verifier found; ``None`` if it refused."""
    if type(answer) is Rejected:
        return None
    if _is_accepted(answer) and _is_verified(answer.value):
        return answer.value
    setting = "verifier"
    raise DefinitionError(setting, "must answer with a Verified")


def _said_so(answer: object) -> bool:
    # Nothing is read as a yes or a no.
    if type(answer) is not bool:
        setting = "directory"
        raise DefinitionError(setting, "must answer ended with a bool")
    return answer


def _is_known(one: object) -> TypeGuard[Known]:
    return (
        is_tuple(one)
        and len(one) == _PAIR
        and type(one[0]) is Identity
        and type(one[1]) is Subject
    )


def _known_by(answer: object) -> tuple[Known, ...]:
    if is_tuple(answer):
        known = tuple(one for one in answer if _is_known(one))
        if len(known) == len(answer):
            return known
    setting = "directory"
    rule = "must answer with pairs of an Identity and a Subject"
    raise DefinitionError(setting, rule)


def _subject_of(found: Verified, known: tuple[Known, ...]) -> Subject | None:
    """Give the one subject that the pair has ever named, if it is exactly one."""
    pair = (found.issuer, found.outside_id)
    for identity, subject in known:
        # Texts are compared exactly, whatever the directory thinks.
        if (identity.issuer, identity.outside_id) != pair:
            return None
        if identity.subject_id != subject.id:
            return None
    # One identity listed twice: the answer contradicts itself (D-096).
    if len({identity.id for identity, _ in known}) != len(known):
        return None
    # One pair never goes to a second subject, said the same way each time.
    subjects = {subject for _, subject in known}
    return subjects.pop() if len(subjects) == 1 else None


def _in_use(
    found: Verified, known: tuple[Known, ...]
) -> tuple[Identity, Subject] | Reason:
    """Say which identity the evidence reaches, or why it reaches none."""
    subject = _subject_of(found, known)
    if subject is None:
        return Reason.UNKNOWN
    current = [identity for identity, _ in known if not identity.withdrawn]
    if len(current) != 1:
        return Reason.UNKNOWN if current else Reason.WITHDRAWN
    (identity,) = current
    wrong = _proof_for(found, identity, alone=len(known) == 1)
    return (identity, subject) if wrong is None else wrong


def _proof_for(found: Verified, identity: Identity, *, alone: bool) -> Reason | None:
    """Judge the proof by the moment that the identity in use states, and it alone."""
    moment = identity.needs_proof_after
    # A withdrawn one may state a moment written too far ahead by mistake: it never
    # changes, so comparing with it would shut out its pair for good.
    if moment is None:
        # No moment beside a withdrawn identity of the pair contradicts itself.
        return None if alone else Reason.UNKNOWN
    return None if moment < found.proved_since else Reason.TOO_OLD


def _unfit(found: Verified, subject: Subject) -> Reason | None:
    """Say why this subject doesn't act for this evidence, if it doesn't."""
    if not subject.active:
        return Reason.INACTIVE
    return None if subject.kind is found.kind else Reason.OTHER_KIND


def _wrong_for(found: Verified, issuer: str, now: datetime) -> Reason | None:
    """Say why the evidence doesn't hold at this entry and moment, if it doesn't."""
    if found.issuer != issuer:
        return Reason.WRONG_ISSUER
    if now < found.valid_from or now < found.proved_since:
        return Reason.NOT_YET_VALID
    return None if now < found.valid_until else Reason.EXPIRED


def _made_by(
    mark: object, found: Verified, identity: Identity, subject: Subject
) -> Actor:
    actor = object.__new__(Actor)
    object.__setattr__(actor, "subject_id", subject.id)
    object.__setattr__(actor, "kind", subject.kind)
    object.__setattr__(actor, "identity_id", identity.id)
    object.__setattr__(actor, "evidence_id", found.evidence_id)
    object.__setattr__(actor, "valid_until", found.valid_until)
    object.__setattr__(actor, "origin", mark)
    return actor


def _nobody(reason: Reason) -> Rejected[NotSignedIn]:
    return Rejected((NotSignedIn(reason),))


def _is_function(value: object) -> bool:
    return callable(value)


def _is_a_verifier(value: object) -> bool:
    # By its class: a reference to something that is gone can't be asked.
    return derives(type(value), Verifier)


def _is_a_directory(value: object) -> bool:
    return derives(type(value), Directory)


@final
@dataclass(frozen=True, slots=True, eq=False)
class Entry[E]:
    """The way in for the evidence of one issuer."""

    __reduce_ex__ = __setstate__ = _unpicklable

    issuer: str
    _verifier: Verifier[E] = dataclasses.field(repr=False)
    _directory: Directory = dataclasses.field(repr=False)
    _clock: Clock = dataclasses.field(repr=False)
    _mark: object = dataclasses.field(repr=False)

    @override
    def __init_subclass__(cls, **_: object) -> None:
        """Refuse at runtime too: a subclass could take a mark in its constructor."""
        setting = "entry"
        raise DefinitionError(setting, "must not be built on")

    def __init__(
        self, verifier: Verifier[E], directory: Directory, clock: Clock
    ) -> None:
        """Take the parts that the host gives, and read the issuer once."""
        if not _is_a_verifier(verifier):
            setting = "verifier"
            raise DefinitionError(setting, "must be a Verifier")
        if not _is_a_directory(directory):
            setting = "directory"
            raise DefinitionError(setting, "must be a Directory")
        if not _is_function(clock):
            setting = "clock"
            raise DefinitionError(setting, "must be a function")
        issuer = verifier.issuer
        _check_line("verifier.issuer", issuer)
        object.__setattr__(self, "issuer", issuer)
        object.__setattr__(self, "_verifier", verifier)
        object.__setattr__(self, "_directory", directory)
        object.__setattr__(self, "_clock", clock)
        object.__setattr__(self, "_mark", object())

    def __copy__(self) -> Self:
        """Give itself: it never changes."""
        return self

    def __deepcopy__(self, memo: object, /) -> Self:
        """Give itself: the mark of an actor is in sight, so a memo could swap it."""
        return self

    def actor(self, evidence: E | None) -> Accepted[Actor] | Rejected[NotSignedIn]:
        """Say who acts, as verified just now, or why nobody is signed in."""
        _check_entry(self)
        now = _asked(self._clock, EntryError("clock"))
        if isinstance(_MOMENT.validate(now), Rejected):
            setting = "clock"
            raise DefinitionError(setting, "must give a datetime in UTC")
        if evidence is None:
            return _nobody(Reason.MISSING)
        answer = _asked(
            lambda: self._verifier.verify(evidence, now), EntryError("verifier")
        )
        found = _found_by(answer)
        if found is None:
            return _nobody(Reason.REFUSED)
        wrong = _wrong_for(found, self.issuer, now)
        if wrong is not None:
            return _nobody(wrong)
        judged = self._judged(found)
        if isinstance(judged, Reason):
            return _nobody(judged)
        return Accepted(_made_by(self._mark, found, *judged))

    def _judged(self, found: Verified) -> tuple[Identity, Subject] | Reason:
        """Ask the directory, and say which identity and subject act, or why not."""
        pairs = _asked(
            lambda: self._directory.find(found.issuer, found.outside_id),
            EntryError("directory"),
        )
        reached = _in_use(found, _known_by(pairs))
        if isinstance(reached, Reason):
            return reached
        ended = _asked(
            lambda: self._directory.ended(found.issuer, found.evidence_id),
            EntryError("directory"),
        )
        if _said_so(ended):
            return Reason.ENDED
        unfit = _unfit(found, reached[1])
        return reached if unfit is None else unfit

    def made(self, actor: object) -> bool:
        """Say whether this very entry made the actor."""
        _check_entry(self)
        return type(actor) is Actor and actor.origin is self._mark


def _check_entry(value: object) -> None:
    # The cause, whatever road led here: a class built on ``Entry`` may have a mark.
    if type(value) is not Entry:
        setting = "entry"
        raise DefinitionError(setting, "must be an Entry")
