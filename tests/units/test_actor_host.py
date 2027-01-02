"""K11a: all that is asked of a host, failing and answering wrongly.

Also each abstract part of a host's classes left out once, each text empty, and each
stored thing refused whatever state it is in. Expected answers are from the paper.
"""

from collections.abc import Callable
from datetime import datetime
from itertools import product
from operator import getitem
from typing import Any, override

import pytest
from fixed import gives, read, refuses, said
from hostile import HELD, OF_PYTHON, RAISED, Hostile, kept_nothing, shown
from lets_in_access import (
    ADA,
    NOW,
    Says,
    Stored,
    clock,
    whole_claims,
    whole_identity,
)

from dotmac_core.actor import (
    ActorKind,
    Directory,
    Entry,
    EntryError,
    Identity,
    Subject,
    Verified,
    Verifier,
)
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.record import record_from


def made(verifier: object = None, directory: object = None, time: object = None) -> Any:  # noqa: ANN401
    return gives(
        Entry,
        verifier or Says(),  # type: ignore[arg-type]
        directory or Stored(),  # type: ignore[arg-type]
        time or clock,  # type: ignore[arg-type]
    )


def failing(raised: Callable[[], Exception]) -> Callable[..., Any]:
    def fail(*_: object) -> None:
        raise raised()

    return fail


def places(raised: Callable[[], Exception]) -> dict[str, tuple[str, Any]]:
    """Give an entry for each place where a part of the host is asked."""
    fail = failing(raised)

    class VerifyIsReached(Says):
        verify = property(fail)  # type: ignore[assignment]

    class VerifyAnswers(Says):
        verify = fail

    class FindIsReached(Stored):
        find = property(fail)  # type: ignore[assignment]

    class FindAnswers(Stored):
        find = fail

    class EndedIsReached(Stored):
        ended = property(fail)  # type: ignore[assignment]

    class EndedAnswers(Stored):
        ended = fail

    return {
        "the clock": ("clock", made(time=fail)),
        "looking verify up": ("verifier", made(verifier=VerifyIsReached())),
        "calling verify": ("verifier", made(verifier=VerifyAnswers())),
        "looking find up": ("directory", made(directory=FindIsReached())),
        "calling find": ("directory", made(directory=FindAnswers())),
        "looking ended up": ("directory", made(directory=EndedIsReached())),
        "calling ended": ("directory", made(directory=EndedAnswers())),
    }


def test_no_exception_of_a_host_reaches_the_caller(
    capfd: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
) -> None:
    classes = {one.__name__ for one in OF_PYTHON}
    assert classes >= {"OSError", "ConnectionError", "TimeoutError", "MemoryError"}
    count = 0
    for name, raised in RAISED.items():
        asked: list[int] = []

        def counted(raised: Callable[[], Exception] = raised) -> Exception:
            asked.append(1)  # noqa: B023  # used at once
            return raised()

        for place, (part, desk) in places(counted).items():
            asked.clear()
            error = refuses(EntryError, desk.actor, "ada")
            kept_nothing(error, part)
            # A part that failed isn't asked again.
            assert len(asked) == 1, (name, place)
            count += 1
    assert count == len(RAISED) * 7
    printed = capfd.readouterr()
    leaked = HELD in f"{printed.out}{printed.err}{caplog.text}"
    assert not leaked


def test_the_issuer_is_asked_when_the_entry_is_made_and_never_again() -> None:
    class Once(Says):
        asked = 0

        @property
        @override
        def issuer(self) -> str:
            Once.asked += 1
            if Once.asked > 1:
                raise RuntimeError(HELD)
            return "badges"

    desk = made(verifier=Once())
    got = [said(desk.actor, "ada") for _ in range(2)]
    assert got == ["made", "made"]
    assert Once.asked == 1


class Answers(Says):
    def __init__(self, answer: object) -> None:
        self.answer = answer

    @override
    def verify(self, evidence: str, now: datetime) -> Any:
        return self.answer


class Finds(Directory):
    def __init__(self, answer: object) -> None:
        self.answer = answer

    @override
    def ended(self, issuer: str, evidence_id: str) -> bool:
        return False

    @override
    def find(self, issuer: str, outside_id: str) -> Any:
        return self.answer


def good_identity(**other: object) -> Identity:
    parts: dict[str, Any] = {
        **whole_identity(),
        "id": ADA,
        "issuer": "badges",
        "outside_id": "ada",
        "subject_id": ADA,
        "withdrawn": False,
    }
    return gives(Identity, **{**parts, **other})


def test_a_wrong_answer_is_never_looked_into() -> None:
    subject = gives(Subject, id=ADA, kind=ActorKind.USER, active=True)
    verify = "DefinitionError: verifier: must answer with a Verified"
    pairs = (
        "DefinitionError: directory: "
        "must answer with pairs of an Identity and a Subject"
    )
    cases: list[tuple[str, dict[str, object], str]] = [
        ("verify: hostile", {"verifier": Answers(Hostile())}, verify),
        (
            "verify: hostile inside",
            {"verifier": Answers(gives(Accepted, Hostile()))},
            verify,
        ),
        # Missing isn't refused: nothing at all is no answer.
        ("verify: nothing", {"verifier": Answers(None)}, verify),
        ("find: hostile", {"directory": Finds(Hostile())}, pairs),
        ("find: hostile pair", {"directory": Finds((Hostile(),))}, pairs),
        ("find: identity", {"directory": Finds(((Hostile(), subject),))}, pairs),
        (
            "find: subject",
            {"directory": Finds(((good_identity(), Hostile()),))},
            pairs,
        ),
        # Nothing isn't "knows nobody", which is the empty tuple.
        ("find: nothing", {"directory": Finds(None)}, pairs),
        (
            "clock: hostile",
            {"time": Hostile},
            "DefinitionError: clock: must give a datetime in UTC",
        ),
        (
            "clock: nothing",
            {"time": lambda: None},
            "DefinitionError: clock: must give a datetime in UTC",
        ),
    ]
    for name, parts, words in cases:
        desk = made(**parts)
        got = said(desk.actor, "ada")
        assert got == words, name
    assert len(cases) == 10


def test_a_refusal_of_a_verifier_is_not_looked_into() -> None:
    desk = made(verifier=Answers(gives(Rejected, (Hostile(),))))
    answer = gives(desk.actor, "ada")
    refusal = gives(getitem, read(answer, "errors"), 0)
    got = read(read(refusal, "reason"), "name")
    assert got == "REFUSED"


def test_evidence_is_handed_on_and_never_looked_into() -> None:
    good = gives(
        record_from,
        Verified,
        {
            **whole_claims(),
            "issuer": "badges",
            "outside_id": "ada",
            "kind": ActorKind.USER,
            "evidence_id": "session",
            "valid_from": NOW,
            "valid_until": NOW.replace(year=NOW.year + 1),
        },
    )
    desk = made(verifier=Answers(good))
    # Empty is evidence; only ``None`` is missing.
    for evidence in ("", b"", 0, False, (), Hostile()):
        got = said(desk.actor, evidence)
        same = got == "made"
        assert same


def test_each_abstract_part_is_left_out_once() -> None:
    hosts: dict[type, dict[str, object]] = {
        Verifier: {"issuer": vars(Says)["issuer"], "verify": vars(Says)["verify"]},
        Directory: {"find": vars(Stored)["find"], "ended": vars(Stored)["ended"]},
    }
    count = 0
    for base, parts in hosts.items():
        names = read(base, "__abstractmethods__")
        same = names == frozenset(parts)
        assert same, base
        whole = gives(type, "Whole", (base,), dict(parts))
        got = said(whole)
        assert got == "made"
        for left_out in parts:
            rest = {name: one for name, one in parts.items() if name != left_out}
            partial_class = gives(type, "Partial", (base,), rest)
            got = said(partial_class)
            refused = got.startswith("TypeError: ") and f"'{left_out}'" in got
            assert refused, (left_out, got)
            count += 1
    assert count == 4


#: Empty, or only white space: no text of one line.
EMPTY = ("", " ", "\t", "\u00a0")
LINE = "must be one line of at most 512 characters"


def test_no_text_may_be_empty_whatever_state_holds_it() -> None:
    count = 0
    for text in EMPTY:
        for name, withdrawn in product(("issuer", "outside_id"), (False, True)):
            got = said(
                Identity,
                **{
                    **whole_identity(),
                    "id": ADA,
                    "issuer": "badges",
                    "outside_id": "ada",
                    "subject_id": ADA,
                    "withdrawn": withdrawn,
                    name: text,
                },
            )
            assert got == f"DefinitionError: identity.{name}: {LINE}", withdrawn
            count += 1
        for name in ("issuer", "outside_id", "evidence_id"):
            claims = {
                **whole_claims(),
                "issuer": "badges",
                "outside_id": "ada",
                "kind": ActorKind.USER,
                "evidence_id": "session",
                "valid_from": NOW,
                "valid_until": NOW,
                name: text,
            }
            answer = gives(record_from, Verified, claims)
            got_type = gives(type, answer)
            assert got_type is Rejected, name
            count += 1

        class Named(Says):
            @property
            @override
            def issuer(self) -> str:
                return text  # noqa: B023  # used at once

        got = said(Entry, Named(), Stored(), clock)
        assert got == f"DefinitionError: verifier.issuer: {LINE}"
        count += 1
    assert count == len(EMPTY) * 8


def test_what_is_stored_is_judged_the_same_in_every_state() -> None:
    wrong: dict[str, tuple[object, str]] = {
        "id": ("1", "must be a UUID"),
        "subject_id": (None, "must be a UUID"),
        "issuer": ("a\nb", LINE),
        "outside_id": ("x" * 513, LINE),
    }
    count = 0
    for withdrawn, (name, (value, rule)) in product((False, True), wrong.items()):
        parts: dict[str, object] = {
            **whole_identity(),
            "id": ADA,
            "issuer": "badges",
            "outside_id": "ada",
            "subject_id": ADA,
            "withdrawn": withdrawn,
            name: value,
        }
        got = said(Identity, **parts)
        assert got == f"DefinitionError: identity.{name}: {rule}", withdrawn
        count += 1
    for active, kind in product((False, True), ActorKind):
        got = said(Subject, id="1", kind=kind, active=active)
        assert got == "DefinitionError: subject.id: must be a UUID"
        count += 1
    assert count == 12


def test_no_secret_is_in_a_refusal_of_a_wrong_answer() -> None:
    desk = made(directory=Finds(HELD))
    error = refuses(Exception, desk.actor, "ada")
    leaked = HELD in shown(error)
    assert not leaked
