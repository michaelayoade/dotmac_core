from functools import cache
from operator import eq, ne
from typing import override

import pytest
from fixed import assert_fixed, gives, read, refuses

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


@cache
def the_name() -> object:
    return TextField(max_length=3)


@pytest.mark.parametrize(
    ("value", "outcome"),
    [
        (None, lambda: gives(Accepted, None)),
        (MISSING, lambda: gives(Rejected, (gives(IsMissing),))),
        ("abc", lambda: gives(Accepted, "abc")),
        ("", lambda: gives(Rejected, (gives(IsEmpty),))),
        ("abcd", lambda: gives(Rejected, (gives(TooLong, maximum=3, actual=4),))),
        (0, lambda: gives(Rejected, (gives(WrongType),))),
        (False, lambda: gives(Rejected, (gives(WrongType),))),
    ],
    ids=[
        "None-outcome0",
        "Missing.MISSING-outcome1",
        "abc-outcome2",
        "-outcome3",
        "abcd-outcome4",
        "0-outcome5",
        "False-outcome6",
    ],
)
def test_null_is_an_answer_and_the_field_decides_the_rest(
    value: object, outcome: object
) -> None:
    outcome = gives(outcome)
    NAME = gives(the_name)  # noqa: N806
    claim = gives(eq, gives(gives(Nullable, NAME).validate, value), outcome)
    assert claim


class Disguised:
    __class__ = TextField


class Alike:
    @override
    def validate(self, value: object) -> object:
        return value


@pytest.mark.parametrize(
    "field", [None, 5, "text", str, BooleanField, Alike(), Disguised()]
)
def test_something_that_is_no_field_is_refused(field: object) -> None:
    refused = refuses(DefinitionError, Nullable, field)
    assert str(refused) == "field: must be a field"


class Under(Nullable):
    """Python doesn't stop it; both type checkers do."""


@pytest.mark.parametrize("around", [Nullable, Under])
def test_null_is_allowed_once(around: type) -> None:
    NAME = gives(the_name)  # noqa: N806
    wrapped = around(NAME)
    refused = refuses(DefinitionError, Nullable, wrapped)
    assert str(refused) == "field: already accepts null"


def test_it_can_be_looked_into() -> None:
    NAME = gives(the_name)  # noqa: N806
    claim = read(gives(Nullable, NAME), "value_type")
    assert claim is str
    claim_2 = read(gives(Nullable, NAME), "basic")
    assert claim_2 is NAME
    claim_3 = read(NAME, "basic")
    assert claim_3 is NAME


def test_a_definition_cannot_be_changed_and_equal_ones_are_equal() -> None:
    NAME = gives(the_name)  # noqa: N806
    assert_fixed(gives(Nullable, NAME))
    claim = gives(
        eq, gives(Nullable, NAME), gives(Nullable, gives(TextField, max_length=3))
    )
    assert claim
    claim_2 = gives(
        ne, gives(Nullable, NAME), gives(Nullable, gives(TextField, max_length=4))
    )
    assert claim_2
