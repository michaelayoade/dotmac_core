"""Every small text field: each pair of limits, and text read to its last place."""

from decimal import Decimal
from functools import partial
from itertools import product
from operator import ne
from typing import Any

from apart import apart, gives, namesake, said, several, twice
from fixed import again, read, told_apart

from dotmac_core.fields import (
    MISSING,
    Accepted,
    IsMissing,
    IsNull,
    Rejected,
    WrongType,
)
from dotmac_core.text_field import (
    ForbiddenCharacter,
    IsEmpty,
    TextField,
    TooLong,
    TooShort,
)

# Least, or None if not said, and most.
LIMITS = tuple(product((None, 1, 2, 4), (1, 2, 4, 7)))
FORBIDDEN = ("\x00", "\n", "\x7f", "\u2028", "\u2029", "\ud800")
TEXTS = ["a", "ab", "abcd", "abcde", "abcdefgh", " a ", "a\u00e9"]
BLANK = ["", " ", "\t ", "\n", "\u2028"]
BAD_PLACES = [
    "a" * place + one + "a" * (length - place - 1)
    for one in FORBIDDEN
    for length in (2, 5, 9)
    for place in (0, length // 2, length - 1)
]
#: Two bad characters: only the first is told.
BAD_PLACES += ["ab\ncd\x00", "abcdefghi\n\n"]


def reckoned(text: str, least: int, most: int) -> object:
    if not text.strip():
        return (Rejected, several((IsEmpty,)))
    faults = []
    for place, one in enumerate(text):
        if one in FORBIDDEN:
            faults.append((ForbiddenCharacter, apart(place)))
            break
    if len(text) < least:
        faults.append((TooShort, apart(least), apart(len(text))))
    if len(text) > most:
        faults.append((TooLong, apart(most), apart(len(text))))
    if faults:
        return (Rejected, several(*faults))
    return (Accepted, apart(text))


def test_every_pair_of_limits_and_every_text() -> None:
    wrong = []
    for least_said, most in LIMITS:
        limits = {"max_length": most}
        if least_said is not None:
            limits["min_length"] = least_said
        least = 1 if least_said is None else least_said
        answer = said(TextField, **limits)
        if most < least:
            refusal = "DefinitionError: max_length: is below min_length"
            if gives(ne, answer, refusal):
                wrong.append((least_said, most, answer))
            continue
        if gives(ne, answer, "made"):
            wrong.append((least_said, most, answer))
            continue
        one = gives(TextField, **limits)
        if apart(one) != (TextField, apart(most), apart(least)):
            wrong.append((least, most, "what was made"))
        if read(one, "value_type") is not str:
            wrong.append((least, most, read(one, "value_type")))
        wrong += [
            (least, most, text)
            for text in [*TEXTS, *BLANK, *BAD_PLACES]
            if apart(gives(one.validate, text)) != reckoned(text, least, most)
        ]
        wrong += [
            (least, most, fault.__name__)
            for value, fault in ((MISSING, IsMissing), (None, IsNull))
            if apart(gives(one.validate, value)) != (Rejected, several((fault,)))
        ]
        for value in (1, b"a", True):
            answer = gives(one.validate, value)
            if apart(answer) != (Rejected, several((WrongType,))):
                wrong.append((least, most, value))
    assert not wrong, wrong[:3]


def test_every_limit_that_is_no_length() -> None:
    wrong = []
    for name in ("min_length", "max_length"):
        limits = {"max_length": 9, "min_length": 1}
        for bad, rule in (
            (0, "must be 1 or more"),
            (-1, "must be 1 or more"),
            (True, "must be a whole number"),
            (2.0, "must be a whole number"),
            ("2", "must be a whole number"),
        ):
            answer = said(TextField, **(limits | {name: bad}))
            if answer != f"DefinitionError: {name}: {rule}":
                wrong.append((name, bad, answer))
    assert not wrong, wrong


def test_limits_and_faults_told_apart_and_refused_again() -> None:
    wrong: list[object] = []
    told_apart(
        *gives(
            twice,
            partial(TextField, max_length=5, min_length=2),
            partial(TextField, max_length=6, min_length=2),
            partial(TextField, max_length=5, min_length=1),
        )
    )
    told_apart(
        *gives(
            twice,
            partial(TooShort, 1, 2),
            partial(TooShort, 2, 2),
            partial(TooShort, 1, 3),
        )
    )
    told_apart(
        *gives(
            twice,
            partial(TooLong, 1, 2),
            partial(TooLong, 2, 2),
            partial(TooLong, 1, 3),
        )
    )
    told_apart(
        *gives(twice, partial(ForbiddenCharacter, 1), partial(ForbiddenCharacter, 2))
    )
    told_apart(*gives(twice, IsEmpty, IsNull))
    again(
        "DefinitionError: max_length: is below min_length",
        partial(TextField, max_length=1, min_length=2),
        partial(TextField, max_length=2, min_length=1),
    )
    one = gives(TextField, max_length=2)
    for _ in range(3):
        answer = apart(gives(one.validate, "abc"))
        if answer != (Rejected, several((TooLong, apart(2), apart(3)))):
            wrong.append("refused again")
    assert not wrong, wrong


GOOD_LIMITS: dict[str, Any] = {"max_length": 3, "min_length": 1}


def test_a_length_of_nothing_is_said_and_refused() -> None:
    for setting in ("min_length", "max_length"):
        good = partial(TextField, **GOOD_LIMITS)
        words = f"DefinitionError: {setting}: must be 1 or more"
        again(words, partial(TextField, **(GOOD_LIMITS | {setting: 0})), good)
        words = f"DefinitionError: {setting}: must be a whole number"
        for bad in ("", False, (), Decimal(0), None, namesake(int)(1)):
            again(words, partial(TextField, **(GOOD_LIMITS | {setting: bad})), good)
    one = gives(TextField, max_length=3)
    for bad in (0, False, (), Decimal(0), namesake(str)("a")):
        claim_1_8 = apart(gives(one.validate, bad))
        assert claim_1_8 == (Rejected, several((WrongType,)))
