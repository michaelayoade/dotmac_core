from uuid import UUID, uuid4

import pytest
from fixed import assert_fixed

from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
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
    outcome = UuidField(required=True).validate(value)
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
    assert UuidField(required=True).validate(value) == Rejected((error,))


@pytest.mark.parametrize("required", [False, 1, None])
def test_a_field_that_is_not_required_is_refused(required: object) -> None:
    with pytest.raises(DefinitionError, match=r"^required: must be True$"):
        UuidField(required=required)


def test_required_is_always_said_and_named() -> None:
    with pytest.raises(TypeError):
        UuidField()
    with pytest.raises(TypeError):
        UuidField(True)  # noqa: FBT003


def test_a_definition_cannot_be_changed_and_equal_ones_are_equal() -> None:
    assert_fixed(UuidField(required=True))
    assert UuidField(required=True) == UuidField(required=True)
