from enum import Enum
from uuid import UUID, SafeUUID, uuid4

import pytest
from fixed import assert_fixed

from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declared, field
from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
    IsMissing,
    IsNull,
    Rejected,
    WrongType,
)
from dotmac_core.record import record_from
from dotmac_core.schema import Record, Refused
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


class Number(int):
    """Compares as a number, and can hold more."""

    @property
    def uuid(self) -> UUID:
        return UUID(int=self)


class Kept(Record):
    key: Declared[UUID] = field(UuidField())


def test_a_uuid_with_a_list_on_it_does_not_enter_a_record() -> None:
    for loose in (UUID(int=0, is_safe=[]), Number(1).uuid):
        answer = record_from(Kept, {"key": loose})
        assert answer == Rejected((Refused("key", (WrongType(),)),))
    for safe in SafeUUID:
        key = UUID(int=0, is_safe=safe)
        assert isinstance(record_from(Kept, {"key": key}), Accepted)


def test_a_uuid_with_a_list_on_it_is_no_choice() -> None:
    loose = Enum("Loose", {"KEY": UUID(int=0, is_safe=[])})
    with pytest.raises(DefinitionError):
        ChoiceField(choices=loose)


@pytest.mark.parametrize("inside", [1.5, True, Number(1)], ids=repr)
def test_a_uuid_is_made_of_a_whole_number(inside: object) -> None:
    """Python makes one of ``1.5`` too, and can't show it."""
    assert UuidField().validate(UUID(int=inside)) == Rejected((WrongType(),))
