"""K11a: every text one character away from the right one, and other near ones."""

from collections.abc import Callable
from functools import partial
from typing import Any, Final, override
from uuid import UUID

import pytest
from fixed import gives, read, said
from foreign_signs import READ_AS, alike, foreign_pairs
from lets_in_access import (
    clock,
    whole_identity,
)
from near_texts import neighbours
from test_actor_texts import Host, signed_in

from dotmac_core.actor import Entry, Identity
from dotmac_core.fields import Accepted

LINE: Final = (
    "DefinitionError: verifier.issuer: must be one line of at most 512 characters"
)
#: A name, a number, a mail address and a URL, with a port and without.
ISSUERS: Final = ("badges", "https://a.example", "https://a.example:443")
OUTSIDE: Final = ("ada-1", "17", "ada@x.example", "https://a.example")
_ID: Final = str(UUID(int=0x1234ABCD))
_LONG: Final = "a" * 510
#: The signs, among those added or put in, that no line holds: the controls of ASCII
#: and of Latin-1, half a character, and the ends of a line and of a paragraph.
NOT_IN_A_LINE: Final = frozenset(
    "\x00\x01\x02\x03\x04\x05\x06\x07\x08\t\n\x0b\x0c\r\x0e\x0f"
    "\x10\x11\x12\x13\x14\x15\x16\x17\x18\x19\x1a\x1b\x1c\x1d\x1e\x1f"
    "\x7f\x85\ud800\u2028\u2029"
)
#: Pairs more than one character apart that a mistake could still take for one.
APART: Final = (
    ("https://a.example", "http://a.example"),
    ("https://a.example", "https://a.example:443"),
    ("https://a.example", "https://a.example:80"),
    ("https://a.example:443", "https://a.example:80"),
    ("https://a.example", "https://a.example/"),
    ("https://a.example", "https://www.a.example"),
    ("https://a.example", "a.example"),
    ("https://a.example/a", "https://a.example/%61"),
    ("17", "017"),
    ("17", "0017"),
    ("17", "+17"),
    ("17", "17.0"),
    ("17", "1_7"),
    ("17", "0x11"),
    ("ada@x.example", "ada@y.example"),
    ("ada@x.example", "ada"),
    ("ada@x.example", "ada+1@x.example"),
    ("ada@x.example", "a.da@x.example"),
    ("ada-d-a", "adada"),
    ("ada-1", "ada_1"),
    (_ID, _ID.replace("-", "")),
    (_ID, f"{{{_ID}}}"),
    ("\u00e9va", "\u00c9va"),
    ("stra\u00dfe", "strasse"),
    (f"{_LONG}ax", f"{_LONG}ay"),
    (f"x{_LONG}a", f"y{_LONG}a"),
    (f"{_LONG[:254]}x{_LONG[:200]}", f"{_LONG[:254]}y{_LONG[:200]}"),
)


def reason(desk: Entry[str]) -> str:
    """Sign in once more at the same entry: ``actor``, or the reason."""
    answer = gives(desk.actor, "badge")
    if gives(type, answer) is Accepted:
        return "actor"
    errors = read(answer, "errors")
    (one,) = errors  # type: ignore[misc]
    return str(read(read(one, "reason"), "name"))


class Kept(Host):
    """A ``Host`` that builds what says the base once, and hands it out again.

    Half of the sign-ins say the base again, as evidence or as what is stored; only
    what differs from it is built for each call.
    """

    def __init__(self, **said_so: object) -> None:
        super().__init__(**said_so)
        self.base = dict(self.said)
        self.kept: dict[tuple[str, ...], object] = {}

    def held(self, parts: tuple[str, ...], build: Callable[[], object]) -> object:
        if any(self.said[part] != self.base[part] for part in parts):
            return build()
        if parts not in self.kept:
            self.kept[parts] = build()
        return self.kept[parts]

    @override
    def verify(self, evidence: str, now: object) -> Any:
        parts = ("issuer", "outside_id")
        return self.held(parts, partial(super().verify, evidence, now))

    @override
    def find(self, issuer: str, outside_id: str) -> Any:
        parts = ("stored_issuer", "stored_outside_id")
        return self.held(parts, partial(super().find, issuer, outside_id))


def judged(part: str, base: str, others: tuple[str, ...]) -> int:
    """Say ``other`` where ``base`` is stored, and store it where ``base`` is said."""
    wrong = {"issuer": "WRONG_ISSUER", "outside_id": "UNKNOWN"}[part]
    host = Kept(
        **{f"{part}": base, f"stored_{part}": base},
        **({"issuer_of_entry": base} if part == "issuer" else {}),
    )
    desk = gives(Entry, host, host, clock)
    assert reason(desk) == "actor", base
    count = 0
    for other in others:
        # No near text here is blank or too long: only its signs can rule it out.
        line = not NOT_IN_A_LINE & set(other)
        host.said[part] = other
        got = reason(desk)
        assert got == (wrong if line else "REFUSED"), (part, base, other)
        host.said[part] = base
        if line:
            host.said[f"stored_{part}"] = other
            got = reason(desk)
            assert got == "UNKNOWN", (part, base, other)
            host.said[f"stored_{part}"] = base
        count += 1
    return count


@pytest.mark.parametrize("base", OUTSIDE)
def test_an_outside_id_one_character_away(base: str) -> None:
    others = neighbours(base)
    assert judged("outside_id", base, others) == len(others)


@pytest.mark.parametrize("base", ISSUERS)
def test_an_issuer_one_character_away(base: str) -> None:
    others = neighbours(base)
    assert judged("issuer", base, others) == len(others)


@pytest.mark.parametrize("base", ISSUERS)
def test_an_entry_of_an_issuer_one_character_away(base: str) -> None:
    """The entry's own issuer is the near one; evidence and storage say the base."""
    host = Kept(issuer=base, stored_issuer=base)
    for other in neighbours(base):
        host.said["issuer_of_entry"] = other
        if NOT_IN_A_LINE & set(other):
            got = said(Entry, host, host, clock)
            assert got == LINE, other
        else:
            got = reason(gives(Entry, host, host, clock))
            assert got == "WRONG_ISSUER", (base, other)


def test_near_ones_that_are_more_than_one_character_apart() -> None:
    for first, second in APART:
        for part in ("issuer", "outside_id"):
            assert judged(part, first, (second,)) == 1
            assert judged(part, second, (first,)) == 1
        host = Host(issuer_of_entry=first, issuer=second, stored_issuer=second)
        desk = gives(Entry, host, host, clock)
        assert reason(desk) == "WRONG_ISSUER", (first, second)


def test_a_line_is_kept_whole_however_long_and_whatever_it_holds() -> None:
    #: At the limit, with characters that a fold or a normal form would lengthen.
    for odd in ("\ufb03", "\u0130", "\u00df", "\ufdfa", "\u212a"):
        text = odd * 512
        stored = gives(
            Identity,
            **whole_identity(
                id=UUID(int=1),
                issuer=text,
                outside_id=text,
                subject_id=UUID(int=2),
                withdrawn=False,
            ),
        )
        held = (read(stored, "issuer"), read(stored, "outside_id"))
        assert held[0] is text
        assert held[1] is text
        kind, _ = signed_in(outside_id=text, stored_outside_id=text)
        assert kind == "actor", odd


def test_signs_of_another_writing() -> None:
    for base in ("ada-1", "17", "ada@x.example", "https://a.example"):
        others = alike(base)
        for part in ("issuer", "outside_id"):
            assert judged(part, base, others) == len(others)
    for first, second in (*foreign_pairs("ada"), *READ_AS):
        for part in ("issuer", "outside_id"):
            assert judged(part, first, (second,)) == 1
            assert judged(part, second, (first,)) == 1


def test_an_issuer_and_an_outside_id_are_not_one_set_of_texts() -> None:
    """Exchanged, doubled or cut elsewhere, a pair is another pair."""
    right = ("badges", "ada-1")
    others = (
        ("ada-1", "badges"),
        ("badges", "badges"),
        ("ada-1", "ada-1"),
        ("badge", "sada-1"),
        ("badgesa", "da-1"),
        ("badges", "badgesada-1"),
        ("badgesada-1", "ada-1"),
        ("badges ada-1", "badges ada-1"),
    )
    host = Host()
    desk = gives(Entry, host, host, clock)
    assert reason(desk) == "actor"
    for issuer, outside_id in others:
        host.said.update(stored_issuer=issuer, stored_outside_id=outside_id)
        got = reason(desk)
        assert got == "UNKNOWN", (issuer, outside_id)
        host.said.update(stored_issuer=right[0], stored_outside_id=right[1])
    assert reason(desk) == "actor"
