"""Every small integer field: each limit absent, below, at and above zero."""

from functools import partial
from itertools import product

from apart import alike, apart, refused_each_time, several
from fixed import gives, said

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
            if answer != "DefinitionError: maximum: is below minimum":
                wrong.append((low, high, answer))
            continue
        if answer != "made":
            wrong.append((low, high, answer))
            continue
        one = gives(IntegerField, **limits)
        if apart(one) != (IntegerField, apart(least), apart(most)):
            wrong.append((low, high, "what was made"))
        if one.value_type is not int:
            wrong.append((low, high, one.value_type))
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
    wrong = alike(
        partial(IntegerField, minimum=1, maximum=5),
        partial(IntegerField, minimum=2, maximum=5),
        partial(IntegerField, minimum=1, maximum=6),
    )
    wrong += refused_each_time(
        "DefinitionError: maximum: is below minimum",
        partial(IntegerField, minimum=3, maximum=2),
        partial(IntegerField, minimum=2, maximum=3),
    )
    wrong += refused_each_time(
        "DefinitionError: minimum: must be a whole number",
        partial(IntegerField, minimum=True),
        partial(IntegerField, minimum=1),
    )
    one = IntegerField(maximum=3)
    for _ in range(3):
        if apart(gives(one.validate, 4)) != (Rejected, several((TooLarge, apart(3)))):
            wrong.append("refused again")
    assert not wrong, wrong
