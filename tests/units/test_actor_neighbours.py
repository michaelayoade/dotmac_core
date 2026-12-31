"""K11a: every text one character away from the right one, and other near ones."""

from typing import Final
from uuid import UUID

from fixed import gives, read, said
from lets_in_access import clock
from near_texts import is_line, neighbours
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


def judged(part: str, base: str, others: tuple[str, ...]) -> int:
    """Say ``other`` where ``base`` is stored, and store it where ``base`` is said."""
    wrong = {"issuer": "WRONG_ISSUER", "outside_id": "UNKNOWN"}[part]
    host = Host(
        **{f"{part}": base, f"stored_{part}": base},
        **({"issuer_of_entry": base} if part == "issuer" else {}),
    )
    desk = gives(Entry, host, host, clock)
    assert reason(desk) == "actor", base
    count = 0
    for other in others:
        line = is_line(other)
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


def test_an_outside_id_one_character_away() -> None:
    for base in OUTSIDE:
        others = neighbours(base)
        assert judged("outside_id", base, others) == len(others)


def test_an_issuer_one_character_away() -> None:
    for base in ISSUERS:
        others = neighbours(base)
        assert judged("issuer", base, others) == len(others)
        for other in others:
            host = Host(issuer_of_entry=other, issuer=base, stored_issuer=base)
            if not is_line(other):
                got = said(Entry, host, host, clock)
                assert got == LINE, other
            else:
                kind, why = signed_in(
                    issuer_of_entry=other, issuer=base, stored_issuer=base
                )
                same = (kind, why) == ("refused", "WRONG_ISSUER")
                assert same, (base, other)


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
            id=UUID(int=1),
            issuer=text,
            outside_id=text,
            subject_id=UUID(int=2),
            withdrawn=False,
        )
        held = (read(stored, "issuer"), read(stored, "outside_id"))
        assert held[0] is text
        assert held[1] is text
        kind, _ = signed_in(outside_id=text, stored_outside_id=text)
        assert kind == "actor", odd
