from decimal import Decimal, localcontext

import pytest
from fixed import assert_fixed

from dotmac_core.decimal_field import (
    DecimalField,
    NotFinite,
    TooManyPlaces,
    TooManyWholeDigits,
)
from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
    IsMissing,
    IsNull,
    Rejected,
    TooLarge,
    TooSmall,
    WrongType,
)


class Loud(Decimal):
    __slots__ = ()


def field() -> DecimalField:
    """Made inside each test, so that a fault fails a test and not the loading."""
    return DecimalField(
        required=True,
        max_digits=5,
        decimal_places=2,
        minimum=Decimal("-1.5"),
        maximum=Decimal(500),
    )


def plain() -> DecimalField:
    return DecimalField(required=True, max_digits=5, decimal_places=2)


@pytest.mark.parametrize(
    "written",
    [
        "0",
        "-0",
        "0.00",
        "0E+9",
        "0E-9",
        "1",
        "1.5",
        "1.500",
        "0.05",
        "0.01",
        "-1.5",
        "-1.50",
        "499.99",
        "500",
        "5E+2",
        "1E+1",
        "100",
        "10.10",
    ],
)
def test_a_number_that_fits_is_accepted_as_it_was_written(written: str) -> None:
    value = Decimal(written)
    outcome = field().validate(value)
    assert isinstance(outcome, Accepted)
    assert outcome.value is value


@pytest.mark.parametrize(
    ("value", "errors"),
    [
        (MISSING, (IsMissing(),)),
        (None, (IsNull(),)),
        (1, (WrongType(),)),
        (1.5, (WrongType(),)),
        ("1.5", (WrongType(),)),
        (True, (WrongType(),)),
        (Loud("1.5"), (WrongType(),)),
        (Decimal("NaN"), (NotFinite(),)),
        (Decimal("sNaN"), (NotFinite(),)),
        (Decimal("Infinity"), (NotFinite(),)),
        (Decimal("-Infinity"), (NotFinite(),)),
        (Decimal("1.005"), (TooManyPlaces(maximum=2, actual=3),)),
        (Decimal("1.0050"), (TooManyPlaces(maximum=2, actual=3),)),
        (Decimal("1E-9"), (TooManyPlaces(maximum=2, actual=9),)),
        (Decimal("-1.51"), (TooSmall(minimum=Decimal("-1.5")),)),
        (Decimal("500.01"), (TooLarge(maximum=Decimal(500)),)),
        (
            Decimal("1000.001"),
            (
                TooManyWholeDigits(maximum=3, actual=4),
                TooManyPlaces(maximum=2, actual=3),
                TooLarge(maximum=Decimal(500)),
            ),
        ),
        (
            Decimal("-1E+999999"),
            (
                TooManyWholeDigits(maximum=3, actual=1000000),
                TooSmall(minimum=Decimal("-1.5")),
            ),
        ),
    ],
    ids=str,
)
def test_other_values_are_refused_with_their_reasons(
    value: object, errors: tuple[object, ...]
) -> None:
    assert field().validate(value) == Rejected(errors)


@pytest.mark.parametrize("written", ["999.99", "-999.99", "999", "0.01"])
def test_without_limits_the_digits_decide(written: str) -> None:
    assert plain().validate(Decimal(written)) == Accepted(Decimal(written))


def test_the_whole_part_has_what_the_places_leave() -> None:
    outcome = plain().validate(Decimal("1000.1"))
    assert outcome == Rejected((TooManyWholeDigits(maximum=3, actual=4),))


def test_all_digits_may_stand_behind_the_point() -> None:
    share = DecimalField(required=True, max_digits=2, decimal_places=2)
    assert share.validate(Decimal("0.99")) == Accepted(Decimal("0.99"))
    assert share.validate(Decimal(1)) == Rejected(
        (TooManyWholeDigits(maximum=0, actual=1),)
    )


def test_the_precision_for_calculating_changes_nothing() -> None:
    exact = DecimalField(
        required=True, max_digits=40, decimal_places=2, maximum=Decimal("9" * 38)
    )
    with localcontext(prec=1):
        assert exact.validate(Decimal("9" * 38)) == Accepted(Decimal("9" * 38))
        assert exact.validate(Decimal("9" * 38 + ".01")) == Rejected(
            (TooLarge(maximum=Decimal("9" * 38)),)
        )


WHOLE = "must be a whole number"
DECIMAL = "must be a Decimal"
FIT = "must fit the digits of the field"
DIGITS = {"max_digits": 5, "decimal_places": 2}


@pytest.mark.parametrize(
    ("rules", "setting", "rule"),
    [
        ({"required": False}, "required", "must be True"),
        ({"max_digits": True}, "max_digits", WHOLE),
        ({"max_digits": "5"}, "max_digits", WHOLE),
        ({"max_digits": 0}, "max_digits", "must be 1 to 1000"),
        ({"max_digits": 1001}, "max_digits", "must be 1 to 1000"),
        ({"decimal_places": True}, "decimal_places", WHOLE),
        ({"decimal_places": 2.0}, "decimal_places", WHOLE),
        ({"decimal_places": -1}, "decimal_places", "must be 0 to max_digits"),
        ({"decimal_places": 6}, "decimal_places", "must be 0 to max_digits"),
        ({"minimum": 1}, "minimum", DECIMAL),
        ({"maximum": 1.5}, "maximum", DECIMAL),
        ({"maximum": Loud(1)}, "maximum", DECIMAL),
        ({"minimum": Decimal("NaN")}, "minimum", FIT),
        ({"maximum": Decimal("Infinity")}, "maximum", FIT),
        ({"minimum": Decimal(1000)}, "minimum", FIT),
        ({"maximum": Decimal("0.001")}, "maximum", FIT),
        (
            {"minimum": Decimal(2), "maximum": Decimal(1)},
            "maximum",
            "is below minimum",
        ),
    ],
    ids=str,
)
def test_a_wrong_definition_is_refused(
    rules: dict[str, object], setting: str, rule: str
) -> None:
    with pytest.raises(DefinitionError) as refused:
        DecimalField(**{"required": True, **DIGITS, **rules})
    assert refused.value.setting == setting
    assert str(refused.value) == f"{setting}: {rule}"


@pytest.mark.parametrize("left_out", ["required", "max_digits", "decimal_places"])
def test_nothing_needed_is_guessed(left_out: str) -> None:
    rules: dict[str, object] = {"required": True, **DIGITS}
    del rules[left_out]
    with pytest.raises(TypeError):
        DecimalField(**rules)


def test_settings_are_always_named() -> None:
    with pytest.raises(TypeError):
        DecimalField(True, 5, 2)  # noqa: FBT003


def test_the_ends_of_every_rule_are_allowed() -> None:
    one = Decimal(1)
    exact = DecimalField(
        required=True, max_digits=1, decimal_places=0, minimum=one, maximum=one
    )
    assert exact.validate(one) == Accepted(one)
    DecimalField(required=True, max_digits=1000, decimal_places=1000)


@pytest.mark.parametrize(
    "answer",
    [
        NotFinite(),
        TooManyWholeDigits(maximum=1, actual=2),
        TooManyPlaces(maximum=1, actual=2),
    ],
    ids=lambda one: type(one).__name__,
)
def test_an_answer_cannot_be_changed(answer: object) -> None:
    assert_fixed(answer)


def test_a_definition_cannot_be_changed_and_equal_ones_are_equal() -> None:
    assert_fixed(plain())
    assert DecimalField(required=True, max_digits=5, decimal_places=2) == plain()
    assert DecimalField(required=True, max_digits=5, decimal_places=1) != plain()
