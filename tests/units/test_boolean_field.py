import pytest
from fixed import assert_fixed

from dotmac_core.boolean_field import BooleanField
from dotmac_core.fields import (
    MISSING,
    Accepted,
    IsMissing,
    IsNull,
    Rejected,
    WrongType,
)


@pytest.mark.parametrize("value", [True, False])
def test_a_right_value_is_accepted_unchanged(value: object) -> None:
    outcome = BooleanField().validate(value)
    assert isinstance(outcome, Accepted)
    assert outcome.value is value


@pytest.mark.parametrize(
    ("value", "error"),
    [(MISSING, IsMissing()), (None, IsNull())]
    + [(value, WrongType()) for value in [1, 0, 1.0, "yes", "true", "", []]],
    ids=str,
)
def test_other_values_are_refused_with_their_reason(
    value: object, error: object
) -> None:
    assert BooleanField().validate(value) == Rejected((error,))


def test_settings_are_always_named() -> None:
    with pytest.raises(TypeError):
        BooleanField(True)  # noqa: FBT003


def test_a_definition_cannot_be_changed_and_equal_ones_are_equal() -> None:
    assert_fixed(BooleanField())
    assert BooleanField() == BooleanField()
