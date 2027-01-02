"""One place that says what a kind of record holds."""

import sys
import weakref
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from enum import Enum
from functools import partial
from operator import eq, ne
from typing import ClassVar, cast, final, override
from uuid import UUID

import pytest
from fixed import anew, assert_fixed, gives, read, refuses, said
from unasked import Watch

from dotmac_core.boolean_field import BooleanField
from dotmac_core.choice_field import ChoiceField
from dotmac_core.date_field import DateField
from dotmac_core.datetime_field import DateTimeField
from dotmac_core.decimal_field import DecimalField
from dotmac_core.declared import Declared, field
from dotmac_core.description import Constraint, Description, constraints_of
from dotmac_core.doctype import (
    AnyDocType,
    DocType,
    define,
)
from dotmac_core.fields import (
    MISSING,
    Absence,
    Accepted,
    DefinitionError,
    FieldType,
    Rejected,
    absence,
)
from dotmac_core.integer_field import HIGHEST, LOWEST, IntegerField
from dotmac_core.nullable import Nullable
from dotmac_core.same import is_same
from dotmac_core.schema import Member, Record, Schema, schema_of
from dotmac_core.snapshot import BESIDE
from dotmac_core.text_field import TextField
from dotmac_core.uuid_field import UuidField


class Colour(Enum):
    RED = "red"


class Node(Record):
    name: Declared[str] = field(TextField(max_length=20))
    note: Declared[str | None] = field(Nullable(TextField(max_length=9)))
    size: Declared[int] = field(IntegerField(minimum=0), default=1)
    mark: Declared[str | None] = field(Nullable(TextField(max_length=2)), default="ab")


class Own(Record):
    id: Declared[str] = field(TextField(max_length=5))


class Grading(Record):
    version: Declared[int] = field(IntegerField(minimum=1, maximum=5))


@final
@dataclass(frozen=True)
class Even(FieldType[int, Absence]):
    """A kind from outside, with one setting and one value for itself."""

    asked: ClassVar[list[object]] = []
    most: int

    @property
    @override
    def value_type(self) -> type[int]:
        self.asked.append("value_type")
        return int

    @property
    @override
    def basic(self) -> "Even":
        self.asked.append("basic")
        return self

    @property
    @override
    def written_type(self) -> type[object]:
        self.asked.append("written_type")
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[Absence]:
        self.asked.append(value)
        return Accepted(value) if type(value) is int else absence(value)


@final
@dataclass(frozen=True)
class Kept(FieldType[int, Absence]):
    """A kind with a setting that is its own business."""

    _mine: int = 3

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[Absence]:
        return Accepted(value) if type(value) is int else absence(value)


@pytest.fixture(autouse=True)
def _no_kind_is_asked(monkeypatch: pytest.MonkeyPatch) -> None:
    """K06c: "Making a description and reading it asks no kind and does no I/O"."""
    watch = Watch(monkeypatch)
    watch.way(sys.modules[__name__], "constraints_of")
    for name in ("__post_init__", "fields", "beside", "__repr__", "__eq__", "__hash__"):
        watch.way(Description, name)
    for name in ("__post_init__", "__eq__", "__hash__", "__repr__"):
        watch.way(Constraint, name)


NODE = define("sample.node", 1, Node).doctype
ABOUT = Description(NODE)
MADE = Schema("Made", (Member("shade", TextField(max_length=9), default="red"),))
FULL = define(
    "sample.node",
    1,
    Node,
    schema=schema_of(Node).extended("hr", schema_of(Grading)).extended("custom", MADE),
).doctype


def of(kind: FieldType[object, object]) -> tuple[Constraint, ...]:
    return constraints_of(Member("one", kind))


def test_it_is_the_members_of_the_schema() -> None:
    assert ABOUT.doctype is NODE
    assert ABOUT.fields is NODE.schema.members
    assert [one.name for one in ABOUT.fields] == ["name", "note", "size", "mark"]


def test_what_may_be_left_out_and_what_may_be_null() -> None:
    said = [(one.required, one.takes_null, one.default) for one in ABOUT.fields]
    assert said == [
        (True, False, MISSING),
        (True, True, MISSING),
        (False, False, 1),
        (False, True, "ab"),
    ]


@pytest.mark.parametrize(
    ("kind", "constraints"),
    [
        (TextField(max_length=20), (("max_length", 20), ("min_length", 1))),
        (IntegerField(), (("minimum", LOWEST), ("maximum", HIGHEST))),
        (
            DecimalField(max_digits=5, decimal_places=2, minimum=Decimal("1.00")),
            (
                ("max_digits", 5),
                ("decimal_places", 2),
                ("minimum", Decimal("1.00")),
                ("maximum", None),
            ),
        ),
        (BooleanField(), ()),
        (
            DateField(minimum=date(2030, 1, 1)),
            (("minimum", date(2030, 1, 1)), ("maximum", None)),
        ),
        (
            DateTimeField(maximum=datetime(2030, 1, 1, tzinfo=UTC)),
            (("minimum", None), ("maximum", datetime(2030, 1, 1, tzinfo=UTC))),
        ),
        (UuidField(), ()),
        (ChoiceField(choices=Colour), (("choices", Colour),)),
        (Even(most=4), (("most", 4),)),
        (Nullable(Even(most=4)), (("most", 4),)),
        (Kept(), ()),
    ],
    ids=lambda one: type(one).__name__,
)
def test_the_constraints_of_each_kind(
    kind: FieldType[object, object], constraints: tuple[tuple[str, object], ...]
) -> None:
    expected = tuple(Constraint(name, value) for name, value in constraints)
    assert of(kind) == expected


def test_fields_from_elsewhere_say_who_added_them() -> None:
    added = Description(FULL).fields[4:]
    assert [(one.source, one.key) for one in added] == [
        ("hr", "hr.version"),
        ("custom", "custom.shade"),
    ]
    assert constraints_of(added[0]) == (
        Constraint("minimum", 1),
        Constraint("maximum", 5),
    )
    assert added[1].default == "red"


def test_an_extension_only_adds() -> None:
    before = ABOUT.fields
    full = Description(FULL).fields
    assert is_same(full[: len(before)], before)
    assert ABOUT.fields is before


def test_what_stands_beside_is_said_by_the_same_kind_of_line() -> None:
    assert ABOUT.beside is BESIDE.members
    assert [one.name for one in ABOUT.beside] == ["id", "version"]
    assert [(one.required, one.takes_null) for one in ABOUT.beside] == [
        (True, False),
        (True, False),
    ]


def test_a_field_called_id_stays_apart_from_the_identity() -> None:
    about = Description(define("sample.own", 1, Own).doctype)
    assert [(one.name, one.value_type) for one in about.fields] == [("id", str)]
    assert [(one.name, one.value_type) for one in about.beside] == [
        ("id", UUID),
        ("version", int),
    ]
    assert constraints_of(about.fields[0])[0] == Constraint("max_length", 5)
    assert constraints_of(about.beside[0]) == ()


def test_what_it_says_is_what_happens() -> None:
    lines = Description(FULL).fields + ABOUT.beside
    assert len(lines) == 8
    for line in lines:
        assert isinstance(line.validate(MISSING), Rejected) == line.required
        assert isinstance(line.validate(None), Accepted) == line.takes_null


def test_it_is_compared_by_its_doctype() -> None:
    same = Description(define("sample.node", 1, Node).doctype)
    assert same == ABOUT
    assert hash(same) == hash(ABOUT)
    assert Description(FULL) != ABOUT
    other = Description(define("sample.node", 2, Node).doctype)
    assert other != ABOUT


@pytest.mark.parametrize(
    ("one", "other"),
    [
        (1, True),
        (Decimal("1.0"), Decimal("1.00")),
        ((1,), (True,)),
    ],
    ids=["bool", "scale", "inside"],
)
def test_what_python_takes_for_equal_is_two_constraints(
    one: object, other: object
) -> None:
    first, second = Constraint("limit", one), Constraint("limit", other)
    assert first != second
    assert len({first, second}) == 2


def test_the_same_constraint_is_one() -> None:
    one = Constraint("limit", Decimal("1.0"))
    same = Constraint("limit", Decimal("1.0"))
    assert one == same
    assert hash(one) == hash(same)
    assert one != Constraint("other", Decimal("1.0"))
    assert one != "limit"


def test_it_shows_no_default_and_no_value() -> None:
    assert repr(Description(FULL)) == "Description(sample.node, revision 1)"
    assert repr(Constraint("limit", 10**5000)) == "Constraint(limit)"
    later = Description(define("sample.node", 10**5000, Node).doctype)
    assert repr(later) == "Description(sample.node, revision int)"


def test_making_and_reading_one_asks_no_kind_anything() -> None:
    class Counting(Record):
        count: Declared[int] = field(Even(most=4), default=2)

    doctype = define("sample.count", 1, Counting).doctype
    Even.asked.clear()
    about = Description(doctype)
    for line in about.fields:
        assert (line.key, line.value_type, line.written_type) == ("count", int, int)
        assert (line.required, line.default) == (False, 2)
        assert constraints_of(line) == (Constraint("most", 4),)
    assert about.beside is BESIDE.members
    assert about == Description(doctype)
    assert repr(about)
    assert hash(about)
    assert Even.asked == []


def test_no_way_into_one_asks_a_kind_also_where_it_is_refused() -> None:
    class Counting(Record):
        count: Declared[int] = field(Even(most=4), default=2)

    counted = define("sample.count", 1, Counting).doctype
    apart = Description(define("sample.count", 1, Counting).doctype)
    other = Description(define("sample.count", 2, Counting).doctype)
    not_a_doctype: list[object] = [counted.schema, Counting]
    not_a_member: list[object] = [counted.schema, counted]
    Even.asked.clear()
    about = gives(Description, counted)
    equal = gives(about.__eq__, apart)
    assert equal is True
    unequal = gives(about.__eq__, other)
    assert unequal is False
    one_hash, other_hash = gives(hash, about), gives(hash, apart)
    assert one_hash == other_hash
    shown = gives(repr, about)
    assert shown
    assert len(about.fields) == 1
    assert about.beside is BESIDE.members
    limits = constraints_of(about.fields[0])
    assert limits == (Constraint("most", 4),)
    for one in not_a_doctype:
        got = said(Description, cast("AnyDocType", one))
        assert got == "DefinitionError: doctype: must be a DocType"
    for one in not_a_member:
        got = said(constraints_of, cast("Member", one))
        assert got == "DefinitionError: member: must be a Member"
    assert Even.asked == []


def test_nothing_of_it_changes() -> None:
    assert_fixed(ABOUT)
    assert_fixed(Constraint("limit", 1))
    assert_fixed(ABOUT.fields[0])


class Thing:
    """Something that can be gone."""


class Unshown:
    """Fails when it is asked for its text."""

    @override
    def __str__(self) -> str:
        raise RuntimeError


class StandIn:
    """Says that it is what it isn't."""

    def __init__(self, claimed: type) -> None:
        self.claimed = claimed

    @property
    @override
    def __class__(self) -> type:
        return self.claimed


class BuiltOnText(str):
    """Is a name by its letters, and no plain text."""

    __slots__ = ()


class BuiltOnMember(Member):
    """Has all that a member has, and is of another class."""


def gone() -> object:
    return weakref.proxy(Thing())


#: What is wrong for all three, made when it is needed: pytest can't hold the gone one.
WRONG: dict[str, Callable[[], object]] = {
    "none": lambda: None,
    "function": lambda: gone,
    "gone": gone,
    "long": lambda: 10**5000,
    "unshown": Unshown,
}


@pytest.mark.parametrize(
    "make",
    [
        lambda: Node,
        lambda: NODE.schema,
        lambda: "sample.node",
        lambda: StandIn(DocType),
        *WRONG.values(),
    ],
    ids=["class", "schema", "text", "stand-in", *WRONG],
)
def test_what_is_no_doctype_is_refused(make: Callable[[], object]) -> None:
    value = make()
    with pytest.raises(DefinitionError) as refused:
        Description(value)
    assert str(refused.value) == "doctype: must be a DocType"


@pytest.mark.parametrize(
    "make",
    [
        lambda: NODE,
        lambda: "name",
        lambda: StandIn(Member),
        lambda: BuiltOnMember("one", TextField(max_length=3)),
        *WRONG.values(),
    ],
    ids=["doctype", "text", "stand-in", "built on it", *WRONG],
)
def test_what_is_no_member_is_refused(make: Callable[[], object]) -> None:
    value = make()
    with pytest.raises(DefinitionError) as refused:
        constraints_of(value)
    assert str(refused.value) == "member: must be a Member"


@pytest.mark.parametrize(
    ("make", "shown"),
    [
        (lambda: "", ""),
        (lambda: "a b", "a b"),
        (lambda: 7, "7"),
        (lambda: None, "None"),
        (lambda: gone, "function"),
        (gone, "ProxyType"),
        (lambda: StandIn(str), "StandIn"),
        (lambda: BuiltOnText("limit"), "limit"),
        (lambda: 10**5000, "int"),
        (Unshown, "Unshown"),
    ],
    ids=[
        "empty",
        "words",
        "number",
        "none",
        "function",
        "gone",
        "stand-in",
        "built on text",
        "long",
        "unshown",
    ],
)
def test_a_wrong_name_is_refused(make: Callable[[], object], shown: str) -> None:
    value = make()
    with pytest.raises(DefinitionError) as refused:
        Constraint(value, 1)
    assert str(refused.value) == f"{shown}: must be a name"


@pytest.mark.parametrize(
    "make",
    [
        list,
        lambda: ({"a": []},),
        gone,
        lambda: StandIn(int),
        Unshown,
    ],
    ids=["list", "inside", "gone", "stand-in", "object"],
)
def test_a_value_that_can_change_is_refused(make: Callable[[], object]) -> None:
    value = make()
    with pytest.raises(DefinitionError) as refused:
        Constraint("limit", value)
    assert str(refused.value) == "limit: must have a value that can't change"


@pytest.mark.parametrize(
    "kind",
    [IntegerField(), TextField(max_length=19)],
    ids=["another type", "another length"],
)
def test_an_own_field_can_not_be_changed(kind: FieldType[object, object]) -> None:
    schema = Schema("Node", (Member("name", kind), *NODE.schema.members[1:]))
    with pytest.raises(DefinitionError) as refused:
        define("sample.node", 1, Node, schema=schema)
    assert str(refused.value) == "sample.node: must have the schema of Node, extended"


def test_the_stand_ins_do_claim_what_they_say() -> None:
    one: object = StandIn(str)
    assert isinstance(one, str)


def test_a_setting_that_python_can_not_compare_is_compared_too() -> None:
    odd, plain = Constraint("x", Decimal("sNaN")), Constraint("x", Decimal(1))
    assert odd != plain
    assert len({odd, plain}) == 2


def test_the_order_of_the_records_own_fields_stays_wherever_others_stand() -> None:
    added = Member("x", IntegerField(), source="hr")
    schema = Schema("Node", (added, *NODE.schema.members))
    lines = Description(define("sample.node", 1, Node, schema=schema).doctype).fields
    own = tuple(one for one in lines if not one.source)
    assert is_same(own, Description(NODE).fields)


class MoreConstraint(Constraint):
    """An honest subclass, which is not exactly a ``Constraint``."""


def test_a_constraint_is_equal_by_its_name_and_only_to_its_own_class() -> None:
    plain = Constraint("max_length", 9)
    assert plain == Constraint(anew("max_length"), 9)
    assert not Constraint.__eq__(plain, MoreConstraint("max_length", 9))


@pytest.mark.parametrize("name", [" limit", "limit "])
def test_space_around_the_name_of_a_constraint_is_refused(name: str) -> None:
    refused = refuses(DefinitionError, Constraint, name, 1)
    assert str(refused) == f"{name}: must be a name"


def test_the_name_of_a_constraint_keeps_its_case() -> None:
    constraint = gives(Constraint, "Limit", 1)
    held = read(constraint, "name")
    assert held == "Limit"


def test_a_name_is_kept_and_compared_exactly_as_it_is_written() -> None:
    # The same accent written as one letter, and as a letter and a mark.
    composed, parted = "caf\u00e9", "cafe\u0301"
    members = (gives(Member, "count", gives(IntegerField)),)
    for make in (partial(Schema, members=members), partial(Constraint, value=1)):
        one, other = gives(make, name=composed), gives(make, name=parted)
        claim = gives(eq, (read(one, "name"), read(other, "name")), (composed, parted))
        assert claim
        claim = gives(ne, one, other)
        assert claim
