"""Every small integer field: each limit absent, below, at and above zero."""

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
    TooLarge,
    TooSmall,
    WrongType,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.schema import Member

#: The ends of a signed number of 64 bits, as the paper writes them.
LOWEST, HIGHEST = -9223372036854775808, 9223372036854775807
LIMITS = (None, LOWEST, -3, 0, 3, HIGHEST)
VALUES = (LOWEST, -4, -3, -2, -1, 0, 1, 2, 3, 4, HIGHEST)
ABSENT = ((MISSING, IsMissing), (None, IsNull))
FOREIGN = (True, False, 0.0, 3.0, "0")


def test_every_pair_of_limits_and_every_value() -> None:  # noqa: C901, PLR0912  # one world
    wrong = []
    fields = []
    for low, high in product(LIMITS, LIMITS):
        limits = {}
        if low is not None:
            limits["minimum"] = low
        if high is not None:
            limits["maximum"] = high
        least = LOWEST if low is None else low
        most = HIGHEST if high is None else high
        answer = said(IntegerField, **limits)
        if most < least:
            if gives(ne, answer, "DefinitionError: maximum: is below minimum"):
                wrong.append((low, high, answer))
            continue
        if gives(ne, answer, "made"):
            wrong.append((low, high, answer))
            continue
        one = gives(IntegerField, **limits)
        if apart(one) != (IntegerField, apart(least), apart(most)):
            wrong.append((low, high, "what was made"))
        if read(one, "value_type") is not int:
            wrong.append((low, high, read(one, "value_type")))
        fields.append((least, most, one))
    for (least, most, one), value in product(fields + fields[::-1], VALUES):
        if value < least:
            expected = (Rejected, several((TooSmall, apart(least))))
        elif value > most:
            expected = (Rejected, several((TooLarge, apart(most))))
        else:
            expected = (Accepted, apart(value))
        if apart(gives(one.validate, value)) != expected:
            wrong.append((least, most, value))
    for least, most, one in fields:
        for value, fault in ABSENT:
            if apart(gives(one.validate, value)) != (Rejected, several((fault,))):
                wrong.append((least, most, fault.__name__))
        for value in FOREIGN:
            answer = gives(one.validate, value)
            if apart(answer) != (Rejected, several((WrongType,))):
                wrong.append((least, most, value))
    assert not wrong, wrong[:3]


def test_every_limit_that_is_no_whole_number_or_too_large() -> None:
    wrong = []
    for name in ("minimum", "maximum"):
        for bad in (True, 2.0, "2", None):
            answer = said(IntegerField, **{name: bad})
            if answer != f"DefinitionError: {name}: must be a whole number":
                wrong.append((name, bad, answer))
        for bad in (LOWEST - 1, HIGHEST + 1):
            answer = said(IntegerField, **{name: bad})
            if answer != f"DefinitionError: {name}: must fit in 64 bits":
                wrong.append((name, bad, answer))
    assert not wrong, wrong


def test_limits_and_faults_told_apart_and_refused_again() -> None:
    wrong: list[object] = []
    told_apart(
        *gives(
            twice,
            partial(IntegerField, minimum=1, maximum=5),
            partial(IntegerField, minimum=2, maximum=5),
            partial(IntegerField, minimum=1, maximum=6),
        )
    )
    again(
        "DefinitionError: maximum: is below minimum",
        partial(IntegerField, minimum=3, maximum=2),
        partial(IntegerField, minimum=2, maximum=3),
    )
    again(
        "DefinitionError: minimum: must be a whole number",
        partial(IntegerField, minimum=True),
        partial(IntegerField, minimum=1),
    )
    one = gives(IntegerField, maximum=3)
    refused = (Rejected, several((TooLarge, apart(3))))
    wrong += [
        "refused again" for _ in range(3) if apart(gives(one.validate, 4)) != refused
    ]
    assert not wrong, wrong


GOOD_LIMITS: dict[str, Any] = {"minimum": -5, "maximum": 5}
NOT_WHOLE = ("", False, (), Decimal(0), None, namesake(int)(1))


def test_zero_is_a_limit_and_a_value() -> None:
    for minimum, maximum, value, answer in (
        (0, 5, -1, (Rejected, several((TooSmall, apart(0))))),
        (-5, 0, 1, (Rejected, several((TooLarge, apart(0))))),
        (0, 0, 0, (Accepted, apart(0))),
    ):
        one = gives(IntegerField, minimum=minimum, maximum=maximum)
        claim_1_8 = apart(gives(one.validate, value))
        assert claim_1_8 == answer
    words = "DefinitionError: maximum: is below minimum"
    good = partial(IntegerField, minimum=0, maximum=0)
    again(words, partial(IntegerField, minimum=0, maximum=-1), good)
    again(words, partial(IntegerField, minimum=1, maximum=0), good)
    one = gives(IntegerField)
    for bad in ("", False, (), Decimal(0), namesake(int)(0)):
        claim_1_8 = apart(gives(one.validate, bad))
        assert claim_1_8 == (Rejected, several((WrongType,)))


def test_a_limit_of_nothing_or_of_another_class_is_said_and_refused() -> None:
    for setting in ("minimum", "maximum"):
        words = f"DefinitionError: {setting}: must be a whole number"
        for bad in NOT_WHOLE:
            again(
                words,
                partial(IntegerField, **(GOOD_LIMITS | {setting: bad})),
                partial(IntegerField, **GOOD_LIMITS),
            )


def test_a_default_of_zero_is_judged_as_said() -> None:
    member = gives(Member, "a", gives(IntegerField), default=0)
    claim = apart(gives(member.validate, MISSING))
    assert claim == (Accepted, apart(0))
