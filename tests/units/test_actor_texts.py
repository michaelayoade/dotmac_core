"""K11a: every text and ID taken, in every near form, judged by the answer."""

from typing import Any, override
from uuid import UUID

from fixed import gives, read, said
from lets_in_access import (
    NOW,
    clock,
    whole_claims,
    whole_identity,
)
from near_texts import (
    OTHER_IDS,
    TAKEN_BY_A_LINE,
    like_id,
    like_text,
    places,
)

from dotmac_core import actor as module
from dotmac_core.actor import (
    ActorKind,
    Directory,
    Entry,
    Identity,
    Subject,
    Verified,
    Verifier,
)
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.record import record_from

#: Each with a space-free base: two names with a composed letter would blur the forms.
ISSUER, OUTSIDE, SESSION = "badges", "ada-1", "session-1"
ONE, TWO = UUID(int=0x1111), UUID(int=0x2222)

#: Where a text is taken, and where an ID is.
TEXTS = (
    "Verifier.issuer",
    "Verified.issuer",
    "Verified.outside_id",
    "Verified.evidence_id",
    "Identity.issuer",
    "Identity.outside_id",
)
IDS = ("Subject.id", "Identity.id", "Identity.subject_id")
#: Every other place, and why no text or ID of a host or caller comes in there.
OTHER = {
    "Verified.kind": "an ActorKind",
    "Verified.proved_since": "a moment",
    "Verified.valid_from": "a moment",
    "Verified.valid_until": "a moment",
    "Verifier.verify(evidence)": "handed on to the host as it came",
    "Verifier.verify(now)": "the core gives it",
    "Subject.kind": "an ActorKind",
    "Subject.active": "a bool",
    "Identity.needs_proof_after": "a moment",
    "Identity.withdrawn": "a bool",
    "Directory.find(issuer)": "the core gives it",
    "Directory.find(outside_id)": "the core gives it",
    "Directory.ended(issuer)": "the core gives it",
    "Directory.ended(evidence_id)": "the core gives it",
    "NotSignedIn.reason": "the core gives it",
    "Actor.subject_id": "the core writes it",
    "Actor.kind": "the core writes it",
    "Actor.identity_id": "the core writes it",
    "Actor.evidence_id": "the core writes it",
    "Actor.valid_until": "the core writes it",
    "Actor.origin": "the core writes it",
    "Actor.__init__(seal)": "no value is one: it is refused",
    "EntryError.__init__(part)": "the core gives it",
    "Entry.issuer": "what Verifier.issuer says",
    "Entry.__init__(verifier)": "a part of the host",
    "Entry.__init__(directory)": "a part of the host",
    "Entry.__init__(clock)": "a part of the host",
    "Entry.actor(evidence)": "anything: it is the verifier's",
    "Entry.made(actor)": "anything",
}


class Host(Verifier[str], Directory):
    """Says exactly what it is given, and knows one identity."""

    def __init__(self, **said_so: object) -> None:
        self.said = {
            "issuer_of_entry": ISSUER,
            "issuer": ISSUER,
            "outside_id": OUTSIDE,
            "evidence_id": SESSION,
            "stored_issuer": ISSUER,
            "stored_outside_id": OUTSIDE,
            "identity_id": TWO,
            "subject_id": ONE,
            "subject": ONE,
            **said_so,
        }
        self.asked_ended: list[tuple[str, str]] = []

    @property
    @override
    def issuer(self) -> str:
        return self.said["issuer_of_entry"]  # type: ignore[return-value]

    @override
    def verify(self, evidence: str, now: object) -> Any:
        return record_from(
            Verified,
            {
                **whole_claims(),
                "issuer": self.said["issuer"],
                "outside_id": self.said["outside_id"],
                "kind": ActorKind.USER,
                "evidence_id": self.said["evidence_id"],
                "valid_from": NOW,
                "valid_until": NOW.replace(year=NOW.year + 1),
            },
        )

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        self.asked_ended.append((issuer, evidence_id))
        return False

    @override
    def find(self, issuer: str, outside_id: str) -> Any:
        identity = Identity(
            **whole_identity(
                id=self.said["identity_id"],  # type: ignore[arg-type]
                issuer=self.said["stored_issuer"],  # type: ignore[arg-type]
                outside_id=self.said["stored_outside_id"],  # type: ignore[arg-type]
                subject_id=self.said["subject_id"],  # type: ignore[arg-type]
                withdrawn=False,
            )
        )
        subject = Subject(
            id=self.said["subject"],  # type: ignore[arg-type]
            kind=ActorKind.USER,
            active=True,
        )
        return ((identity, subject),)


def signed_in(**said_so: object) -> tuple[str, object]:
    """Sign in: the class of the answer's one part, and that part."""
    host = Host(**said_so)
    desk = gives(Entry, host, host, clock)
    answer = gives(desk.actor, "badge")
    kind = gives(type, answer)
    if kind is Rejected:
        errors = read(answer, "errors")
        (one,) = errors  # type: ignore[misc]
        return "refused", read(read(one, "reason"), "name")
    assert kind is Accepted
    return "actor", read(answer, "value")


def test_every_place_of_the_module_is_told() -> None:
    found = places(module)
    told = [*TEXTS, *IDS, *OTHER]
    assert len(told) == len(set(told))
    got = (sorted(found - set(told)), sorted(set(told) - found))
    assert got == ([], [])


def test_the_text_of_an_issuer_of_an_entry() -> None:
    count = 0
    for form, value in like_text(ISSUER).items():
        host = Host(issuer_of_entry=value)
        got = said(Entry, host, host, clock)
        if form not in TAKEN_BY_A_LINE and form != "equal":
            words = "verifier.issuer: must be one line of at most 512 characters"
            assert got == f"DefinitionError: {words}", form
        else:
            desk = gives(Entry, host, host, clock)
            held = read(desk, "issuer")
            assert held is value, form
            kind, part = signed_in(issuer_of_entry=value)
            if form == "equal":
                assert kind == "actor", form
            else:
                same = (kind, part) == ("refused", "WRONG_ISSUER")
                assert same, form
        count += 1
    assert count == len(like_text(ISSUER))


def test_the_texts_that_a_verifier_finds() -> None:
    other = {"issuer": "WRONG_ISSUER", "outside_id": "UNKNOWN"}
    count = 0
    for part, base in (
        ("issuer", ISSUER),
        ("outside_id", OUTSIDE),
        ("evidence_id", SESSION),
    ):
        for form, value in like_text(base).items():
            kind, got = signed_in(**{part: value})
            if form not in TAKEN_BY_A_LINE and form != "equal":
                # ``Verified`` can't be made: the verifier's refusal.
                same = (kind, got) == ("refused", "REFUSED")
                assert same, (part, form)
            elif part == "evidence_id":
                assert kind == "actor", (part, form)
                held = read(got, "evidence_id")
                assert held is value, form
            elif form == "equal":
                assert kind == "actor", (part, form)
            else:
                same = (kind, got) == ("refused", other[part])
                assert same, (part, form)
            count += 1
    assert count == 3 * len(like_text(ISSUER))


def test_the_texts_of_a_stored_identity() -> None:
    count = 0
    for part, base in (("issuer", ISSUER), ("outside_id", OUTSIDE)):
        for form, value in like_text(base).items():
            parts: dict[str, object] = {
                **whole_identity(),
                "id": TWO,
                "issuer": ISSUER,
                "outside_id": OUTSIDE,
                "subject_id": ONE,
                "withdrawn": False,
                part: value,
            }
            got = said(Identity, **parts)
            if form not in TAKEN_BY_A_LINE and form != "equal":
                words = f"identity.{part}: must be one line of at most 512 characters"
                assert got == f"DefinitionError: {words}", form
            else:
                stored = gives(Identity, **parts)
                held = read(stored, part)
                assert held is value, form
                host = Host(**{f"stored_{part}": value})
                desk = gives(Entry, host, host, clock)
                answer = gives(desk.actor, "badge")
                kind = gives(type, answer)
                assert kind is (Accepted if form == "equal" else Rejected), form
            count += 1
    assert count == 2 * len(like_text(ISSUER))


def test_every_id_that_is_stored() -> None:
    words = {
        "Subject.id": "subject.id",
        "Identity.id": "identity.id",
        "Identity.subject_id": "identity.subject_id",
    }
    count = 0
    for place in IDS:
        base = TWO if place == "Identity.id" else ONE
        for form, value in like_id(base).items():
            if place == "Subject.id":
                got = said(Subject, id=value, kind=ActorKind.USER, active=True)
            else:
                part = place.rpartition(".")[2]
                parts: dict[str, object] = {
                    **whole_identity(),
                    "id": TWO,
                    "issuer": ISSUER,
                    "outside_id": OUTSIDE,
                    "subject_id": ONE,
                    "withdrawn": False,
                    part: value,
                }
                got = said(Identity, **parts)
            if form not in OTHER_IDS and form != "equal":
                assert got == f"DefinitionError: {words[place]}: must be a UUID", form
            else:
                assert got == "made", (place, form)
                key = {
                    "Subject.id": "subject",
                    "Identity.id": "identity_id",
                    "Identity.subject_id": "subject_id",
                }[place]
                kind, answer = signed_in(**{key: value})
                if place == "Identity.id":
                    assert kind == "actor", form
                    held = read(answer, "identity_id")
                    assert held is value, form
                elif form == "equal":
                    assert kind == "actor", (place, form)
                else:
                    same = (kind, answer) == ("refused", "UNKNOWN")
                    assert same, (place, form)
            count += 1
    assert count == 3 * len(like_id(ONE))


def test_one_bad_identity_among_good_ones_refuses_the_whole_answer() -> None:
    class Rows(Host):
        """Builds its answer from rows, as storage does."""

        rows: tuple[str, ...] = ()

        @override
        def find(self, issuer: str, outside_id: str) -> Any:
            return tuple(
                (
                    Identity(
                        **whole_identity(
                            id=UUID(int=number),
                            issuer=row,
                            outside_id=OUTSIDE,
                            subject_id=ONE,
                            withdrawn=number != 1,
                        )
                    ),
                    Subject(id=ONE, kind=ActorKind.USER, active=True),
                )
                for number, row in enumerate(self.rows, start=1)
            )

    count = 0
    bad = {
        form: value
        for form, value in like_text(ISSUER).items()
        if form not in TAKEN_BY_A_LINE and form != "equal"
    }
    for (form, value), at in ((one, at) for one in bad.items() for at in range(3)):
        host = Rows()
        rows = [ISSUER] * 3
        rows[at] = value  # type: ignore[call-overload]
        host.rows = tuple(rows)
        desk = gives(Entry, host, host, clock)
        got = said(desk.actor, "badge")
        assert got == "EntryError: directory: gave no answer", (form, at)
        count += 1
    assert count == 3 * len(bad)


def test_what_is_asked_about_ending_is_what_the_verifier_found() -> None:
    count = 0
    for form, value in like_text(SESSION).items():
        if form not in TAKEN_BY_A_LINE and form != "equal":
            continue
        host = Host(evidence_id=value)
        desk = gives(Entry, host, host, clock)
        gives(desk.actor, "badge")
        assert len(host.asked_ended) == 1, form
        ((issuer, asked),) = host.asked_ended
        assert issuer == ISSUER, form
        assert asked is value, form
        count += 1
    assert count > 3
