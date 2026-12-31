"""Kinds, codes and settings, each asked with what may come in (DEC-026).

The expected answers follow the K05.1c paper, lines 18 to 33.
"""

from datetime import UTC, date, datetime
from functools import cache, partial
from operator import getitem
from weakref import proxy

import pytest
from apart import apart, gives, said, several
from fixed import namesake, read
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
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record, Refused, UnknownField
from dotmac_core.snapshot import Ref
from dotmac_core.text_field import TextField


@cache
def most_record() -> type[Record]:
    class Most(Record):
        most: Declared[int] = field(gives(IntegerField, minimum=1), default=3)

    return Most


def text_of(said_: Record) -> TextField:
    return TextField(max_length=said_.most)


@cache
def one_text() -> TextField:
    return gives(TextField, max_length=3)


def both_ways(code: object) -> tuple[partial[object], partial[object]]:
    return (
        partial(ReadyKind, code, one_text()),
        partial(KindWithSettings, code, gives(most_record), text_of),
    )


@pytest.mark.parametrize("name", KINDS)
def test_every_kind_ready_for_use(name: str) -> None:
    make, good, _ = KINDS[name]
    ready = make()
    kinds = gives(Kinds, (gives(ReadyKind, "map.x", ready),))
    answer = gives(kinds.build, "map.x", {})
    assert type(answer) is Accepted
    assert answer.value is ready
    answer = gives(kinds.build, "map.x", {}, null=True)
    assert type(answer) is Accepted
    assert type(answer.value) is Nullable
    claim = apart(gives(answer.value.validate, None))
    assert claim == (Accepted, apart(None))
    claim_2 = apart(gives(answer.value.validate, good))
    assert claim_2 == (Accepted, apart(good))
    given = dict.fromkeys(FIELD_NAMES, 1)
    wrong = several(*((UnknownField, apart(one)) for one in FIELD_NAMES))
    claim_3 = apart(gives(kinds.build, "map.x", given))
    assert claim_3 == (Rejected, wrong)


@pytest.mark.parametrize("name", states())
def test_a_choice_is_offered_ready(name: str) -> None:
    ready = gives(ChoiceField, choices=type(states()[name][0]))
    kinds = gives(Kinds, (gives(ReadyKind, "map.state", ready),))
    answer = gives(kinds.build, "map.state", {})
    assert type(answer) is Accepted
    assert answer.value is ready


@pytest.mark.parametrize("name", VALUES)
def test_every_value_wherever_data_says_something(name: str) -> None:
    value = VALUES[name]
    kinds = gives(
        Kinds, (gives(KindWithSettings, "map.text", gives(most_record), text_of),)
    )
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
        claim = apart(gives(getitem, answer.errors, 0))
        assert claim == (UnknownKind, apart(value))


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
        kinds = gives(Kinds, tuple(gives(ReadyKind, one, one_text()) for one in codes))
        claim = apart(read(kinds, "codes"))
        assert claim == several(*(apart(one) for one in codes))
        for one in codes:
            claim = type(gives(kinds.build, one, {}))
            assert claim is Accepted
        for one in (*KEYS, *LIKE_KEYS):
            if one not in codes:
                answer = gives(kinds.build, one, {})
                assert apart(answer) == (Rejected, several((UnknownKind, apart(one))))


@pytest.mark.parametrize("code", [*KEYS, *LIKE_KEYS])
def test_a_code_twice_wherever_it_stands(code: str) -> None:
    other = gives(ReadyKind, "else.where", one_text())
    for first, second in (both_ways(code), both_ways(code)[::-1]):
        one, two = gives(first), gives(second)
        for given in ((one, two), (one, other, two), (other, one, one)):
            answer = said(Kinds, given)
            assert answer == f"DefinitionError: {code}: must be there once", answer


def test_our_own_beside_every_code_from_outside() -> None:
    outside = tuple(gives(ReadyKind, one, one_text()) for one in LIKE_KEYS)
    kinds = gives(Kinds, (*BUILT_IN, *outside))
    for one in IDS.values():
        answer = gives(kinds.build, "uuid", {})
        assert type(answer) is Accepted
        claim = apart(gives(answer.value.validate, one))
        assert claim == (Accepted, apart(one))


@cache
def plain_outside() -> type[Record]:
    class PlainOutside(Record):
        a: Declared[tuple[int, int]] = field(Pair())

    return PlainOutside


@cache
def default_outside() -> type[Record]:
    class DefaultOutside(Record):
        a: Declared[str] = field(TwoFaults(), default="x")

    return DefaultOutside


@cache
def nullable_outside() -> type[Record]:
    class NullableOutside(Record):
        a: Declared[str | None] = field(gives(Nullable, TwoFaults()), default=None)

    return NullableOutside


@cache
def built_outside() -> type[Record]:
    class BuiltOutside(Record):
        most: Declared[int] = field(gives(IntegerField), default=1)
        a: Declared[tuple[int, int] | None] = field(gives(Nullable, BuiltOnPair()))

    return BuiltOutside


@pytest.mark.parametrize(
    "settings",
    [
        lambda: gives(plain_outside),
        lambda: gives(default_outside),
        lambda: gives(nullable_outside),
        lambda: gives(built_outside),
    ],
    ids=["PlainOutside", "DefaultOutside", "NullableOutside", "BuiltOutside"],
)
def test_a_setting_of_a_kind_from_outside(settings: type[Record]) -> None:
    settings = gives(settings) if callable(settings) else settings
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
        claim = apart(gives(judge, day))
        assert claim == (Accepted, apart(day))
    too_early = several((TooSmall, apart(low)))
    claim = apart(gives(judge, before))
    assert claim == (Rejected, too_early)
    too_late = several((TooLarge, apart(high)))
    claim_2 = apart(gives(judge, after))
    assert claim_2 == (Rejected, too_late)


class Gone:
    """Something that a weak reference loses at once."""


def test_what_is_no_kind_in_a_set() -> None:
    for other in (proxy(Gone()), namesake(ReadyKind), namesake(KindWithSettings)):
        answer = said(Kinds, (other,))
        assert answer == "DefinitionError: kinds: must be a tuple of kinds", answer


def test_a_setting_of_a_link_is_refused() -> None:
    """A link is ours, but it names a class, which data never holds."""

    def declare() -> type[Record]:
        class Settings(Record):
            of: Declared[Ref[Record]] = field(gives(Link, "sample.node", Ref[Record]))

        return Settings

    def declare_nullable() -> type[Record]:
        class Settings(Record):
            of: Declared[Ref[Record] | None] = field(
                gives(Nullable, gives(Link, "sample.node", Ref[Record])), default=None
            )

        return Settings

    for record in (gives(declare), gives(declare_nullable)):
        answer = said(KindWithSettings, "map.p", record, text_of)
        rule = "a setting must be of one of our own kinds"
        assert answer == f"DefinitionError: of: {rule}", answer
