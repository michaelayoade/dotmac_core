from enum import Enum
from operator import eq
from uuid import UUID, SafeUUID, uuid4

import pytest
from fixed import assert_fixed, gives, refuses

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
from dotmac_core.schema import Record
from dotmac_core.uuid_field import UuidField

KEY = UUID("12345678-1234-4678-9234-567812345678")


class Loud(UUID):
    __slots__ = ()


@pytest.mark.parametrize("value", [KEY, uuid4(), UUID(int=0), UUID(int=2**128 - 1)])
def test_a_right_value_is_accepted_unchanged(value: object) -> None:
    outcome = gives(gives(UuidField).validate, value)
    assert type(outcome) is Accepted
    assert outcome.value is value


@pytest.mark.parametrize(
    ("value", "error"),
    [(MISSING, IsMissing), (None, IsNull)]
    + [(value, WrongType) for value in [str(KEY), KEY.int, KEY.bytes, "", Loud(int=1)]],
    ids=str,
)
def test_other_values_are_refused_with_their_reason(
    value: object, error: type[object]
) -> None:
    outcome = gives(gives(UuidField).validate, value)
    assert type(outcome) is Rejected
    told = [type(one) for one in outcome.errors]
    assert told == [error]


def test_settings_are_always_named() -> None:
    refuses(TypeError, UuidField, KEY)


def test_a_definition_cannot_be_changed_and_equal_ones_are_equal() -> None:
    assert_fixed(gives(UuidField))
    alike = gives(eq, gives(UuidField), gives(UuidField))
    assert alike


class Number(int):
    """Compares as a number, and can hold more."""

    @property
    def uuid(self) -> UUID:
        return UUID(int=self)


def kept_class() -> type[Record]:
    class Kept(Record):
        key: Declared[UUID] = field(UuidField())

    return Kept


def test_a_uuid_with_a_list_on_it_does_not_enter_a_record() -> None:
    kept = gives(kept_class)
    for loose in (UUID(int=0, is_safe=[]), Number(1).uuid):
        answer = gives(record_from, kept, {"key": loose})
        assert type(answer) is Rejected
        told = [(one.name, [type(x) for x in one.errors]) for one in answer.errors]
        assert told == [("key", [WrongType])]
    for safe in SafeUUID:
        key = UUID(int=0, is_safe=safe)
        answer = gives(record_from, kept, {"key": key})
        assert type(answer) is Accepted


def test_a_uuid_with_a_list_on_it_is_no_choice() -> None:
    loose = Enum("Loose", {"KEY": UUID(int=0, is_safe=[])})
    refuses(DefinitionError, ChoiceField, choices=loose)


@pytest.mark.parametrize("inside", [1.5, True, Number(1)], ids=repr)
def test_a_uuid_is_made_of_a_whole_number(inside: object) -> None:
    """Python makes one of ``1.5`` too, and can't show it."""
    outcome = gives(gives(UuidField).validate, UUID(int=inside))
    assert type(outcome) is Rejected
    told = [type(one) for one in outcome.errors]
    assert told == [WrongType]
