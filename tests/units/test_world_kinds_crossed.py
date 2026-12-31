"""Kinds, codes and settings, each asked with what may come in (DEC-026).

The expected answers follow the K05.1c paper, lines 18 to 33.
"""

from datetime import UTC, date, datetime
from functools import partial
from weakref import proxy

import pytest
from apart import apart, gives, said, several
from fixed import namesake
from lets_in import (
    FIELD_NAMES,
    HOW_MANY,
    IDS,
    KEYS,
    KINDS,
    LIKE_KEYS,
    VALUES,
    BuiltOnPair,
    Pair,
    TwoFaults,
    states,
)

from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declared, field
from dotmac_core.fields import (
    Accepted,
    IsNull,
    Rejected,
    TooLarge,
    TooSmall,
    WrongType,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.kinds import (
    BUILT_IN,
    Kinds,
    KindWithSettings,
    ReadyKind,
    UnknownKind,
    WrongSetting,
)
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record, Refused, UnknownField
from dotmac_core.text_field import TextField


class Most(Record):
    most: Declared[int] = field(IntegerField(minimum=1), default=3)


def text_of(said_: Most) -> TextField:
    return TextField(max_length=said_.most)


ONE_TEXT = TextField(max_length=3)


def both_ways(code: object) -> tuple[partial[object], partial[object]]:
    return (
        partial(ReadyKind, code, ONE_TEXT),
        partial(KindWithSettings, code, Most, text_of),
    )


@pytest.mark.parametrize("name", KINDS)
def test_every_kind_ready_for_use(name: str) -> None:
    make, good, _ = KINDS[name]
    ready = make()
    kinds = gives(Kinds, (ReadyKind("map.x", ready),))
    answer = gives(kinds.build, "map.x", {})
    assert type(answer) is Accepted
    assert answer.value is ready
    answer = gives(kinds.build, "map.x", {}, null=True)
    assert type(answer) is Accepted
    assert type(answer.value) is Nullable
    assert apart(gives(answer.value.validate, None)) == (Accepted, apart(None))
    assert apart(gives(answer.value.validate, good)) == (Accepted, apart(good))
    given = dict.fromkeys(FIELD_NAMES, 1)
    wrong = several(*((UnknownField, apart(one)) for one in FIELD_NAMES))
    assert apart(gives(kinds.build, "map.x", given)) == (Rejected, wrong)


@pytest.mark.parametrize("name", states())
def test_a_choice_is_offered_ready(name: str) -> None:
    ready = ChoiceField(choices=type(states()[name][0]))
    kinds = gives(Kinds, (ReadyKind("map.state", ready),))
    answer = gives(kinds.build, "map.state", {})
    assert type(answer) is Accepted
    assert answer.value is ready


@pytest.mark.parametrize("name", VALUES)
def test_every_value_wherever_data_says_something(name: str) -> None:
    value = VALUES[name]
    kinds = gives(Kinds, (KindWithSettings("map.text", Most, text_of),))
    answer = gives(kinds.build, "map.text", {"most": value})
    if name == "one":
        assert apart(answer) == (Accepted, (TextField, apart(1), apart(1)))
    else:
        errors = {"zero": (TooSmall, apart(1)), "null": (IsNull,)}
        fault = (Refused, apart("most"), several(errors.get(name, (WrongType,))))
        assert apart(answer) == (Rejected, several(fault))
    answer = gives(kinds.build, "map.text", {}, null=value)
    if type(value) is bool:
        assert type(answer) is Accepted
        assert type(answer.value) is (Nullable if value else TextField)
    else:
        assert type(answer) is Rejected
        assert [type(one) for one in answer.errors] == [WrongSetting]
    answer = gives(kinds.build, "map.text", value)
    assert type(answer) is Rejected
    assert [type(one) for one in answer.errors] == [WrongSetting]
    answer = gives(kinds.build, value, {})
    assert type(answer) is Rejected
    assert [type(one) for one in answer.errors] == [UnknownKind]
    if type(value) is str:
        assert apart(answer.errors[0]) == (UnknownKind, apart(value))


@pytest.mark.parametrize("name", VALUES)
def test_no_value_of_these_is_a_code(name: str) -> None:
    # "None" and "" are text, but no name with a source.
    for make in both_ways(VALUES[name]):

        def kinds(made: partial[object] = make) -> object:
            return Kinds((made(),))

        answer = said(kinds)
        assert answer.startswith("DefinitionError: "), answer


@pytest.mark.parametrize("code", FIELD_NAMES)
def test_a_code_without_a_source_is_our_own(code: str) -> None:
    for make in both_ways(code):
        answer = said(Kinds, (gives(make),))
        rule = "only our own kinds have a code without a source"
        assert answer == f"DefinitionError: {code}: {rule}", answer


@pytest.mark.parametrize("size", HOW_MANY)
def test_none_one_two_and_three_kinds(size: int) -> None:
    for codes in (KEYS[:size], LIKE_KEYS[:size]):
        kinds = gives(Kinds, tuple(ReadyKind(one, ONE_TEXT) for one in codes))
        assert apart(kinds.codes) == several(*(apart(one) for one in codes))
        for one in codes:
            assert type(gives(kinds.build, one, {})) is Accepted
        for one in (*KEYS, *LIKE_KEYS):
            if one not in codes:
                answer = gives(kinds.build, one, {})
                assert apart(answer) == (Rejected, several((UnknownKind, apart(one))))


@pytest.mark.parametrize("code", [*KEYS, *LIKE_KEYS])
def test_a_code_twice_wherever_it_stands(code: str) -> None:
    other = ReadyKind("else.where", ONE_TEXT)
    for first, second in (both_ways(code), both_ways(code)[::-1]):
        one, two = gives(first), gives(second)
        for given in ((one, two), (one, other, two), (other, one, one)):
            answer = said(Kinds, given)
            assert answer == f"DefinitionError: {code}: must be there once", answer


def test_our_own_beside_every_code_from_outside() -> None:
    outside = tuple(ReadyKind(one, ONE_TEXT) for one in LIKE_KEYS)
    kinds = gives(Kinds, (*BUILT_IN, *outside))
    for one in IDS.values():
        answer = gives(kinds.build, "uuid", {})
        assert type(answer) is Accepted
        assert apart(gives(answer.value.validate, one)) == (Accepted, apart(one))


class PlainOutside(Record):
    a: Declared[tuple[int, int]] = field(Pair())


class DefaultOutside(Record):
    a: Declared[str] = field(TwoFaults(), default="x")


class NullableOutside(Record):
    a: Declared[str | None] = field(Nullable(TwoFaults()), default=None)


class BuiltOutside(Record):
    most: Declared[int] = field(IntegerField(), default=1)
    a: Declared[tuple[int, int] | None] = field(Nullable(BuiltOnPair()))


@pytest.mark.parametrize(
    "settings", [PlainOutside, DefaultOutside, NullableOutside, BuiltOutside]
)
def test_a_setting_of_a_kind_from_outside(settings: type[Record]) -> None:
    answer = said(KindWithSettings, "map.x", settings, text_of)
    assert answer == "DefinitionError: a: a setting must be of one of our own kinds"


DAYS = {
    "date": tuple(date(2026, 1, day) for day in (1, 2, 3, 4)),
    "datetime": tuple(datetime(2026, 1, day, tzinfo=UTC) for day in (1, 2, 3, 4)),
}


@pytest.mark.parametrize("code", DAYS)
def test_both_limits_of_our_own_reach_the_field(code: str) -> None:
    before, low, high, after = DAYS[code]
    limits = {"minimum": low, "maximum": high}
    answer = gives(gives(Kinds, BUILT_IN).build, code, limits)
    assert type(answer) is Accepted
    judge = answer.value.validate
    for day in (low, high):
        assert apart(gives(judge, day)) == (Accepted, apart(day))
    too_early = several((TooSmall, apart(low)))
    assert apart(gives(judge, before)) == (Rejected, too_early)
    too_late = several((TooLarge, apart(high)))
    assert apart(gives(judge, after)) == (Rejected, too_late)


class Gone:
    """Something that a weak reference loses at once."""


def test_what_is_no_kind_in_a_set() -> None:
    for other in (proxy(Gone()), namesake(ReadyKind), namesake(KindWithSettings)):
        answer = said(Kinds, (other,))
        assert answer == "DefinitionError: kinds: must be a tuple of kinds", answer
