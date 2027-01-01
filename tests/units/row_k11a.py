"""K11a verified actor: the public calls, written by hand from docs/K11a-actor.md."""

from collections.abc import Callable
from functools import wraps
from types import SimpleNamespace

from fixed import gives, read, said
from lets_in_access import NOW, Says, Stored, clock, entry, signed_in

from dotmac_core.actor import (
    Actor,
    Directory,
    Entry,
    EntryError,
    Forged,
    Identity,
    IssuedInFuture,
    NotSignedIn,
    Reason,
    Subject,
    Verifier,
)

MODULE = "dotmac_core.actor"
#: Each public name and what it has.
MEMBERS = {
    "ActorKind": {"USER", "SERVICE"},
    "Verified": {
        "issuer",
        "outside_id",
        "kind",
        "evidence_id",
        "proved_since",
        "valid_from",
        "valid_until",
    },
    "Forged": set(),
    "IssuedInFuture": set(),
    "EvidenceFault": set(),
    "Clock": set(),
    "Verifier": {"issuer", "verify"},
    "Subject": {"id", "kind", "active"},
    "Identity": {
        "id",
        "issuer",
        "outside_id",
        "subject_id",
        "needs_proof_after",
        "withdrawn",
    },
    "Known": set(),
    "Directory": {"find", "ended"},
    "Reason": {
        "MISSING",
        "REFUSED",
        "WRONG_ISSUER",
        "NOT_YET_VALID",
        "EXPIRED",
        "UNKNOWN",
        "WITHDRAWN",
        "TOO_OLD",
        "ENDED",
        "INACTIVE",
        "OTHER_KIND",
    },
    "NotSignedIn": {"reason"},
    "Actor": {
        "subject_id",
        "kind",
        "identity_id",
        "evidence_id",
        "valid_until",
        "origin",
    },
    "EntryError": set(),
    "Entry": {"issuer", "actor", "made"},
}
#: Each callable and its parameters, as ``rows.MARKS`` says.
HOW = {
    "Forged": "",
    "IssuedInFuture": "",
    "Subject": "*id *kind *active",
    "Identity": "*id *issuer *outside_id *subject_id *needs_proof_after *withdrawn",
    "NotSignedIn": "reason",
    "Actor": "/seal",
    "EntryError": "part",
    "Entry": "verifier directory clock",
    "Entry.actor": "evidence",
    "Entry.made": "actor",
    "Verifier.verify": "self evidence now",
    "Directory.find": "self issuer outside_id",
    "Directory.ended": "self issuer evidence_id",
}


def shaped(call: Callable[..., object], view: Callable[[object], object]) -> object:
    """Give the call with its own signature, and of its answer what can be compared."""

    @wraps(call)
    def seen(*args: object, **kwargs: object) -> object:
        return view(call(*args, **kwargs))

    return seen


def unanswered(call: Callable[..., object]) -> object:
    """Give a call of a base with no answer to give, with its own signature.

    The paper says nothing of what the base does when it is called itself: a body
    that answers nothing and one that raises ``NotImplementedError`` both hold.
    """

    @wraps(call)
    def seen(*args: object, **kwargs: object) -> object:
        try:
            return call(*args, **kwargs)
        except NotImplementedError:
            return None

    return seen


def refusing(call: Callable[..., object]) -> object:
    """Give the call with its own signature; its answer is the words of its refusal."""

    @wraps(call)
    def words(*args: object, **kwargs: object) -> str:
        # The one that refuses takes it by place only, so a name is handed on so.
        return said(call, *args, *kwargs.values())

    return words


def as_it_is(answer: object) -> object:
    return answer


def world() -> SimpleNamespace:
    """The parts of the right calls."""
    desk = gives(entry)
    return SimpleNamespace(desk=desk, actor=gives(signed_in, desk, "ada"))


def right(w: SimpleNamespace) -> dict[str, tuple[object, dict[str, object]]]:
    """One right call of each, with every parameter."""
    subject = {
        "id": read(w.actor, "subject_id"),
        "kind": read(w.actor, "kind"),
        "active": True,
    }
    identity = {
        "id": read(w.actor, "identity_id"),
        "issuer": "badges",
        "outside_id": "ada",
        "subject_id": subject["id"],
        "needs_proof_after": None,
        "withdrawn": False,
    }
    host = {"verifier": Says(), "directory": Stored(), "clock": clock}
    return {
        "Forged": (shaped(Forged, as_it_is), {}),
        "IssuedInFuture": (shaped(IssuedInFuture, as_it_is), {}),
        "Subject": (shaped(Subject, as_it_is), subject),
        "Identity": (shaped(Identity, as_it_is), identity),
        "NotSignedIn": (shaped(NotSignedIn, as_it_is), {"reason": Reason.MISSING}),
        "Actor": (refusing(Actor), {"seal": None}),
        "EntryError": (
            shaped(EntryError, lambda one: read(one, "part")),
            {"part": "clock"},
        ),
        "Entry": (shaped(Entry, lambda one: (type(one), read(one, "issuer"))), host),
        "Entry.actor": (shaped(w.desk.actor, as_it_is), {"evidence": "ada"}),
        "Entry.made": (shaped(w.desk.made, as_it_is), {"actor": w.actor}),
        "Verifier.verify": (
            shaped(Verifier.verify, as_it_is),
            {"self": Says(), "evidence": "ada", "now": NOW},
        ),
        "Directory.find": (
            shaped(Directory.find, as_it_is),
            {"self": Stored(), "issuer": "badges", "outside_id": "ada"},
        ),
        "Directory.ended": (
            unanswered(Directory.ended),
            {"self": Stored(), "issuer": "badges", "evidence_id": "session"},
        ),
    }
