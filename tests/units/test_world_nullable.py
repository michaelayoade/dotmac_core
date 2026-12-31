"""Every small case of null around two kinds, asked in turn and as they change."""

from dataclasses import dataclass
from decimal import Decimal
from functools import partial
from itertools import product
from typing import ClassVar, final, override

from apart import NOTHINGS, apart, authored, gives, said, several, twice
from fixed import again, read, told_apart

from dotmac_core.fields import (
    MISSING,
    Accepted,
    FieldType,
    IsMissing,
    Rejected,
    WrongType,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.nullable import Nullable


@final
@dataclass(frozen=True, slots=True)
class Upto(FieldType[int, WrongType]):
    """Whole numbers up to what the host says at the moment."""

    most: ClassVar[dict[str, int]] = {}
    name: str

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[WrongType]:
        if value is MISSING:
            return Rejected((IsMissing(),))
        if type(value) is int and value <= Upto.most[self.name]:
            return Accepted(value)
        return Rejected((WrongType(),))


@final
@dataclass(frozen=True, slots=True)
class Word(FieldType[str, WrongType]):
    @property
    @override
    def value_type(self) -> type[str]:
        return str

    @override
    def validate(self, value: object) -> Accepted[str] | Rejected[WrongType]:
        if value is MISSING:
            return Rejected((IsMissing(),))
        if type(value) is str:
            return Accepted(value)
        return Rejected((WrongType(),))


def reckoned(kind: str, value: object) -> object:
    if value is None:
        return (Accepted, apart(None))
    if value is MISSING:
        return (Rejected, several((IsMissing,)))
    if kind == "word":
        fits = type(value) is str
    else:
        fits = type(value) is int and value <= Upto.most[kind]
    if fits:
        return (Accepted, apart(value))
    return (Rejected, several((WrongType,)))


def test_every_value_of_three_fields_in_turn() -> None:
    insides = {"one": Upto("one"), "two": Upto("two"), "word": Word()}
    fields = {name: gives(Nullable, inside) for name, inside in insides.items()}
    wrong = []
    for name, one in fields.items():
        inside = insides[name]
        if type(one) is not Nullable or one.field is not inside:
            wrong.append((name, "what was made"))
        if read(one, "basic") is not inside:
            wrong.append((name, "basic"))
        kind = str if name == "word" else int
        if read(one, "value_type") is not kind or read(one, "written_type") is not kind:
            wrong.append((name, "types"))
    for limits in ((9, 1), (1, 9), (9, 1), (0, 0), (9, 9)):
        Upto.most = {"one": limits[0], "two": limits[1]}
        for value, (name, one) in product(
            (MISSING, None, -1, 0, None, 1, 2, None, 9, 10, "a", None, True),
            fields.items(),
        ):
            if apart(gives(one.validate, value)) != reckoned(name, value):
                wrong.append((limits, name, value))
    Upto.most = {}
    assert not wrong, wrong[:3]


def test_what_cannot_stand_inside() -> None:
    inner = Word()
    wrapped = gives(Nullable, inner)
    cases = [(wrapped, "already accepts null")]
    cases += [(bad, "must be a field") for bad in (None, 1, "a", Word, int)]
    wrong = []
    for bad, rule in cases:
        answer = said(Nullable, bad)
        if answer != f"DefinitionError: field: {gives(format, rule)}":
            wrong.append((bad, answer))
    assert not wrong, wrong


def test_the_field_inside_tells_them_apart_and_is_refused_again() -> None:
    told_apart(
        *gives(
            twice,
            partial(Nullable, Upto("one")),
            partial(Nullable, Upto("two")),
            partial(Nullable, Word()),
        )
    )
    wrapped = gives(Nullable, Word())
    again(
        "DefinitionError: field: already accepts null",
        partial(Nullable, wrapped),
        partial(Nullable, Word()),
    )
    again(
        "DefinitionError: field: must be a field",
        partial(Nullable, 1),
        partial(Nullable, Word()),
    )


def test_nothing_but_null_is_null() -> None:
    whole = gives(Nullable, gives(IntegerField))
    claim = apart(gives(whole.validate, 0))
    assert claim == (Accepted, apart(0))
    for bad in ("", False, (), Decimal(0)):
        claim_1_8 = apart(gives(whole.validate, bad))
        assert claim_1_8 == (Rejected, several((WrongType,)))
    words = "DefinitionError: field: must be a field"
    for bad in (*NOTHINGS, None):
        again(words, partial(Nullable, bad), partial(Nullable, gives(IntegerField)))


def test_an_author_named_like_null() -> None:
    other = authored("NoneType")()
    whole = gives(Nullable, gives(IntegerField))
    claim = apart(gives(whole.validate, other))
    assert claim == (Rejected, several((WrongType,)))
