import pytest
from fixed import assert_fixed

from dotmac_core.boolean_field import BooleanField
from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
    IsMissing,
    Rejected,
    WrongType,
)
from dotmac_core.nullable import Nullable
from dotmac_core.text_field import IsEmpty, TextField, TooLong

NAME = TextField(max_length=3)


@pytest.mark.parametrize(
    ("value", "outcome"),
    [
        (None, Accepted(None)),
        (MISSING, Rejected((IsMissing(),))),
        ("abc", Accepted("abc")),
        ("", Rejected((IsEmpty(),))),
        ("abcd", Rejected((TooLong(maximum=3, actual=4),))),
        (0, Rejected((WrongType(),))),
        (False, Rejected((WrongType(),))),
    ],
)
def test_null_is_an_answer_and_the_field_decides_the_rest(
    value: object, outcome: object
) -> None:
    assert Nullable(NAME).validate(value) == outcome


class Disguised:
    __class__ = TextField


class Alike:
    def validate(self, value: object) -> object:
        return value


@pytest.mark.parametrize(
    "field", [None, 5, "text", str, BooleanField, Alike(), Disguised()]
)
def test_something_that_is_no_field_is_refused(field: object) -> None:
    with pytest.raises(DefinitionError) as refused:
        Nullable(field)
    assert str(refused.value) == "field: must be a field"


class Under(Nullable):
    """Python doesn't stop it; both type checkers do."""


@pytest.mark.parametrize("around", [Nullable, Under])
def test_null_is_allowed_once(around: type) -> None:
    wrapped = around(NAME)
    with pytest.raises(DefinitionError) as refused:
        Nullable(wrapped)
    assert str(refused.value) == "field: already accepts null"


def test_it_can_be_looked_into() -> None:
    assert Nullable(NAME).value_type is str
    assert Nullable(NAME).basic is NAME
    assert NAME.basic is NAME


def test_a_definition_cannot_be_changed_and_equal_ones_are_equal() -> None:
    assert_fixed(Nullable(NAME))
    assert Nullable(NAME) == Nullable(TextField(max_length=3))
    assert Nullable(NAME) != Nullable(TextField(max_length=4))
