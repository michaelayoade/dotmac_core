"""Which record it is, and how often it was changed."""

from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from functools import partial
from operator import getitem
from typing import ClassVar, final, override
from uuid import UUID
from weakref import proxy

import pytest
from fixed import again, anew, assert_fixed, gives

from dotmac_core.decimal_field import DecimalField
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import (
    define,
)
from dotmac_core.fields import (
    Absence,
    Accepted,
    DefinitionError,
    FieldType,
    Rejected,
    absence,
)
from dotmac_core.integer_field import HIGHEST, IntegerField
from dotmac_core.record import record_from
from dotmac_core.schema import (
    Member,
    Record,
    RecordError,
    Schema,
    UnknownField,
    schema_of,
)
from dotmac_core.snapshot import BESIDE, ID, Ref, Snapshot
from dotmac_core.text_field import TextField
from dotmac_core.unchangeable import cannot_change
from dotmac_core.uuid_field import UuidField


class Node(Record):
    name: Declared[str] = field(TextField(max_length=20))


class Tag(Record):
    name: Declared[str] = field(TextField(max_length=20))


@final
@dataclass(frozen=True)
class Counted(FieldType[int, Absence]):
    """Counts how often it is asked."""

    asked: ClassVar[list[object]] = []

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[Absence]:
        self.asked.append(value)
        return Accepted(value) if type(value) is int else absence(value)


class Counting(Record):
    count: Declared[int] = field(Counted(), default=1)


NODE = define("sample.node", 1, Node).doctype
TAG = define("sample.tag", 1, Tag).doctype
SEVEN = UUID(int=7)
ONE = Ref(NODE, SEVEN)


def amount(default: str) -> Schema:
    part = Member(
        "amount", DecimalField(max_digits=5, decimal_places=2), default=Decimal(default)
    )
    return schema_of(Node).extended("hr", Schema("Money", (part,)))


def unsafe() -> UUID:
    return UUID(int=7, is_safe=[])


def test_what_stands_beside_a_record() -> None:
    assert BESIDE.name == "Snapshot"
    assert BESIDE.members == (
        ID,
        Member("version", IntegerField(minimum=1)),
    )
    assert Member("id", UuidField()) == ID


def test_it_gives_what_it_was_given() -> None:
    node = Node(name="a")
    one = ONE.at(NODE, 3, node)
    assert (ONE.target, ONE.id) == ("sample.node", SEVEN)
    assert (one.doctype, one.ref, one.version) == (NODE, ONE, 3)
    assert one.record is node


class Price(Record):
    amount: Declared[Decimal] = field(DecimalField(max_digits=5, decimal_places=2))


PRICE = define("sample.price", 1, Price).doctype
#: A number that Python refuses to show.
HUGE = 10**5000


def price(amount: str) -> Snapshot[Price]:
    record = Price(amount=Decimal(amount))
    return Ref(PRICE, SEVEN).at(PRICE, 1, record)


def test_what_is_only_equal_is_not_the_same_snapshot() -> None:
    one, other = price("1.00"), price("1.0")
    assert one.record == other.record
    assert one != other
    assert len({one, other}) == 2
    assert one == price("1.00")
    assert one != "sample.price"


def test_whether_a_value_was_given_does_not_count() -> None:
    schema = amount("1.00")
    full = define("sample.node", 1, Node, schema=schema).doctype
    records = []
    for given in ({}, {"hr.amount": Decimal("1.00")}):
        answer = record_from(Node, {"name": "a", **given}, schema)
        assert isinstance(answer, Accepted)
        records.append(answer.value)
    one, other = (Ref(full, SEVEN).at(full, 1, each) for each in records)
    assert one == other
    assert hash(one) == hash(other)


def test_making_them_asks_no_kind_of_the_record_anything() -> None:
    schema = schema_of(Counting)
    record = Counting()
    doctype = define("sample.count", 1, Counting, schema=schema).doctype
    Counted.asked.clear()
    Ref(doctype, SEVEN).at(doctype, 1, record).next(record)
    assert Counted.asked == []


@pytest.mark.parametrize(
    ("make", "said"),
    [
        (lambda _: Ref(HUGE, SEVEN), "doctype: must be a DocType"),
        (lambda _: Ref(NODE, HUGE), "sample.node: must have a UUID as its ID"),
        (
            lambda node: ONE.at(NODE, HUGE, node),
            "sample.node: must have a version from 1",
        ),
        (
            lambda _: ONE.at(NODE, 1, HUGE),
            "sample.node: must have a record of this DocType",
        ),
    ],
    ids=["doctype", "id", "version", "record"],
)
def test_what_can_not_be_shown_is_refused_too(
    make: Callable[[Node], object], said: str
) -> None:
    node = Node(name="a")
    with pytest.raises(DefinitionError) as refused:
        make(node)
    assert str(refused.value) == said


def test_equal_records_with_other_ids_are_two_records() -> None:
    other = Ref(NODE, UUID(int=8))
    first = ONE.at(NODE, 1, Node(name="a"))
    second = other.at(NODE, 1, Node(name="a"))
    assert first.record == second.record
    assert other != ONE
    assert first != second


def test_it_is_equal_by_all_it_says() -> None:
    first = ONE.at(NODE, 1, Node(name="a"))
    same = Ref(NODE, UUID(int=7)).at(NODE, 1, Node(name="a"))
    assert first == same
    assert hash(first) == hash(same)
    assert first != ONE.at(NODE, 2, Node(name="a"))
    assert first != ONE.at(NODE, 1, Node(name="b"))
    later = define("sample.node", 2, Node).doctype
    assert first != ONE.at(later, 1, Node(name="a"))


def test_the_next_one_has_the_next_version() -> None:
    first = ONE.at(NODE, 1, Node(name="a"))
    second = first.next(Node(name="b"))
    third = second.next(Node(name="c"))
    assert [first.version, second.version, third.version] == [1, 2, 3]
    assert first.ref == second.ref == third.ref
    assert first == ONE.at(NODE, 1, Node(name="a"))
    assert third.record == Node(name="c")


def test_the_same_id_under_two_doctypes_is_two_references() -> None:
    assert Ref(NODE, SEVEN) != Ref(TAG, SEVEN)


def test_a_later_revision_takes_the_same_reference() -> None:
    later = define("sample.node", 2, Node).doctype
    assert ONE.expect(later) is later
    assert Ref(later, SEVEN) == ONE


def test_it_may_have_a_record_with_fields_from_elsewhere() -> None:
    schema = amount("1.00")
    full = define("sample.node", 1, Node, schema=schema).doctype
    answer = record_from(Node, {"name": "a"}, schema)
    assert isinstance(answer, Accepted)
    assert Ref(full, SEVEN).at(full, 1, answer.value).record is answer.value


def test_it_never_changes() -> None:
    assert_fixed(ONE)
    assert_fixed(ONE.at(NODE, 1, Node(name="a")))
    assert cannot_change(ONE)


def test_it_shows_no_value_of_the_record() -> None:
    one = ONE.at(NODE, 1, Node(name="hidden words"))
    assert "hidden words" not in repr(one)


@pytest.mark.parametrize("given", ["sample.node", NODE.schema, Node, None])
def test_what_is_no_doctype_is_refused(given: object) -> None:
    node = Node(name="a")
    for make in (
        lambda: Ref(given, SEVEN),
        lambda: ONE.expect(given),
        lambda: ONE.at(given, 1, node),
    ):
        with pytest.raises(DefinitionError) as refused:
            make()
        assert str(refused.value) == "doctype: must be a DocType"


@pytest.mark.parametrize(
    "identity", ["7", 7, None, unsafe()], ids=["text", "number", "none", "a list"]
)
def test_a_wrong_id_is_refused(identity: object) -> None:
    with pytest.raises(DefinitionError) as refused:
        Ref(NODE, identity)
    assert str(refused.value) == "sample.node: must have a UUID as its ID"


@pytest.mark.parametrize(
    "identity", ["7", None, unsafe()], ids=["text", "none", "a list"]
)
def test_a_wrong_id_in_data_gets_an_answer(identity: object) -> None:
    assert isinstance(ID.validate(identity), Rejected)


@pytest.mark.parametrize("version", [0, -1, True, 1.0, "1", None])
def test_a_wrong_version_is_refused(version: object) -> None:
    node_made = Node(name="a")
    with pytest.raises(DefinitionError) as refused:
        ONE.at(NODE, version, node_made)
    assert str(refused.value) == "sample.node: must have a version from 1"


def test_there_is_no_version_after_the_highest() -> None:
    last = ONE.at(NODE, HIGHEST, Node(name="a"))
    node_made = Node(name="b")
    with pytest.raises(DefinitionError) as refused:
        last.next(node_made)
    assert str(refused.value) == "sample.node: must have a version from 1"


@pytest.mark.parametrize(
    "record",
    [Tag(name="a"), {"name": "a"}, None],
    ids=["another class", "a dictionary", "none"],
)
def test_what_is_no_record_of_it_is_refused(record: object) -> None:
    first = ONE.at(NODE, 1, Node(name="a"))
    for make in (
        lambda: ONE.at(NODE, 1, record),
        lambda: first.next(record),
    ):
        with pytest.raises(DefinitionError) as refused:
            make()
        assert str(refused.value) == "sample.node: must have a record of this DocType"


@pytest.mark.parametrize(
    ("made_with", "given"),
    [
        (schema_of(Node), {}),
        (schema_of(Node).extended("hr", schema_of(Tag)), {"hr.name": "b"}),
        (amount("1.0"), {}),
    ],
    ids=["without", "another", "only equal"],
)
def test_a_record_of_another_schema_is_refused(
    made_with: Schema, given: dict[str, str]
) -> None:
    full = define("sample.node", 1, Node, schema=amount("1.00")).doctype
    answer = record_from(Node, {"name": "a", **given}, made_with)
    assert isinstance(answer, Accepted)
    ref = Ref(full, SEVEN)
    with pytest.raises(DefinitionError) as refused:
        ref.at(full, 1, answer.value)
    assert str(refused.value) == "sample.node: must have a record of this DocType"


def test_a_reference_to_another_doctype_is_refused() -> None:
    other = Ref(TAG, SEVEN)
    node_made = Node(name="a")
    for make in (
        lambda: other.expect(NODE),
        lambda: other.at(NODE, 1, node_made),
    ):
        with pytest.raises(DefinitionError) as refused:
            make()
        assert str(refused.value) == "sample.tag: must be a reference to sample.node"


@pytest.mark.parametrize("name", ["id", "version", "tenant"])
def test_data_says_nothing_about_what_stands_beside(name: str) -> None:
    answer = record_from(Node, {"name": "a", name: 2})
    assert answer == Rejected((UnknownField(name),))
    with pytest.raises(RecordError) as refused:
        Node(**{"name": "a", name: 2})
    assert refused.value.errors == (UnknownField(name),)


class Owner:
    """Something that is gone as soon as nobody holds it."""


def test_a_reference_to_something_gone_is_refused() -> None:
    gone = proxy(Owner())
    ref = Ref(NODE, UUID(int=1))
    with pytest.raises(DefinitionError) as refused:
        ref.at(NODE, 1, gone)
    assert str(refused.value) == "sample.node: must have a record of this DocType"
    with pytest.raises(DefinitionError, match="must be an owner and a name"):
        define(gone, 1, Node)


class Preset(Record):
    name: Declared[str] = field(TextField(max_length=20), default="hidden words")


def test_it_shows_no_default_either() -> None:
    kind = define("sample.preset", 1, Preset).doctype
    one = Ref(kind, UUID(int=1)).at(kind, 1, Preset())
    assert "hidden words" not in repr(one)
    assert "sample.preset" in repr(one)


def test_a_uuid_without_a_whole_number_is_no_id() -> None:
    uuid = UUID(int=1.5)
    with pytest.raises(DefinitionError) as refused:
        Ref(NODE, uuid)
    assert str(refused.value) == "sample.node: must have a UUID as its ID"


def test_there_is_no_other_way_to_make_one() -> None:
    with pytest.raises(DefinitionError) as refused:
        Snapshot()
    assert str(refused.value) == "snapshot: must be made by Ref.at"
    node_made = Node(name="a")
    with pytest.raises(TypeError):
        Snapshot(NODE, ONE, 1, node_made)


class Hollow(Snapshot[Node]):
    """A class built on it, whose constructor makes nothing."""

    def __init__(self) -> None:
        pass


def test_a_snapshot_is_equal_only_to_its_own_class() -> None:
    real = ONE.at(NODE, 1, record_from(Node, {"name": "a"}).value)
    assert not Snapshot.__eq__(real, Hollow())


def test_equal_versions_in_objects_of_their_own() -> None:
    record = record_from(Node, {"name": "a"}).value
    assert ONE.at(NODE, int("1000"), record) == ONE.at(NODE, int("1000"), record)


def test_a_reference_fits_a_kind_with_an_equal_key() -> None:
    again = define(anew("sample.node"), 1, Node).doctype
    assert ONE.expect(again) is again


class Sly(str):
    """A name of another class than ``str``."""

    __slots__ = ()


@pytest.mark.parametrize("name", ["FirstSly", "FirstPlain"])
def test_only_a_plain_text_is_kept_between_the_brackets(name: str) -> None:
    words = "DefinitionError: Ref: must be written with a record class or its name"
    before = gives(getitem, Ref, name) if name == "FirstPlain" else None
    subclass = Sly(name)
    again(words, partial(getitem, Ref, subclass), partial(getitem, Ref, "Other"))
    after = gives(getitem, Ref, name)
    assert before is None or after == before
    (part,) = after.__args__
    assert (type(part.__forward_arg__), part.__forward_arg__) == (str, name)


class Slyer(Sly):
    """Two steps below ``str``."""

    __slots__ = ()


@pytest.mark.parametrize(
    ("first", "name"),
    [("twostep", "TwoStep"), ("a.b", "a.B"), ("caseword", "CaseWord")],
)
def test_any_other_class_of_text_is_refused(first: str, name: str) -> None:
    words = "DefinitionError: Ref: must be written with a record class or its name"
    gives(getitem, Ref, first)
    for kind in (Sly, Slyer):
        for text in (kind(name), kind(first), kind("")):
            again(words, partial(getitem, Ref, text), partial(getitem, Ref, first))
    for plain in (name, first):
        (part,) = gives(getitem, Ref, plain).__args__
        assert (type(part.__forward_arg__), part.__forward_arg__) == (str, plain)
