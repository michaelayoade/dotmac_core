"""Every small decimal field: limits below, at and above zero, and faults together.

The digits are counted here from the number written out in full.
"""

from decimal import Decimal
from fractions import Fraction
from functools import partial
from itertools import product
from typing import Any

from apart import apart, gives, namesake, said, several, twice
from fixed import again, read, told_apart
from fixed import gives as once

from dotmac_core.decimal_field import (
    DecimalField,
    NotFinite,
    TooManyPlaces,
    TooManyWholeDigits,
)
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

DIGITS, PLACES = 4, 2
LIMITS = (None, "-1.5", "0", "0.00", "1.50", "99.99", "-99.99")
VALUES = [
    "-100.005",
    "-100.00005",
    "0.00001",
    "-100",
    "-99.99",
    "-2",
    "-1.51",
    "-1.50",
    "-1.500",
    "-1.49",
    "-0.001",
    "-0",
    "0",
    "0.00",
    "0E+10",
    "0.001",
    "1.49",
    "1.5",
    "1.50",
    "1.51",
    "2",
    "99.99",
    "99.999",
    "100",
    "100.005",
    "1E+3",
    "1234.567",
    "NaN",
    "sNaN",
    "Infinity",
    "-Infinity",
]  # read as one list


def digits(number: Decimal) -> tuple[int, int]:
    """Give the digits before the point and after it, ending zeros left out."""
    before, _, after = f"{abs(number):f}".partition(".")
    return len(before.lstrip("0")), len(after.rstrip("0"))


def reckoned(text: str, low: str | None, high: str | None) -> object:
    number = Decimal(text)
    faults: list[object] = []
    if not number.is_finite():
        faults.append((NotFinite,))
    else:
        whole, places = digits(number)
        most = DIGITS - PLACES
        if whole > most:
            faults.append((TooManyWholeDigits, apart(most), apart(whole)))
        if places > PLACES:
            faults.append((TooManyPlaces, apart(PLACES), apart(places)))
        exact = Fraction(text)
        if low is not None and exact < Fraction(low):
            faults.append((TooSmall, apart(Decimal(low))))
        elif high is not None and exact > Fraction(high):
            faults.append((TooLarge, apart(Decimal(high))))
    if faults:
        return (Rejected, several(*faults))
    return (Accepted, apart(number))


def test_every_pair_of_limits_and_every_value() -> None:  # noqa: C901  # one world
    wrong = []
    for low, high in product(LIMITS, LIMITS):
        limits: dict[str, object] = {"max_digits": DIGITS, "decimal_places": PLACES}
        if low is not None:
            limits["minimum"] = Decimal(low)
        if high is not None:
            limits["maximum"] = Decimal(high)
        answer = said(DecimalField, **limits)
        if low is not None and high is not None and Fraction(high) < Fraction(low):
            if answer != "DefinitionError: maximum: is below minimum":
                wrong.append((low, high, answer))
            continue
        if answer != "made":
            wrong.append((low, high, answer))
            continue
        one = once(DecimalField, **limits)
        made = [DIGITS, PLACES, limits.get("minimum"), limits.get("maximum")]
        if apart(one) != (DecimalField, *(apart(part) for part in made)):
            wrong.append((low, high, "what was made"))
        if read(one, "value_type") is not Decimal:
            wrong.append((low, high, read(one, "value_type")))
        for text in VALUES:
            value = Decimal(text)
            if apart(once(one.validate, value)) != reckoned(text, low, high):
                wrong.append((low, high, text))
        for value, fault in (
            (MISSING, IsMissing),
            (None, IsNull),
            (1, WrongType),
            (1.5, WrongType),
            ("1", WrongType),
        ):
            if apart(once(one.validate, value)) != (Rejected, several((fault,))):
                wrong.append((low, high, value))
    assert not wrong, wrong[:3]


def test_every_wrong_definition() -> None:
    good = {"max_digits": DIGITS, "decimal_places": PLACES}
    fits = "must fit the digits of the field"
    cases = [
        ({"max_digits": bad}, "max_digits", "must be 1 to 1000")
        for bad in (0, -1, 1001)
    ]
    cases += [
        ({name: bad}, name, "must be a whole number")
        for name, bad in product(("max_digits", "decimal_places"), (True, "2", 2.0))
    ]
    cases += [
        ({"decimal_places": bad}, "decimal_places", "must be 0 to max_digits")
        for bad in (-1, DIGITS + 1)
    ]
    for name in ("minimum", "maximum"):
        cases += [({name: bad}, name, "must be a Decimal") for bad in (1, 1.5, "1")]
        cases += [
            ({name: Decimal(bad)}, name, fits)
            for bad in ("100", "-100", "0.001", "-0.001", "NaN", "Infinity")
        ]
    wrong = []
    for change, name, rule in cases:
        answer = said(DecimalField, **(good | change))
        if answer != f"DefinitionError: {name}: {rule}":
            wrong.append((change, answer))
    assert not wrong, wrong[:3]


def test_limits_and_faults_told_apart_and_refused_again() -> None:
    low, high = Decimal(1), Decimal(2)
    base = {"max_digits": 4, "decimal_places": 2, "minimum": low, "maximum": high}
    told_apart(
        *gives(
            twice,
            partial(DecimalField, **base),
            partial(DecimalField, **(base | {"max_digits": 5})),
            partial(DecimalField, **(base | {"decimal_places": 1})),
            partial(DecimalField, **(base | {"minimum": None})),
            partial(DecimalField, **(base | {"maximum": None})),
        )
    )
    for fault in (TooManyWholeDigits, TooManyPlaces):
        told_apart(
            *gives(
                twice, partial(fault, 1, 2), partial(fault, 2, 2), partial(fault, 1, 3)
            )
        )
    told_apart(*gives(twice, NotFinite, IsNull))
    again(
        "DefinitionError: maximum: is below minimum",
        partial(DecimalField, **(base | {"minimum": high, "maximum": low})),
        partial(DecimalField, **base),
    )


GOOD_LIMITS: dict[str, Any] = {"max_digits": 4, "decimal_places": 2}


def test_zero_is_a_limit_and_a_value() -> None:
    zero, one = Decimal(0), Decimal(1)
    above = gives(DecimalField, **GOOD_LIMITS, minimum=zero)
    below = gives(DecimalField, **GOOD_LIMITS, maximum=zero)
    claim = apart(gives(above.validate, -one))
    assert claim == (
        Rejected,
        several((TooSmall, apart(zero))),
    )
    claim_2 = apart(gives(below.validate, one))
    assert claim_2 == (
        Rejected,
        several((TooLarge, apart(zero))),
    )
    claim_3 = apart(gives(above.validate, zero))
    assert claim_3 == (Accepted, apart(zero))
    words = "DefinitionError: maximum: is below minimum"
    good = partial(DecimalField, **GOOD_LIMITS, minimum=zero, maximum=zero)
    again(words, partial(DecimalField, **GOOD_LIMITS, minimum=zero, maximum=-one), good)
    again(words, partial(DecimalField, **GOOD_LIMITS, minimum=one, maximum=zero), good)
    for bad in (0, "", False, (), None, namesake(Decimal)("0")):
        claim_1_8 = apart(gives(above.validate, bad))[0]
        assert claim_1_8 is Rejected
    for setting in ("minimum", "maximum"):
        words = f"DefinitionError: {setting}: must be a Decimal"
        for bad in (0, "", False, (), namesake(Decimal)("1")):
            again(words, partial(DecimalField, **GOOD_LIMITS, **{setting: bad}), good)
