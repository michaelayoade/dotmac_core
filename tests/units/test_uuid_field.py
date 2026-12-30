from uuid import UUID, uuid4

import pytest
from fixed import assert_fixed

from dotmac_core.fields import (
    MISSING,
    Accepted,
    IsMissing,
    IsNull,
    Rejected,
    WrongType,
)
from dotmac_core.uuid_field import UuidField

KEY = UUID("12345678-1234-4678-9234-567812345678")


class Loud(UUID):
    __slots__ = ()


@pytest.mark.parametrize("value", [KEY, uuid4(), UUID(int=0), UUID(int=2**128 - 1)])
def test_a_right_value_is_accepted_unchanged(value: object) -> None:
    outcome = UuidField().validate(value)
    assert isinstance(outcome, Accepted)
    assert outcome.value is value


@pytest.mark.parametrize(
    ("value", "error"),
    [(MISSING, IsMissing()), (None, IsNull())]
    + [
        (value, WrongType())
        for value in [str(KEY), KEY.int, KEY.bytes, "", Loud(int=1)]
    ],
    ids=str,
)
def test_other_values_are_refused_with_their_reason(
    value: object, error: object
) -> None:
    assert UuidField().validate(value) == Rejected((error,))


def test_settings_are_always_named() -> None:
    with pytest.raises(TypeError):
        UuidField(KEY)


def test_a_definition_cannot_be_changed_and_equal_ones_are_equal() -> None:
    assert_fixed(UuidField())
    assert UuidField() == UuidField()
