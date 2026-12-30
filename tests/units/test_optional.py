from datetime import date
from decimal import Decimal
from uuid import UUID

import pytest
from fixed import assert_fixed

from dotmac_core.boolean_field import BooleanField
from dotmac_core.date_field import DateField
from dotmac_core.decimal_field import DecimalField
from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
    IsNull,
    Rejected,
    WrongType,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.optional import Optional, WithDefault
from dotmac_core.text_field import IsEmpty, TextField, TooLong
from dotmac_core.uuid_field import UuidField

NAME = TextField(max_length=3)


class Broken:
    validate = "not a function"


@pytest.mark.parametrize("value", [None, MISSING])
def test_optional_accepts_that_there_is_no_value(value: object) -> None:
    assert Optional(NAME).validate(value) == Accepted(None)


@pytest.mark.parametrize(
    ("value", "outcome"),
    [
        ("abc", Accepted("abc")),
        ("", Rejected((IsEmpty(),))),
        ("abcd", Rejected((TooLong(maximum=3, actual=4),))),
        (0, Rejected((WrongType(),))),
        (False, Rejected((WrongType(),))),
    ],
)
def test_for_every_other_value_the_field_decides(
    value: object, outcome: object
) -> None:
    assert Optional(NAME).validate(value) == outcome
    assert WithDefault(NAME, default="x").validate(value) == outcome


@pytest.mark.parametrize(
    ("field", "default"),
    [
        (NAME, "abc"),
        (BooleanField(), True),
        (BooleanField(), False),
        (IntegerField(), 0),
        (DecimalField(max_digits=3, decimal_places=1), Decimal(0)),
        (DateField(), date(2026, 1, 1)),
        (UuidField(), UUID(int=0)),
        (Optional(NAME), "abc"),
        (Optional(NAME), None),
    ],
    ids=str,
)
def test_a_default_stands_in_for_a_missing_value(
    field: object, default: object
) -> None:
    assert WithDefault(field, default=default).validate(MISSING) == Accepted(default)


def test_a_default_does_not_replace_an_answer() -> None:
    assert WithDefault(NAME, default="x").validate(None) == Rejected((IsNull(),))
    assert WithDefault(Optional(NAME), default="x").validate(None) == Accepted(None)


ALREADY = "already answers a missing value"


@pytest.mark.parametrize("field", [Optional(NAME), WithDefault(NAME, default="x")])
def test_optional_goes_around_a_field_only(field: object) -> None:
    with pytest.raises(DefinitionError) as refused:
        Optional(field)
    assert str(refused.value) == f"field: {ALREADY}"


def test_only_one_default() -> None:
    with pytest.raises(DefinitionError) as refused:
        WithDefault(WithDefault(NAME, default="x"), default="y")
    assert str(refused.value) == f"field: {ALREADY}"


@pytest.mark.parametrize("field", [None, 5, "text", str, BooleanField, Broken()])
def test_something_that_is_no_field_is_refused(field: object) -> None:
    with pytest.raises(DefinitionError) as refused:
        Optional(field)
    assert str(refused.value) == "field: must be a field"
    with pytest.raises(DefinitionError) as refused:
        WithDefault(field, default="x")
    assert str(refused.value) == "field: must be a field"


@pytest.mark.parametrize(
    ("field", "default"),
    [
        (NAME, ""),
        (NAME, "abcd"),
        (NAME, 5),
        (NAME, None),
        (NAME, MISSING),
        (Optional(NAME), MISSING),
        (Optional(NAME), "abcd"),
        (BooleanField(), 1),
    ],
    ids=str,
)
def test_a_default_that_the_field_refuses_is_refused(
    field: object, default: object
) -> None:
    with pytest.raises(DefinitionError) as refused:
        WithDefault(field, default=default)
    assert str(refused.value) == "default: must be a value that the field accepts"


def test_a_default_is_always_said_and_named() -> None:
    with pytest.raises(TypeError):
        WithDefault(NAME)
    with pytest.raises(TypeError):
        WithDefault(NAME, "x")


def test_a_definition_cannot_be_changed_and_equal_ones_are_equal() -> None:
    assert_fixed(Optional(NAME))
    assert_fixed(WithDefault(NAME, default="x"))
    assert Optional(NAME) == Optional(TextField(max_length=3))
    assert WithDefault(NAME, default="x") != WithDefault(NAME, default="y")
