"""The small world of K06b: several records side by side (DEC-023)."""

import operator
from decimal import Decimal
from itertools import permutations, product
from uuid import UUID

from fixed import gives, said

from dotmac_core.decimal_field import DecimalField
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.fields import Accepted
from dotmac_core.integer_field import HIGHEST, IntegerField
from dotmac_core.record import record_from
from dotmac_core.schema import Member, Record, Schema, schema_of
from dotmac_core.snapshot import BESIDE, ID, Ref, Snapshot
from dotmac_core.text_field import TextField
from dotmac_core.uuid_field import UuidField

TWO_PLACES = DecimalField(max_digits=5, decimal_places=2)


class Node(Record):
    name: Declared[str] = field(TextField(max_length=20))


class Twin(Record):
    name: Declared[str] = field(TextField(max_length=20))


class Triple(Record):
    first: Declared[Decimal] = field(TWO_PLACES, default=Decimal("1.00"))
    middle: Declared[Decimal] = field(TWO_PLACES, default=Decimal("2.00"))
    last: Declared[Decimal] = field(TWO_PLACES, default=Decimal("3.00"))


#: Two owners, each with a ``node``; names that begin alike.
KINDS = {
    key: define(key, 1, Node).doctype
    for key in ("sample.node", "sample.tag", "other.node", "sample.node2")
}
IDS = (UUID(int=0), UUID(int=1), UUID(int=2**128 - 1))
VERSIONS = (1, 2, HIGHEST)
NO_VERSION = (0, -1, True, 1.0, "1", None, HIGHEST + 1)
VALUES = ("1.00", "2.00", "3.00")


def refusal(subject: str, rule: str) -> str:
    return f"DefinitionError: {subject}: {rule}"


def holds(
    one: object, doctype: object, ref: object, version: int, record: object
) -> None:
    """Look at a snapshot part by part: ``1 == True`` must not pass."""
    assert type(one) is Snapshot
    assert one.doctype is doctype
    assert one.ref is ref
    assert (type(one.version), one.version) == (int, version)
    assert one.record is record


def referred(key: str, identity: UUID, doctype: object = None) -> Ref:
    """Refer to a record and look at both parts of the reference."""
    ref = gives(Ref, doctype or KINDS[key], identity)
    assert type(ref) is Ref
    assert (type(ref.target), ref.target) == (str, key)
    assert ref.id is identity
    return ref


def beside() -> None:
    """What stands beside a record is described once, and hands on these parts."""
    assert (type(ID.name), ID.name) == (str, "id")
    assert type(ID.field) is UuidField
    assert (type(BESIDE.name), BESIDE.name) == (str, "Snapshot")
    names = [(type(member.name), member.name) for member in BESIDE.members]
    assert names == [(str, "id"), (str, "version")]
    assert BESIDE.members[0] is ID
    version = BESIDE.members[1].field
    assert type(version) is IntegerField
    assert (type(version.minimum), version.minimum) == (int, 1)


def references() -> None:
    """Every ID, under every DocType, asked of every DocType."""
    for key, identity in product(KINDS, IDS):
        ref = referred(key, identity)
        for asked, doctype in KINDS.items():
            if asked == key:
                assert gives(ref.expect, doctype) is doctype
                for version in VERSIONS:
                    record = gives(Node, name="secretvalue")
                    one = gives(ref.at, doctype, version, record)
                    holds(one, doctype, ref, version, record)
                    shown = gives(repr, one)
                    assert "secretvalue" not in shown, shown
            else:
                words = refusal(key, f"must be a reference to {asked}")
                assert said(ref.expect, doctype) == words, (key, asked)
                record = gives(Node, name="a")
                assert said(ref.at, doctype, 1, record) == words, (key, asked)


def equal_but_apart() -> None:
    """Equal references and DocTypes made apart: each is held as the object it is."""
    for key, identity in product(KINDS, IDS):
        twin = gives(define, key, 1, Node).doctype
        refs = [referred(key, identity), referred(key, UUID(int=identity.int))]
        for ref, doctype in product(refs, (KINDS[key], twin, KINDS[key])):
            assert gives(ref.expect, doctype) is doctype
            record = gives(Node, name="a")
            holds(gives(ref.at, doctype, 1, record), doctype, ref, 1, record)


def refusals() -> None:
    """What may not be an ID, a version or a record, for every DocType."""
    for key, doctype in KINDS.items():
        for bad in ("x", 7, None, object()):
            words = refusal(key, "must have a UUID as its ID")
            assert said(Ref, doctype, bad) == words, (key, bad)
        ref = gives(Ref, doctype, IDS[1])
        # Equal to the ID just accepted, and no ID all the same.
        unsafe = UUID(int=IDS[1].int, is_safe=[])
        words = refusal(key, "must have a UUID as its ID")
        assert said(Ref, doctype, unsafe) == words, key
        record = gives(Node, name="a")
        for bad in NO_VERSION:
            words = refusal(key, "must have a version from 1")
            assert said(ref.at, doctype, bad, record) == words, (key, bad)
        for bad in (gives(Twin, name="a"), {"name": "a"}, None):
            words = refusal(key, "must have a record of this DocType")
            assert said(ref.at, doctype, 1, bad) == words, (key, bad)
    assert said(Snapshot) == refusal("snapshot", "must be made by Ref.at")


def advancing() -> None:
    """Three records advanced in every order, with what was made kept as it was."""
    lines = (
        ("sample.node", IDS[0]),
        ("sample.node", IDS[1]),
        ("other.node", IDS[0]),
    )
    for order in permutations(range(3)):
        refs = [referred(key, identity) for key, identity in lines]
        made = []
        current = []
        for number, ref in enumerate(refs):
            doctype = KINDS[lines[number][0]]
            record = gives(Node, name=f"{number}.1")
            current.append(gives(ref.at, doctype, 1, record))
            made.append((current[number], number, 1, record))
        versions = [1, 1, 1]
        for turn, number in enumerate(order * 2):
            versions[number] += 1
            if turn == 2:
                # A refused step changes nothing.
                words = refusal(lines[number][0], "must have a record of this DocType")
                bad = gives(Twin, name="a")
                assert said(current[number].next, bad) == words, (order, turn)
            # The same snapshot, advanced twice, gives each record its own.
            before = current[number]
            for _ in range(2):
                record = gives(Node, name=f"{number}.{versions[number]}")
                current[number] = gives(before.next, record)
                made.append((current[number], number, versions[number], record))
            for one, which, version, kept in made:
                key = lines[which][0]
                holds(one, KINDS[key], refs[which], version, kept)
                assert kept.name == f"{which}.{version}", (order, turn, which)
    last = gives(
        gives(Ref, KINDS["sample.node"], IDS[2]).at,
        KINDS["sample.node"],
        HIGHEST,
        gives(Node, name="a"),
    )
    words = refusal("sample.node", "must have a version from 1")
    assert said(last.next, gives(Node, name="b")) == words


def comparing() -> None:
    """Snapshots alike but in one thing: each value, also only in how it is written."""
    records = [(VALUES, gives(Triple))]
    given = {
        name: Decimal(value)
        for name, value in zip(("first", "middle", "last"), VALUES, strict=True)
    }
    records.append((VALUES, gives(Triple, **given)))
    for place, name in enumerate(("first", "middle", "last")):
        number = VALUES[place][0]
        for other in (f"{number}.01", f"{number}.0"):
            written = (*VALUES[:place], other, *VALUES[place + 1 :])
            records.append((written, gives(Triple, **{name: Decimal(other)})))
    kinds = [
        ("sample.triple", 1),
        ("sample.triple", 2),
        ("other.triple", 1),
    ]
    all_of = []
    for key, revision in kinds:
        doctype = gives(define, key, revision, Triple).doctype
        for identity, version in product(IDS[:2], (1, 2)):
            ref = referred(key, identity, doctype)
            for written, record in records:
                told = (key, revision, identity, version, written)
                one = gives(ref.at, doctype, version, record)
                holds(one, doctype, ref, version, record)
                all_of.append((told, one))
    for (told, one), (other_told, other) in product(all_of, repeat=2):
        same = told == other_told
        assert gives(operator.eq, one, other) is same, (told, other_told)
        if same:
            assert gives(hash, one) == gives(hash, other), told
    ref = gives(Ref, KINDS["sample.node"], IDS[1])
    assert gives(operator.eq, ref, ref) is True
    for key, identity in product(KINDS, IDS):
        other_ref = gives(Ref, KINDS[key], identity)
        same = (key, identity) == ("sample.node", IDS[1])
        assert gives(operator.eq, ref, other_ref) is same, (key, identity)


def extended() -> None:
    """A record of the same class, with and without the extension."""
    part = Member(
        "size", DecimalField(max_digits=5, decimal_places=2), default=Decimal(1)
    )
    wide = gives(schema_of(Node).extended, "hr", Schema("Size", (part,)))
    plain = KINDS["sample.node"]
    other = gives(define, "sample.node", 2, Node, schema=wide).doctype
    narrow = gives(Node, name="a")
    built = gives(record_of, wide)
    words = refusal("sample.node", "must have a record of this DocType")
    for doctype, record, fits in (
        (plain, narrow, True),
        (other, built, True),
        (other, narrow, False),
        (plain, built, False),
    ):
        ref = gives(Ref, doctype, IDS[1])
        if fits:
            holds(gives(ref.at, doctype, 1, record), doctype, ref, 1, record)
        else:
            assert said(ref.at, doctype, 1, record) == words, doctype.revision


def record_of(schema: Schema) -> object:
    answer = record_from(Node, {"name": "a"}, schema)
    assert isinstance(answer, Accepted)
    return answer.value


def test_the_world_of_snapshots() -> None:
    beside()
    references()
    equal_but_apart()
    refusals()
    advancing()
    comparing()
    extended()
