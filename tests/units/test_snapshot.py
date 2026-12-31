"""Which record it is, and how often it was changed."""

import copy
import pickle
import re
import subprocess
import sys
from collections import namedtuple
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from functools import cache, partial
from operator import eq, getitem, ne, or_
from types import SimpleNamespace
from typing import (
    Annotated,
    Any,
    ClassVar,
    ForwardRef,
    Literal,
    TypeVar,
    final,
    get_args,
    get_origin,
    get_type_hints,
    override,
)
from uuid import UUID
from weakref import proxy

import pytest
from fixed import (
    again,
    anew,
    assert_fixed,
    gives,
    is_key,
    neighbours,
    read,
    refuses,
    said,
)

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
from dotmac_core.lifecycle import Lifecycle, NoLifecycle
from dotmac_core.link import Link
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


SEVEN = UUID(int=7)


def amount(default: str) -> Schema:
    part = gives(
        Member,
        "amount",
        gives(DecimalField, max_digits=5, decimal_places=2),
        default=Decimal(default),
    )
    return gives(
        gives(schema_of, the().Node).extended, "hr", gives(Schema, "Money", (part,))
    )


def unsafe() -> UUID:
    return UUID(int=7, is_safe=[])


def test_what_stands_beside_a_record() -> None:
    assert BESIDE.name == "Snapshot"
    same = gives(
        eq,
        BESIDE.members,
        (ID, gives(Member, "version", gives(IntegerField, minimum=1))),
    )
    assert same
    same_2 = gives(eq, gives(Member, "id", gives(UuidField)), ID)
    assert same_2


def test_it_gives_what_it_was_given() -> None:
    node = the().Node(name="a")
    one = gives(the().ONE.at, the().NODE, 3, node)
    got = read(the().ONE, "target")
    assert (got, the().ONE.id) == ("sample.node", SEVEN)
    same = gives(eq, (one.doctype, one.ref, one.version), (the().NODE, the().ONE, 3))
    assert same
    assert one.record is node


#: A number that Python refuses to show.
HUGE = 10**5000


def price(amount: str) -> Snapshot[Record]:
    record = the().Price(amount=Decimal(amount))
    return gives(gives(Ref, the().PRICE, SEVEN).at, the().PRICE, 1, record)


def test_what_is_only_equal_is_not_the_same_snapshot() -> None:
    one, other = price("1.00"), price("1.0")
    same = gives(eq, one.record, other.record)
    assert same
    same_2 = gives(ne, one, other)
    assert same_2
    assert len({one, other}) == 2
    same_3 = gives(eq, one, price("1.00"))
    assert same_3
    same_4 = gives(ne, one, "sample.price")
    assert same_4


def test_whether_a_value_was_given_does_not_count() -> None:
    schema = amount("1.00")
    full = gives(define, "sample.node", 1, the().Node, schema=schema).doctype
    records = []
    for given in ({}, {"hr.amount": Decimal("1.00")}):
        answer = gives(record_from, the().Node, {"name": "a", **given}, schema)
        assert isinstance(answer, Accepted)
        records.append(answer.value)
    one, other = (gives(gives(Ref, full, SEVEN).at, full, 1, each) for each in records)
    assert one == other
    got = gives(hash, one)
    got_2 = gives(hash, other)
    assert got == got_2


def test_making_them_asks_no_kind_of_the_record_anything() -> None:
    schema = gives(schema_of, the().Counting)
    record = the().Counting()
    doctype = gives(define, "sample.count", 1, the().Counting, schema=schema).doctype
    Counted.asked.clear()
    gives(gives(gives(Ref, doctype, SEVEN).at, doctype, 1, record).next, record)
    assert Counted.asked == []


@pytest.mark.parametrize(
    ("make", "said"),
    [
        (lambda _: partial(Ref, HUGE, SEVEN), "doctype: must be a DocType"),
        (
            lambda _: partial(Ref, the().NODE, HUGE),
            "sample.node: must have a UUID as its ID",
        ),
        (
            lambda node: partial(the().ONE.at, the().NODE, HUGE, node),
            "sample.node: must have a version from 1",
        ),
        (
            lambda _: partial(the().ONE.at, the().NODE, 1, HUGE),
            "sample.node: must have a record of this DocType",
        ),
    ],
    ids=["doctype", "id", "version", "record"],
)
def test_what_can_not_be_shown_is_refused_too(
    make: Callable[[Record], object], said: str
) -> None:
    node = the().Node(name="a")
    refused = refuses(DefinitionError, make(node))
    assert str(refused) == said


def test_equal_records_with_other_ids_are_two_records() -> None:
    other = gives(Ref, the().NODE, UUID(int=8))
    first = gives(the().ONE.at, the().NODE, 1, the().Node(name="a"))
    second = gives(other.at, the().NODE, 1, the().Node(name="a"))
    same = gives(eq, first.record, second.record)
    assert same
    same_2 = gives(ne, other, the().ONE)
    assert same_2
    same_3 = gives(ne, first, second)
    assert same_3


def test_it_is_equal_by_all_it_says() -> None:
    first = gives(the().ONE.at, the().NODE, 1, the().Node(name="a"))
    same = gives(
        gives(Ref, the().NODE, UUID(int=7)).at, the().NODE, 1, the().Node(name="a")
    )
    same_2 = gives(eq, first, same)
    assert same_2
    got = gives(hash, first)
    got_2 = gives(hash, same)
    assert got == got_2
    same_3 = gives(ne, first, gives(the().ONE.at, the().NODE, 2, the().Node(name="a")))
    assert same_3
    same_4 = gives(ne, first, gives(the().ONE.at, the().NODE, 1, the().Node(name="b")))
    assert same_4
    later = gives(define, "sample.node", 2, the().Node).doctype
    same_5 = gives(ne, first, gives(the().ONE.at, later, 1, the().Node(name="a")))
    assert same_5


def test_the_next_one_has_the_next_version() -> None:
    first = gives(the().ONE.at, the().NODE, 1, the().Node(name="a"))
    second = gives(first.next, the().Node(name="b"))
    third = gives(second.next, the().Node(name="c"))
    same = gives(eq, [first.version, second.version, third.version], [1, 2, 3])
    assert same
    same_2 = gives(eq, first.ref, second.ref)
    assert same_2
    same_3 = gives(eq, second.ref, third.ref)
    assert same_3
    same_4 = gives(eq, first, gives(the().ONE.at, the().NODE, 1, the().Node(name="a")))
    assert same_4
    same_5 = gives(eq, third.record, the().Node(name="c"))
    assert same_5


def test_the_same_id_under_two_doctypes_is_two_references() -> None:
    same = gives(ne, gives(Ref, the().NODE, SEVEN), gives(Ref, the().TAG, SEVEN))
    assert same


def test_a_later_revision_takes_the_same_reference() -> None:
    later = gives(define, "sample.node", 2, the().Node).doctype
    got = gives(the().ONE.expect, later)
    assert got is later
    same = gives(eq, gives(Ref, later, SEVEN), the().ONE)
    assert same


def test_it_may_have_a_record_with_fields_from_elsewhere() -> None:
    schema = amount("1.00")
    full = gives(define, "sample.node", 1, the().Node, schema=schema).doctype
    answer = gives(record_from, the().Node, {"name": "a"}, schema)
    assert isinstance(answer, Accepted)
    got = gives(gives(Ref, full, SEVEN).at, full, 1, answer.value)
    assert got.record is answer.value


def test_it_never_changes() -> None:
    assert_fixed(the().ONE)
    assert_fixed(gives(the().ONE.at, the().NODE, 1, the().Node(name="a")))
    got = gives(cannot_change, the().ONE)
    assert got


def test_it_shows_no_value_of_the_record() -> None:
    one = gives(the().ONE.at, the().NODE, 1, the().Node(name="hidden words"))
    got = gives(repr, one)
    assert "hidden words" not in got


@pytest.mark.parametrize(
    "given",
    [
        lambda: "sample.node",
        lambda: the().NODE.schema,
        lambda: the().Node,
        lambda: None,
    ],
)
def test_what_is_no_doctype_is_refused(given: object) -> None:
    given = given()
    node = the().Node(name="a")
    for make in (
        lambda: partial(Ref, given, SEVEN),
        lambda: partial(the().ONE.expect, given),
        lambda: partial(the().ONE.at, given, 1, node),
    ):
        refused = refuses(DefinitionError, make())
        assert str(refused) == "doctype: must be a DocType"


@pytest.mark.parametrize(
    "identity", ["7", 7, None, unsafe()], ids=["text", "number", "none", "a list"]
)
def test_a_wrong_id_is_refused(identity: object) -> None:
    refused = refuses(DefinitionError, Ref, the().NODE, identity)
    assert str(refused) == "sample.node: must have a UUID as its ID"


@pytest.mark.parametrize(
    "identity", ["7", None, unsafe()], ids=["text", "none", "a list"]
)
def test_a_wrong_id_in_data_gets_an_answer(identity: object) -> None:
    got = gives(ID.validate, identity)
    assert isinstance(got, Rejected)


@pytest.mark.parametrize("version", [0, -1, True, 1.0, "1", None])
def test_a_wrong_version_is_refused(version: object) -> None:
    node_made = the().Node(name="a")
    refused = refuses(DefinitionError, the().ONE.at, the().NODE, version, node_made)
    assert str(refused) == "sample.node: must have a version from 1"


def test_there_is_no_version_after_the_highest() -> None:
    last = gives(the().ONE.at, the().NODE, HIGHEST, the().Node(name="a"))
    node_made = the().Node(name="b")
    refused = refuses(DefinitionError, last.next, node_made)
    assert str(refused) == "sample.node: must have a version from 1"


@pytest.mark.parametrize(
    "record",
    [lambda: the().Tag(name="a"), lambda: {"name": "a"}, lambda: None],
    ids=["another class", "a dictionary", "none"],
)
def test_what_is_no_record_of_it_is_refused(record: object) -> None:
    record = record()
    first = gives(the().ONE.at, the().NODE, 1, the().Node(name="a"))
    for make in (
        lambda: partial(the().ONE.at, the().NODE, 1, record),
        lambda: partial(first.next, record),
    ):
        refused = refuses(DefinitionError, make())
        assert str(refused) == "sample.node: must have a record of this DocType"


@pytest.mark.parametrize(
    ("made_with", "given"),
    [
        (lambda: gives(schema_of, the().Node), {}),
        (
            lambda: gives(
                gives(schema_of, the().Node).extended, "hr", gives(schema_of, the().Tag)
            ),
            {"hr.name": "b"},
        ),
        (lambda: amount("1.0"), {}),
    ],
    ids=["without", "another", "only equal"],
)
def test_a_record_of_another_schema_is_refused(
    made_with: Schema, given: dict[str, str]
) -> None:
    made_with = made_with()
    full = gives(define, "sample.node", 1, the().Node, schema=amount("1.00")).doctype
    answer = gives(record_from, the().Node, {"name": "a", **given}, made_with)
    assert isinstance(answer, Accepted)
    ref = gives(Ref, full, SEVEN)
    refused = refuses(DefinitionError, ref.at, full, 1, answer.value)
    assert str(refused) == "sample.node: must have a record of this DocType"


def test_a_reference_to_another_doctype_is_refused() -> None:
    other = gives(Ref, the().TAG, SEVEN)
    node_made = the().Node(name="a")
    for make in (
        lambda: partial(other.expect, the().NODE),
        lambda: partial(other.at, the().NODE, 1, node_made),
    ):
        refused = refuses(DefinitionError, make())
        assert str(refused) == "sample.tag: must be a reference to sample.node"


@pytest.mark.parametrize("name", ["id", "version", "tenant"])
def test_data_says_nothing_about_what_stands_beside(name: str) -> None:
    answer = gives(record_from, the().Node, {"name": "a", name: 2})
    same = gives(eq, answer, gives(Rejected, (gives(UnknownField, name),)))
    assert same
    refused = refuses(RecordError, the().Node, **{"name": "a", name: 2})
    same_2 = gives(eq, refused.errors, (gives(UnknownField, name),))
    assert same_2


class Owner:
    """Something that is gone as soon as nobody holds it."""


def test_a_reference_to_something_gone_is_refused() -> None:
    gone = proxy(Owner())
    ref = gives(Ref, the().NODE, UUID(int=1))
    refused = refuses(DefinitionError, ref.at, the().NODE, 1, gone)
    assert str(refused) == "sample.node: must have a record of this DocType"
    refused_ = refuses(DefinitionError, define, gone, 1, the().Node)
    words = str(refused_)
    assert re.search("must be an owner and a name", words)


def test_it_shows_no_default_either() -> None:
    kind = gives(define, "sample.preset", 1, the().Preset).doctype
    one = gives(gives(Ref, kind, UUID(int=1)).at, kind, 1, the().Preset())
    got = gives(repr, one)
    assert "hidden words" not in got
    got_2 = gives(repr, one)
    assert "sample.preset" in got_2


def test_a_uuid_without_a_whole_number_is_no_id() -> None:
    uuid = UUID(int=1.5)
    refused = refuses(DefinitionError, Ref, the().NODE, uuid)
    assert str(refused) == "sample.node: must have a UUID as its ID"


def test_there_is_no_other_way_to_make_one() -> None:
    refused = refuses(DefinitionError, Snapshot)
    assert str(refused) == "snapshot: must be made by Ref.at"
    node_made = the().Node(name="a")
    refuses(TypeError, Snapshot, the().NODE, the().ONE, 1, node_made)


@cache
def declared() -> SimpleNamespace:
    """What the tests of this file share: ask by ``the``."""

    class Node(Record):
        name: Declared[str] = field(TextField(max_length=20))

    class Tag(Record):
        name: Declared[str] = field(TextField(max_length=20))

    class Counting(Record):
        count: Declared[int] = field(Counted(), default=1)

    node_ = define("sample.node", 1, Node).doctype

    tag_ = define("sample.tag", 1, Tag).doctype

    one_ = Ref(node_, SEVEN)

    class Price(Record):
        amount: Declared[Decimal] = field(DecimalField(max_digits=5, decimal_places=2))

    price_ = define("sample.price", 1, Price).doctype

    class Preset(Record):
        name: Declared[str] = field(TextField(max_length=20), default="hidden words")

    class Hollow(Snapshot[Node]):
        """A class built on it, whose constructor makes nothing."""

        def __init__(self) -> None:
            pass

    return SimpleNamespace(
        Node=Node,
        Tag=Tag,
        Counting=Counting,
        NODE=node_,
        TAG=tag_,
        ONE=one_,
        Price=Price,
        PRICE=price_,
        Preset=Preset,
        Hollow=Hollow,
    )


def the() -> SimpleNamespace:
    return gives(declared)


def test_a_snapshot_is_equal_only_to_its_own_class() -> None:
    real = gives(
        the().ONE.at, the().NODE, 1, gives(record_from, the().Node, {"name": "a"}).value
    )
    got = gives(Snapshot.__eq__, real, the().Hollow())
    assert got is False


def test_a_class_between_the_brackets_stays_that_class() -> None:
    written = gives(getitem, Ref, the().Node)
    parts = gives(get_args, written)
    assert parts == (the().Node,)


def test_equal_versions_in_objects_of_their_own() -> None:
    record = gives(record_from, the().Node, {"name": "a"}).value
    same = gives(
        eq,
        gives(the().ONE.at, the().NODE, int("1000"), record),
        gives(the().ONE.at, the().NODE, int("1000"), record),
    )
    assert same


def test_a_reference_fits_a_kind_with_an_equal_key() -> None:
    again = gives(define, anew("sample.node"), 1, the().Node).doctype
    got = gives(the().ONE.expect, again)
    assert got is again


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


def test_a_class_known_only_at_runtime_stands_between_the_brackets() -> None:
    written = gives(getitem, Ref, Record)
    assert written is not None


def test_what_define_gives_is_no_doctype() -> None:
    """A caller passes its ``.doctype`` (K06a)."""
    defined = gives(define, "sample.node", 1, the().Node)
    words = "DefinitionError: doctype: must be a DocType"
    ref = the().ONE
    node = gives(the().Node, name="a")
    for make in (
        partial(Ref, defined, SEVEN),
        partial(ref.expect, defined),
        partial(ref.at, defined, 1, node),
        partial(Lifecycle, defined, the().Node.name, start="a", moves=()),
        partial(NoLifecycle, defined),
    ):
        heard = said(make)
        assert heard == words


def test_a_record_class_without_a_hash_has_one_in_every_answer() -> None:
    def declare_unhashed() -> type[Record]:
        class Meta(type(Record)):
            __hash__ = None

        class Unhashed(Record, metaclass=Meta):
            name: Declared[str] = field(TextField(max_length=9), default="a")

        return Unhashed

    record = gives(declare_unhashed)
    doctype = gives(define, "sample.unhashed", 1, record).doctype
    ref = gives(Ref, doctype, SEVEN)
    value = gives(record)
    shot = gives(ref.at, doctype, 1, value)
    for one in (doctype, ref, shot, gives(NoLifecycle, doctype)):
        number = gives(hash, one)
        assert type(number) is int


@pytest.mark.parametrize("name", ["Node ", "\u212aid"])
def test_the_text_between_the_brackets_is_kept_as_written(name: str) -> None:
    written = gives(getitem, Ref, name)
    (part,) = written.__args__
    assert part.__forward_arg__ == name


class Like:
    """No text, but equal to one, and with its hash."""

    def __init__(self, data: str) -> None:
        self.data = data

    @override
    def __eq__(self, other: object) -> bool:
        return other == self.data

    @override
    def __hash__(self) -> int:
        return hash(self.data)


#: Two modules of one program, that know nothing of each other.
TWO_WRITERS = """
import sys
import types
from collections import UserString
from operator import getitem

from dotmac_core.declared import Declared, field
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record, schema_of
from dotmac_core.snapshot import Ref


class Like:
    def __init__(self, data):
        self.data = data

    def __eq__(self, other):
        return other == self.data

    def __hash__(self):
        return hash(self.data)


kind, name, first = sys.argv[1:]


class Meta(type):
    def __eq__(cls, other):
        return other is cls or other == name

    def __hash__(cls):
        return hash(name)


class ByStatement(metaclass=Meta):
    pass


ROADS = {
    "UserString": lambda: UserString(name),
    "Like": lambda: Like(name),
    "MappingProxyType": lambda: types.MappingProxyType(name),
    "new_class": lambda: types.new_class("Made", (), {"metaclass": Meta}),
    "metaclass": lambda: ByStatement,
}


def stranger():
    written = getitem(Ref, ROADS[kind]())
    Declared[written]
    Declared[written | None]
    print("made")


def ours():
    for written in (name, "Unrelated"):
        link = Link("sample.node", getitem(Ref, written))
        print(type(link.to).__name__, link.to)

        class Ours(Record):
            one: Declared[getitem(Ref, written)] = field(link)
            two: Declared[getitem(Ref, written) | None] = field(
                Nullable(link), default=None
            )

        print(*[member.name for member in schema_of(Ours).members])


for writer in (stranger, ours) if first == "stranger" else (ours, stranger):
    writer()
"""


@pytest.mark.parametrize("first", ["stranger", "ours"])
@pytest.mark.parametrize("name", ["x", "NewName"])
@pytest.mark.parametrize(
    "kind", ["UserString", "Like", "MappingProxyType", "new_class", "metaclass"]
)
def test_what_equals_a_text_disturbs_nobody(kind: str, name: str, first: str) -> None:
    """A fresh interpreter for each: Python keeps what is written for good."""
    done = subprocess.run(  # noqa: S603
        [sys.executable, "-B", "-c", TWO_WRITERS, kind, name, first],
        capture_output=True,
        text=True,
        check=False,
    )
    ours = [f"str {name}", "one two", "str Unrelated", "one two"]
    wanted = ["made", *ours] if first == "stranger" else [*ours, "made"]
    assert (done.returncode, done.stdout.splitlines()) == (0, wanted), done.stderr


def compared_by_more() -> type:
    """Give a class whose own class says what it is equal to."""

    class Meta(type):
        @override
        def __eq__(cls, other: object) -> bool:
            return other is cls

        __hash__ = type.__hash__

    class Compared(metaclass=Meta):
        pass

    return Compared


@pytest.mark.parametrize(
    "make",
    [
        lambda: the().Node,
        lambda: "Node",
        lambda: TypeVar("T"),
        lambda: ForwardRef("Node"),
        lambda: the().Node | the().Price,
        lambda: list["Node"],  # noqa: F821
        lambda: Callable[[int], str],
        lambda: Annotated[int, "a"],
        lambda: Literal["a"],
        lambda: Any,
        lambda: None,
        lambda: ...,
        lambda: ("Node",),
        lambda: 7,
        object,
        lambda: Record,
        compared_by_more,
    ],
)
def test_what_could_be_written_before_still_can(make: Callable[[], object]) -> None:
    given = make()
    written = gives(getitem, Ref, given)
    origin = gives(get_origin, written)
    assert origin is Ref


def test_each_writing_is_made_anew() -> None:
    first, second = gives(getitem, Ref, "Node"), gives(getitem, Ref, "Node")
    assert first is not second
    same = gives(eq, first, second)
    assert same is True
    one, two = gives(hash, first), gives(hash, second)
    assert one == two


@pytest.mark.parametrize(
    ("make", "parts"),
    [
        (lambda: "Node", lambda: (ForwardRef("Node"),)),
        (lambda: ("Node",), lambda: (ForwardRef("Node"),)),
        (lambda: None, lambda: (type(None),)),
        (lambda: the().Node, lambda: (the().Node,)),
        # Each part is read, and what is no tuple is one part.
        (lambda: ("Node", None), lambda: (ForwardRef("Node"), type(None))),
        (lambda: ["Node"], lambda: (["Node"],)),
    ],
    ids=["a name", "a name with a comma", "none", "a class", "two parts", "a list"],
)
def test_what_stands_between_the_brackets_is_read_as_before(
    make: Callable[[], object], parts: Callable[[], object]
) -> None:
    written = gives(getitem, Ref, make())
    found = gives(get_args, written)
    wanted = parts()
    assert found == wanted


def test_a_ref_is_what_it_was_to_those_who_read_types() -> None:
    later = gives(getitem, Ref, "Price")

    class Read:
        to: later
        both: later | None

    hints = gives(get_type_hints, Read, localns={"Price": the().Price})
    wanted = gives(getitem, Ref, the().Price)
    assert hints["to"] == wanted
    assert hints["both"] == wanted | None
    generic = gives(getitem, Ref, TypeVar("T"))
    filled = gives(getitem, generic, the().Price)
    same = gives(eq, filled, wanted)
    assert same is True
    for again_made in (copy.copy(wanted), copy.deepcopy(wanted)):
        assert again_made == wanted
    # A name between quotes holds compiled code and can't be pickled, as before.
    written = gives(getitem, Ref, Record)
    loaded = gives(pickle.loads, gives(pickle.dumps, written))
    alike = gives(eq, loaded, written)
    assert alike is True
    made = gives(wanted, the().NODE, SEVEN)
    assert made == the().ONE


def test_a_reference_one_character_away_is_another() -> None:
    right = "s01.node_01"
    kind = gives(define, right, 1, the().Node).doctype
    ref = gives(Ref, kind, SEVEN)
    node = gives(the().Node, name="a")
    mine = gives(ref.at, kind, 1, node)
    wrong = []
    for near in filter(is_key, neighbours(right)):
        other = gives(define, near, 1, the().Node).doctype
        theirs = gives(Ref, other, SEVEN)
        answers = (
            said(ref.expect, other),
            said(ref.at, other, 1, node),
            said(theirs.expect, kind),
        )
        if not all(answer.startswith("DefinitionError: ") for answer in answers):
            wrong.append((near, "taken for it", answers))
        same = gives(eq, theirs, ref)
        both = gives(eq, gives(theirs.at, other, 1, node), mine)
        if same or both or read(theirs, "target") != near:
            wrong.append((near, "equal"))
    assert wrong == []


def test_a_name_between_the_brackets_one_character_away_is_another() -> None:
    right = gives(getitem, Ref, "Node_01")
    wrong = []
    for near in neighbours("Node_01"):
        answer = said(getitem, Ref, near)
        if answer == "made":
            if gives(eq, gives(getitem, Ref, near), right):
                wrong.append(near)
        elif not answer.startswith("SyntaxError: "):
            wrong.append(near)
    assert wrong == []


#: A module that writes its own text where Python fills it in, and one that does not.
BESIDE_TYPING = """
import sys
from typing import Annotated, List, Optional, TypeVar, get_type_hints

from dotmac_core.snapshot import Ref


class Word(str):
    pass


class Price:
    pass


FORMS = {
    "Optional": lambda written: Optional[written],
    "List": lambda written: List[written],
    "Annotated": lambda written: Annotated[written, "a"],
}
form, first = sys.argv[1:]


def stranger():
    FORMS[form](Ref[TypeVar("T")][Word("Price")])
    print("made")


def ours():
    class Ours:
        one: FORMS[form](Ref["Price"])

    hints = get_type_hints(Ours, localns={"Price": Price}, include_extras=True)
    print(hints["one"] == FORMS[form](Ref[Price]))


for writer in (stranger, ours) if first == "stranger" else (ours, stranger):
    writer()
"""


@pytest.mark.parametrize("first", ["stranger", "ours"])
@pytest.mark.parametrize("form", ["Optional", "List", "Annotated"])
def test_what_typing_keeps_still_reads_for_the_next(form: str, first: str) -> None:
    done = subprocess.run(  # noqa: S603
        [sys.executable, "-B", "-c", BESIDE_TYPING, form, first],
        capture_output=True,
        text=True,
        check=False,
    )
    wanted = ["made", "True"] if first == "stranger" else ["True", "made"]
    assert (done.returncode, done.stdout.splitlines()) == (0, wanted), done.stderr


def test_what_only_has_a_key_is_no_doctype() -> None:
    like = SimpleNamespace(key="sample.node")
    node = gives(the().Node, name="a")
    words = "DefinitionError: doctype: must be a DocType"
    answer = said(the().ONE.expect, like)
    assert answer == words
    answer = said(the().ONE.at, like, 1, node)
    assert answer == words


def test_a_snapshot_is_not_its_reference() -> None:
    node = gives(the().Node, name="a")
    snapshot = gives(the().ONE.at, the().NODE, 1, node)
    ref = read(snapshot, "ref")
    for one, two in ((snapshot, ref), (ref, snapshot)):
        same = gives(eq, one, two)
        assert same is False


def test_a_ref_beside_a_name_is_refused_when_it_runs() -> None:
    written = gives(getitem, Ref, the().Node)
    answer = said(or_, written, "Later")
    assert answer.startswith("TypeError: ")


class OwnTuple(tuple):
    """A tuple of another class than ``tuple``."""

    __slots__ = ()


@pytest.mark.parametrize("count", [0, 1, 2])
@pytest.mark.parametrize("kind", ["plain subclass", "named"])
def test_a_tuple_of_its_own_class_is_one_part(kind: str, count: int) -> None:
    node = the().Node
    if kind == "named":
        named = namedtuple("Named", ["a", "b"][:count])  # noqa: PYI024  # its class counts
        item = gives(named, *[node] * count)
    else:
        item = gives(OwnTuple, [node] * count)
    written = gives(getitem, Ref, item)
    parts = gives(get_args, written)
    assert len(parts) == 1
    assert parts[0] is item
    answer = said(Link, "sample.node", written)
    assert answer == "DefinitionError: sample.node: must be written as Ref[...]"
