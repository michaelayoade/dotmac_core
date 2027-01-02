"""K11b: every text one character away from a right key or name, and long ones."""

from typing import Final

from fixed import gives, read, said
from foreign_signs import READ_AS, alike
from near_texts import KEY, NAME, neighbours
from test_context_texts import LINE_WORDS, line_parts

from dotmac_core.context import Line

#: Each part of a line, the rule for it, and right values of it.
PARTS: Final = (
    ("doctype", KEY, ("sample.note", "a_b.c_d", "x1.y2")),
    ("action", NAME, ("read", "read_it", "x1")),
    ("fields", NAME, ("title", "title_a")),
)
#: Near ones that are more than one character away.
APART: Final = (
    '"sample.note"',
    "'read'",
    "sample.note@2",
    "read@2",
    "read[0]",
    "sample/read",
    "+-read",
    "read?!",
    "sample.note:read",
    "sample::note",
)


def judged(part: str, rule: object, value: str) -> None:
    """Hold that a text is taken exactly if it follows the rule, and kept whole."""
    given = frozenset({"size", value}) if part == "fields" else value
    parts = line_parts(**{part: given})
    if rule.fullmatch(value) is None:  # type: ignore[attr-defined]
        got = said(Line, **parts)
        assert got == f"DefinitionError: {LINE_WORDS[part]}", (part, value)
    else:
        made = gives(Line, **parts)
        held = read(made, part)
        assert held is given, (part, value)


def test_a_key_or_name_one_character_away() -> None:
    count = 0
    for part, rule, bases in PARTS:
        for base in bases:
            for value in (base, *neighbours(base), *APART):
                judged(part, rule, value)
                count += 1
    assert count > 10000


def test_a_long_key_or_name_is_judged_to_its_end() -> None:
    for part, rule, bases in PARTS:
        base = bases[0]
        for size in (60, 64, 128, 250, 256, 510, 512, 4096):
            long = f"{base}{'x' * size}"
            judged(part, rule, long)
            for bad in (" ", "!", "-", ".", "@", "\n", "\u00e9"):
                judged(part, rule, f"{long}{bad}")
                judged(part, rule, f"{long}{bad}x")


def test_a_key_or_name_with_a_sign_of_another_writing() -> None:
    count = 0
    for part, rule, bases in PARTS:
        for base in bases:
            for value in (*alike(base), *(second for _, second in READ_AS)):
                judged(part, rule, value)
                count += 1
    assert count > 200
