"""The small world of K06b: several records side by side (DEC-023)."""

import importlib
import operator
from collections.abc import Callable
from copy import deepcopy
from decimal import Decimal
from enum import Enum
from functools import cache, partial
from itertools import cycle, permutations, product
from operator import eq, getitem
from types import SimpleNamespace
from typing import TYPE_CHECKING
from uuid import UUID, SafeUUID

from fixed import again, gives, namesake, read, said, told_apart

from dotmac_core.boolean_field import BooleanField
from dotmac_core.choice_field import ChoiceField
from dotmac_core.decimal_field import DecimalField
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import DocType, define
from dotmac_core.fields import Accepted
from dotmac_core.integer_field import HIGHEST, IntegerField
from dotmac_core.nullable import Nullable
from dotmac_core.record import record_from
from dotmac_core.schema import Member, Record, Schema, schema_of
from dotmac_core.snapshot import BESIDE, ID, Ref, Snapshot
from dotmac_core.text_field import TextField
from dotmac_core.uuid_field import UuidField


class Listed:
    """The shared list, loaded inside the test: loading it uses the program."""

    def __getattr__(self, name: str) -> object:
        """Give a name of the list; that it can't be loaded is a failed claim."""
        return getattr(gives(importlib.import_module, "lets_in"), name)


if TYPE_CHECKING:
    import lets_in
else:
    lets_in = Listed()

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
    ref = gives(Ref, doctype or the().KINDS[key], identity)
    assert type(ref) is Ref
    same = gives(eq, (type(read(ref, "target")), read(ref, "target")), (str, key))
    assert same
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
    for key, identity in product(the().KINDS, IDS):
        ref = referred(key, identity)
        for asked, doctype in the().KINDS.items():
            if asked == key:
                got = gives(ref.expect, doctype)
                assert got is doctype
                for version in VERSIONS:
                    record = gives(the().Node, name="secretvalue")
                    one = gives(ref.at, doctype, version, record)
                    holds(one, doctype, ref, version, record)
                    shown = gives(repr, one)
                    assert "secretvalue" not in shown, shown
            else:
                words = refusal(key, f"must be a reference to {asked}")
                heard = said(ref.expect, doctype)
                assert heard == words, (key, asked)
                record = gives(the().Node, name="a")
                heard_2 = said(ref.at, doctype, 1, record)
                assert heard_2 == words, (key, asked)


def equal_but_apart() -> None:
    """Equal references and DocTypes made apart: each is held as the object it is."""
    for key, identity in product(the().KINDS, IDS):
        twin = gives(define, key, 1, the().Node).doctype
        refs = [referred(key, identity), referred(key, UUID(int=identity.int))]
        for ref, doctype in product(refs, (the().KINDS[key], twin, the().KINDS[key])):
            got = gives(ref.expect, doctype)
            assert got is doctype
            record = gives(the().Node, name="a")
            holds(gives(ref.at, doctype, 1, record), doctype, ref, 1, record)


def refusals() -> None:
    """What may not be an ID, a version or a record, for every DocType."""
    record = gives(the().Node, name="a")
    for key, doctype in the().KINDS.items():
        ref = gives(Ref, doctype, IDS[1])
        # Equal to a good ID, and no ID all the same.
        unsafe = UUID(int=IDS[1].int, is_safe=[])
        words = refusal(key, "must have a UUID as its ID")
        for bad in ("x", 7, None, object(), [], {}, unsafe):
            again(words, partial(Ref, doctype, bad), partial(Ref, doctype, IDS[1]))
        good = partial(ref.at, doctype, 1, record)
        words = refusal(key, "must have a version from 1")
        for bad in (*NO_VERSION, [], {}):
            again(words, partial(ref.at, doctype, bad, record), good)
        words = refusal(key, "must have a record of this DocType")
        for bad in (gives(the().Twin, name="a"), {"name": "a"}, None, []):
            again(words, partial(ref.at, doctype, 1, bad), good)
        for asked, other in the().KINDS.items():
            if asked != key:
                words = refusal(key, f"must be a reference to {asked}")
                again(words, partial(ref.expect, other), partial(ref.expect, doctype))
                again(words, partial(ref.at, other, 1, record), good)
        words = refusal("doctype", "must be a DocType")
        for bad in (None, "sample.node", [], the().Node):
            again(words, partial(Ref, bad, IDS[1]), partial(Ref, doctype, IDS[1]))
            again(words, partial(ref.expect, bad), partial(ref.expect, doctype))
            again(words, partial(ref.at, bad, 1, record), good)
        one = gives(ref.at, doctype, 1, record)
        words = refusal(key, "must have a record of this DocType")
        for bad in (gives(the().Twin, name="a"), None, []):
            again(words, partial(one.next, bad), partial(one.next, record))
        words = refusal("snapshot", "must be made by Ref.at")
        again(words, partial(Snapshot), good)


def two_wrong() -> None:
    """Two parts wrong at once end in the words of one of them, and nothing else."""
    node = the().KINDS["sample.node"]
    ref = gives(Ref, node, IDS[1])
    other = the().KINDS["sample.tag"]
    record = gives(the().Node, name="a")
    records = (gives(the().Twin, name="a"), {"name": "a"}, None, [])
    versions = (*NO_VERSION, [], {})
    none = refusal("doctype", "must be a DocType")
    for bad in (None, "sample.node", [], the().Node):
        for version in (1, *versions):
            for value in (record, *records):
                call = partial(ref.at, bad, version, value)
                heard = said(call)
                assert heard == none, (bad, version, value)
        for identity in ("x", 7, None, []):
            heard_2 = said(partial(Ref, bad, identity))
            assert heard_2 == none, (bad, identity)
    wrong_ref = refusal("sample.node", "must be a reference to sample.tag")
    wrong_version = refusal("sample.node", "must have a version from 1")
    wrong_record = refusal("sample.node", "must have a record of this DocType")
    # Which of the two is told first isn't promised.
    other_version = refusal("sample.tag", "must have a version from 1")
    other_record = refusal("sample.tag", "must have a record of this DocType")
    for version in versions:
        answer = said(partial(ref.at, other, version, record))
        assert answer in (wrong_ref, other_version), version
        for value in records:
            answer = said(partial(ref.at, node, version, value))
            assert answer in (wrong_version, wrong_record), (version, value)
    for value in records:
        answer = said(partial(ref.at, other, 1, value))
        assert answer in (wrong_ref, other_record), value
    last = gives(ref.at, node, HIGHEST, record)
    for value in records:
        answer = said(partial(last.next, value))
        assert answer in (wrong_version, wrong_record), value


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
            doctype = the().KINDS[lines[number][0]]
            record = gives(the().Node, name=f"{number}.1")
            current.append(gives(ref.at, doctype, 1, record))
            made.append((current[number], number, 1, record))
        versions = [1, 1, 1]
        for turn, number in enumerate(order * 2):
            versions[number] += 1
            if turn == 2:
                # A refused step changes nothing.
                words = refusal(lines[number][0], "must have a record of this DocType")
                bad = gives(the().Twin, name="a")
                heard = said(current[number].next, bad)
                assert heard == words, (order, turn)
            # The same snapshot, advanced twice, gives each record its own.
            before = current[number]
            for _ in range(2):
                record = gives(the().Node, name=f"{number}.{versions[number]}")
                current[number] = gives(before.next, record)
                made.append((current[number], number, versions[number], record))
            for one, which, version, kept in made:
                key = lines[which][0]
                holds(one, the().KINDS[key], refs[which], version, kept)
                assert kept.name == f"{which}.{version}", (order, turn, which)
    last = gives(
        gives(Ref, the().KINDS["sample.node"], IDS[2]).at,
        the().KINDS["sample.node"],
        HIGHEST,
        gives(the().Node, name="a"),
    )
    words = refusal("sample.node", "must have a version from 1")
    record = gives(the().Node, name="b")
    first = gives(last.ref.at, last.doctype, 1, record)
    again(words, partial(last.next, record), partial(first.next, record))


def comparing() -> None:
    """Snapshots alike but in one thing: each value, also only in how it is written."""
    records = [(VALUES, gives(the().Triple))]
    given = {
        name: Decimal(value)
        for name, value in zip(("first", "middle", "last"), VALUES, strict=True)
    }
    records.append((VALUES, gives(the().Triple, **given)))
    for place, name in enumerate(("first", "middle", "last")):
        number = VALUES[place][0]
        for other in (f"{number}.01", f"{number}.0"):
            written = (*VALUES[:place], other, *VALUES[place + 1 :])
            records.append((written, gives(the().Triple, **{name: Decimal(other)})))
    kinds = [
        ("sample.triple", 1),
        ("sample.triple", 2),
        ("other.triple", 1),
    ]
    all_of = []
    for key, revision in kinds:
        doctype = gives(define, key, revision, the().Triple).doctype
        for identity, version in product(IDS[:2], (1, 2)):
            ref = referred(key, identity, doctype)
            for written, record in records:
                told = (key, revision, identity, version, written)
                one = gives(ref.at, doctype, version, record)
                holds(one, doctype, ref, version, record)
                all_of.append((told, one))
    for (told, one), (other_told, other) in product(all_of, repeat=2):
        same = told == other_told
        same_2 = gives(operator.eq, one, other)
        assert same_2 is same, (told, other_told)
        if same:
            got = gives(hash, one)
            got_2 = gives(hash, other)
            assert got == got_2, told
    ref = gives(Ref, the().KINDS["sample.node"], IDS[1])
    same_3 = gives(operator.eq, ref, ref)
    assert same_3 is True
    for key, identity in product(the().KINDS, IDS):
        other_ref = gives(Ref, the().KINDS[key], identity)
        same = (key, identity) == ("sample.node", IDS[1])
        same_4 = gives(operator.eq, ref, other_ref)
        assert same_4 is same, (key, identity)


def parts() -> None:
    """Exactly one part different, for every part of a reference and a snapshot."""

    def refer(key: str, identity: int) -> Ref:
        return gives(Ref, the().KINDS[key], UUID(int=identity))

    cases = [(key, 1) for key in the().KINDS] + [("sample.node", 2)]
    told_apart(*((refer(*case), refer(*case)) for case in cases))
    node = the().KINDS["sample.node"]
    later = gives(define, "sample.node", 2, the().Node).doctype
    record = gives(the().Node, name="point")
    other = gives(the().Node, name="points")

    def snapshot(doctype: object, identity: int, version: int, value: object) -> object:
        ref = gives(Ref, doctype, UUID(int=identity))
        return gives(ref.at, doctype, version, value)

    changed = (
        (node, 1, 1, record),
        (later, 1, 1, record),
        (node, 2, 1, record),
        (node, 1, 2, record),
        (node, 1, 1, other),
        # Far apart, and alike in the lower 32 bits.
        (node, 1, 2**32 + 1, record),
        (node, 1, 2**32 + 2, record),
        # The same key, revision and values, of another class of record.
        (
            gives(define, "sample.node", 1, the().Twin).doctype,
            1,
            1,
            gives(the().Twin, name="point"),
        ),
    )
    told_apart(*((snapshot(*case), snapshot(*case)) for case in changed))


def extended() -> None:
    """A record of the same class, with and without the extension."""
    part = gives(
        Member,
        "size",
        gives(DecimalField, max_digits=5, decimal_places=2),
        default=Decimal(1),
    )
    wide = gives(
        gives(schema_of, the().Node).extended, "hr", gives(Schema, "Size", (part,))
    )
    plain = the().KINDS["sample.node"]
    other = gives(define, "sample.node", 2, the().Node, schema=wide).doctype
    narrow = gives(the().Node, name="a")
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
            # The very same record, twice and after one that fits.
            fitting = narrow if doctype is plain else built
            again(
                words,
                partial(ref.at, doctype, 1, record),
                partial(ref.at, doctype, 1, fitting),
            )


class Odd(Enum):
    """Choices that can't be hashed."""

    A = "a"
    B = "b"

    def __eq__(self, other: object) -> bool:
        return self is other

    __hash__ = None


def added_values() -> None:
    """Own and added values: each alone tells two snapshots and two records apart."""
    names = ("first", "middle", "last")
    members = tuple(gives(Member, name, the().ODD, default=Odd.A) for name in names)
    wide = gives(
        gives(schema_of, the().Held).extended, "hr", gives(Schema, "Added", members)
    )
    doctype = gives(define, "sample.held", 1, the().Held, schema=wide).doctype
    ref = gives(Ref, doctype, IDS[1])

    def pair(changed: str | None) -> tuple[object, object]:
        data = {} if changed is None else {changed: Odd.B}
        made = []
        for _ in range(2):
            answer = gives(record_from, the().Held, data, wide)
            assert type(answer) is Accepted, answer
            made.append(answer.value)
        return tuple(made)

    keys = (None, *names, *(f"hr.{name}" for name in names))
    records = [pair(key) for key in keys]
    # A record with such a choice has no hash of its own: only compare them.
    told_apart(*records, hashed=False)
    told_apart(
        *(tuple(gives(ref.at, doctype, 1, one) for one in two) for two in records)
    )


def extensions() -> None:
    """DocTypes of one key that differ only in what was added to them."""
    added = [()]
    named = (("a",), ("b",), ("a", "b"), ("a", "b", "c"), ("a", "b", "d"))
    added.extend(
        tuple(gives(Member, name, the().ODD, default=Odd.A) for name in names)
        for names in named
    )
    added.append((gives(Member, "a", the().ODD, default=Odd.B),))

    def kind(members: tuple) -> object:
        wide = gives(schema_of, the().Held)
        if members:
            part = gives(Schema, "Added", members)
            wide = gives(wide.extended, "hr", part)
        return gives(define, "sample.held", 1, the().Held, schema=wide).doctype

    told_apart(*((kind(one), kind(one)) for one in added))


def namesakes() -> None:
    """A class that only has the name of the needed one is another class."""
    node = the().KINDS["sample.node"]
    ref = gives(Ref, node, IDS[1])
    record = gives(the().Node, name="a")
    one = gives(ref.at, node, 1, record)
    parts = {"doctype": node, "ref": ref, "version": 1, "record": record}
    other = type("Snapshot", (), parts)()
    same = gives(operator.eq, one, other)
    assert same is False
    same_2 = gives(operator.ne, one, other)
    assert same_2 is True
    words = refusal("Ref", "must be written with a record class or its name")
    text = type("str", (str,), {})("Node")
    again(words, partial(getitem, Ref, text), partial(getitem, Ref, "Node"))


def other_classes() -> None:
    """Where the exact class is asked for, a class of the same name is another."""
    doctype = the().KINDS["sample.node"]
    ref = gives(Ref, doctype, IDS[1])
    record = gives(the().Node, name="a")
    one = gives(ref.at, doctype, 1, record)
    other = gives(namesake, Snapshot)
    same = gives(operator.eq, one, other)
    assert same is False
    same_2 = gives(operator.ne, one, other)
    assert same_2 is True
    kind, identity = namesake(DocType), namesake(UUID)
    none = refusal("doctype", "must be a DocType")
    heard = said(Ref, kind, IDS[1])
    assert heard == none
    heard_2 = said(ref.expect, kind)
    assert heard_2 == none
    heard_3 = said(ref.at, kind, 1, record)
    assert heard_3 == none
    words = refusal("sample.node", "must have a UUID as its ID")
    heard_4 = said(Ref, doctype, identity)
    assert heard_4 == words
    words = refusal("sample.node", "must have a version from 1")
    heard_5 = said(ref.at, doctype, namesake(int), record)
    assert heard_5 == words
    words = refusal("sample.node", "must have a record of this DocType")
    heard_6 = said(ref.at, doctype, 1, namesake(the().Node))
    assert heard_6 == words
    heard_7 = said(one.next, namesake(the().Node))
    assert heard_7 == words
    # What only has the name of the text class is not taken for a text.
    got = gives(getitem, Ref, namesake(str))
    assert got is not None

    class Claims:
        """What only claims to be a text, and can be called as a type can."""

        @property
        def __class__(self) -> type:
            return str

        def __call__(self) -> None:
            pass

    # It is left to Python, whatever Python then says of it.
    heard_8 = said(getitem, Ref, Claims())
    assert not heard_8.startswith("DefinitionError: ")


def apart_schemas() -> None:
    """A schema that is equal is the same one, and so are DocTypes made with it."""
    own = gives(schema_of, the().Node)
    plain = the().KINDS["sample.node"]
    fresh = gives(Schema, own.name, own.members)
    other = gives(define, "sample.node", 1, the().Node, schema=fresh).doctype
    same = gives(operator.eq, plain, other)
    assert same is True
    narrow = gives(the().Node, name="a")
    made = gives(
        record_from, the().Node, {"name": "a"}, gives(Schema, own.name, own.members)
    )
    assert type(made) is Accepted
    snapshots = []
    for doctype, record in product((plain, other), (narrow, made.value)):
        ref = gives(Ref, doctype, IDS[1])
        one = gives(ref.at, doctype, 1, record)
        holds(one, doctype, ref, 1, record)
        holds(gives(one.next, record), doctype, ref, 2, record)
        snapshots.append(one)
    for one, two in product(snapshots, repeat=2):
        same_2 = gives(operator.eq, one, two)
        assert same_2 is True
        got = gives(hash, one)
        got_2 = gives(hash, two)
        assert got == got_2
        held = {one: 7}
        got_3 = gives(held.get, two)
        assert got_3 == 7


class Blank(Enum):
    """Choices that count as false."""

    A = ""
    B = 0

    def __bool__(self) -> bool:
        return False


def empty_values() -> None:
    """Zero, a false choice, false, nothing and two writings of zero all differ."""
    empty = (
        {},
        {"number": 0},
        {"other": 0},
        {"second": False},
        {"choice": Blank.A},
        {"choice": Blank.B},
        {"flag": False},
        {"amount": Decimal(0)},
        {"amount": Decimal("0.00")},
        {"number": 0, "choice": Blank.A},
        {"number": 0, "flag": False},
        {"choice": Blank.A, "flag": False},
        {"number": 0, "choice": Blank.B, "flag": False, "amount": Decimal(0)},
    )
    doctype = gives(define, "sample.row", 1, the().Row).doctype
    ref = gives(Ref, doctype, IDS[1])

    def snapshot(data: dict) -> object:
        answer = gives(record_from, the().Row, data)
        assert type(answer) is Accepted, data
        return gives(ref.at, doctype, 1, answer.value)

    told_apart(*((snapshot(data), snapshot(data)) for data in empty))
    # Whether nothing was said or left out doesn't count.
    said_nothing = dict.fromkeys(
        ("number", "choice", "flag", "amount", "other", "second")
    )
    one, two = snapshot({}), snapshot(said_nothing)
    same = gives(operator.eq, one, two)
    assert same is True
    got = gives(hash, one)
    got_2 = gives(hash, two)
    assert got == got_2


def shaped(
    *members: Member, form: str = "extended"
) -> tuple[object, Callable[[dict], object]]:
    """A DocType of the list's record class with these added, and its records."""
    record = lets_in.node()
    part = gives(Schema, "Added", members)
    wide = gives(gives(schema_of, record).extended, form, part)
    doctype = gives(define, "sample.node", 1, record, schema=wide).doctype

    def make(data: dict) -> object:
        answer = gives(record_from, record, data, wide)
        assert type(answer) is Accepted, data
        return answer.value

    return doctype, make


def pairs_of(doctype: object, records: list) -> list[tuple[object, object]]:
    """For each pair of records made apart, a snapshot of each through its own ref."""
    one, two = (gives(Ref, doctype, UUID(int=1)) for _ in range(2))
    return [
        (gives(one.at, doctype, 1, first), gives(two.at, doctype, 1, second))
        for first, second in records
    ]


def field_for(value: object) -> tuple[str, object]:
    """The one field, among those of every class, that this value goes into."""
    kind = str if value is None else type(value)
    if kind is Ref:  # written with its brackets, which a link does
        return "reference", gives(Nullable, gives(lets_in.links)["class"])
    return f"{kind.__name__}_{id(kind)}", gives(lets_in.holding, value)


def crossed_values() -> None:
    """Every value of the list, and every choice of its states.

    A field takes values of one class, so there is a field for each class.
    """
    # The same class and form, built otherwise: equal as ``is_same`` says.
    twin = "a tuple of two equal points"
    states = gives(lets_in.states).values()
    choices = list({id(one): one for group in states for one in group}.values())
    references = list(gives(lets_in.refs).values())
    values = [one for name, one in lets_in.VALUES.items() if name != twin]
    assert len(values) > 30
    assert len(choices) > 15
    assert len(references) == len(lets_in.IDS)
    values += choices + references
    fields = dict(field_for(one) for one in values)
    members = tuple(
        (gives(Member, name, kind, default=None) for name, kind in fields.items())
    )
    doctype, make = shaped(*members)

    def record(value: object) -> object:
        return make({f"extended.{field_for(value)[0]}": value})

    told_apart(
        *pairs_of(
            doctype, [(record(one), record(gives(deepcopy, one))) for one in values]
        )
    )
    one = record(lets_in.VALUES["a tuple of one point twice"])
    other = record(lets_in.VALUES[twin])
    told_apart(*pairs_of(doctype, [(one, other)]))


def crossed_kinds() -> None:
    """A field of every kind of the list, also an allowed one, with what it takes."""
    kinds = [
        (name, make(), taken) for name, (make, taken, _no) in lets_in.KINDS.items()
    ]
    allowed = gives(lets_in.allowed_kinds)
    for one, given in zip(allowed, ({}, {"most": 3}), strict=True):
        built = gives(one.build, given, null=False)
        assert type(built) is Accepted, built
        kinds += [(read(one, "code"), built.value, "abc")]
    links = gives(lets_in.links)
    reference = gives(lets_in.refs)["one"]
    kinds += [(name, link, reference) for name, link in links.items()]
    assert len(kinds) == len(lets_in.KINDS) + len(allowed) + len(links)
    seen = 0
    for _name, kind, taken in kinds:
        doctype, make = shaped(gives(Member, "v", gives(Nullable, kind), default=None))
        records = [
            (make({}), make({"extended.v": None})),
            (make({"extended.v": taken}), make({"extended.v": gives(deepcopy, taken)})),
        ]
        told_apart(*pairs_of(doctype, records))
        seen += 1
    assert seen == len(kinds)


@cache
def declared() -> SimpleNamespace:
    """What the tests of this file share: ask by ``the``."""

    two_places_ = DecimalField(max_digits=5, decimal_places=2)

    class Node(Record):
        name: Declared[str] = field(TextField(max_length=20))

    class Twin(Record):
        name: Declared[str] = field(TextField(max_length=20))

    class Triple(Record):
        first: Declared[Decimal] = field(two_places_, default=Decimal("1.00"))
        middle: Declared[Decimal] = field(two_places_, default=Decimal("2.00"))
        last: Declared[Decimal] = field(two_places_, default=Decimal("3.00"))

    #: Two owners, each with a ``node``; names that begin alike.
    kinds_ = {
        key: define(key, 1, Node).doctype
        for key in (
            "sample.node",
            "sample.tag",
            "other.node",
            # Owners and names that begin alike, longer and shorter.
            "sample.node2",
            "crm.point",
            "crm.points",
            "crmplus.point",
            "sample.seek",
            "sample.seeker",
            # In case only, and alike at the end.
            "CRM.point",
            "crm.checkpoint",
            # One key that ends in another whole one.
            "xsample.node",
        )
    }

    odd_ = ChoiceField(choices=Odd)

    class Held(Record):
        first: Declared[Odd] = field(odd_, default=Odd.A)
        middle: Declared[Odd] = field(odd_, default=Odd.A)
        last: Declared[Odd] = field(odd_, default=Odd.A)

    class Row(Record):
        number: Declared[int | None] = field(Nullable(IntegerField()), default=None)
        choice: Declared[Blank | None] = field(
            Nullable(ChoiceField(choices=Blank)), default=None
        )
        flag: Declared[bool | None] = field(Nullable(BooleanField()), default=None)
        amount: Declared[Decimal | None] = field(Nullable(two_places_), default=None)
        other: Declared[int | None] = field(Nullable(IntegerField()), default=None)
        second: Declared[bool | None] = field(Nullable(BooleanField()), default=None)

    class Owned(Record):
        """A record's own field under each name that it may have."""

        name: Declared[str] = field(TextField(max_length=3), default="a")
        id: Declared[str] = field(TextField(max_length=3), default="a")
        a_b: Declared[str] = field(TextField(max_length=3), default="a")
        a1: Declared[str] = field(TextField(max_length=3), default="a")

    return SimpleNamespace(
        TWO_PLACES=two_places_,
        Node=Node,
        Twin=Twin,
        Triple=Triple,
        KINDS=kinds_,
        ODD=odd_,
        Held=Held,
        Row=Row,
        Owned=Owned,
    )


def the() -> SimpleNamespace:
    return gives(declared)


def crossed_names() -> None:
    """One value different, under every name and source that a field may have."""
    names = dict.fromkeys(
        (*lets_in.FIELD_NAMES, *lets_in.ADDED_ONLY, *lets_in.LIKE_NAMES)
    )
    sources = dict.fromkeys((*lets_in.SOURCES, *lets_in.LIKE_SOURCES))
    text = gives(TextField, max_length=3)
    record = lets_in.node()
    wide = gives(schema_of, record)
    for source in sources:
        members = tuple(gives(Member, name, text, default="a") for name in names)
        wide = gives(wide.extended, source, gives(Schema, "Added", members))
    doctype = gives(define, "sample.node", 1, record, schema=wide).doctype
    # Each name once, each source once: every name and every source is met.
    keys = [
        f"{source}.{name}" for source, name in zip(cycle(sources), names, strict=False)
    ]
    keys += [f"{source}.id" for source in sources]
    keys = [None, "name", *dict.fromkeys(keys)]
    records = []
    for key in keys:
        data = {} if key is None else {key: "b"}
        made = [gives(record_from, record, data, wide) for _ in range(2)]
        records.append(tuple(one.value for one in made))
    assert len(records) > len(names) + len(sources) - 2
    told_apart(*pairs_of(doctype, records))
    owned = [one for one in lets_in.FIELD_NAMES if one != "class"]
    assert owned == ["name", "id", "a_b", "a1"]
    doctype = gives(define, "sample.owned", 1, the().Owned).doctype
    changed = [{}, *({name: "b"} for name in owned)]
    told_apart(
        *pairs_of(
            doctype,
            [(gives(the().Owned, **one), gives(the().Owned, **one)) for one in changed],
        )
    )


def crossed_forms() -> None:
    """Every DocType of one key, on both sides, and what each takes."""
    first, second = gives(lets_in.doctypes), gives(lets_in.doctypes)
    assert len(first) == len(second) > 9
    plain = ("plain", "revision 2", "revision 9", "revision 10")
    shapes = {name: "plain" if name in plain else name for name in first}

    def made(doctype: object) -> object:
        return gives(record_from, doctype.record, {}, doctype.schema).value

    refs = {name: gives(Ref, one, UUID(int=1)) for name, one in first.items()}
    snapshots = [
        tuple(
            gives(refs[name].at, forms[name], 1, made(forms[name]))
            for forms in (first, second)
        )
        for name in first
    ]
    told_apart(*snapshots)
    for (name, ref), (other, doctype) in product(refs.items(), second.items()):
        got = gives(ref.expect, doctype)
        assert got is doctype, (name, other)
        for shape in first:
            record = made(first[shape])
            call = partial(ref.at, doctype, 1, record)
            fits = shapes[shape] == shapes[other]
            words = refusal("sample.node", "must have a record of this DocType")
            heard = said(call)
            assert heard == ("made" if fits else words), (name, other, shape)
    for name, (one, _two) in zip(first, snapshots, strict=True):
        after = gives(one.next, made(first[name]))
        holds(after, first[name], one.ref, 2, after.record)
    told_apart(
        *((refs[name], gives(Ref, second[name], UUID(int=1))) for name in ("plain",))
    )


def crossed_keys() -> None:
    """A reference to every key, asked of the DocType of every key."""
    keys = (*lets_in.KEYS, *lets_in.LIKE_KEYS)
    kinds = {key: gives(lets_in.doctypes, key)["plain"] for key in keys}
    asked = 0
    for key, other in product(keys, keys):
        ref = gives(Ref, kinds[key], UUID(int=1))
        words = refusal(key, f"must be a reference to {other}")
        heard = said(ref.expect, kinds[other])
        assert heard == ("made" if key == other else words)
        asked += 1
    assert asked == len(keys) ** 2
    told_apart(
        *(tuple(gives(Ref, kinds[key], UUID(int=1)) for _ in range(2)) for key in keys)
    )


def crossed_ids() -> None:
    """Every ID, every version, none to three steps after it."""
    doctype = gives(lets_in.doctypes)["plain"]
    record = gives(doctype.record)
    # An ID that the system made may say that it was made safely.
    safe = UUID(int=5, is_safe=SafeUUID.safe)
    ids = (*lets_in.IDS.values(), safe)
    pairs = [
        tuple(gives(Ref, doctype, UUID(str(one))) for _ in range(2)) for one in ids[:-1]
    ]
    assert len(pairs) == len(lets_in.IDS)
    told_apart(*pairs)
    taken = 0
    for identity, version in product(ids, (1, 2, HIGHEST - len(lets_in.HOW_MANY))):
        ref = referred("sample.node", identity, doctype)
        one = gives(ref.at, doctype, version, record)
        for steps in lets_in.HOW_MANY:
            holds(one, doctype, ref, version + steps, record)
            one = gives(one.next, record)
            taken += 1
    assert taken == len(ids) * 3 * len(lets_in.HOW_MANY)


def crossed_counts() -> None:
    """None to three added fields, and none to three parts in a value."""
    text = gives(TextField, max_length=3)
    kinds = []
    for count in lets_in.HOW_MANY:
        members = tuple(
            gives(Member, f"a{at}", text, default="a") for at in range(count)
        )
        kinds.append(tuple(shaped(*members)[0] for _ in range(2)) if count else None)
    plain = tuple(gives(lets_in.doctypes)["plain"] for _ in range(2))
    kinds[0] = plain
    snapshots = [
        tuple(
            gives(
                gives(Ref, doctype, UUID(int=1)).at,
                doctype,
                1,
                gives(record_from, doctype.record, {}, doctype.schema).value,
            )
            for doctype in pair
        )
        for pair in kinds
    ]
    told_apart(*snapshots)
    doctype, make = shaped(
        gives(Member, "tuple", gives(lets_in.holding, ()), default=None),
        gives(Member, "set", gives(lets_in.holding, frozenset()), default=None),
    )
    values = [("tuple", (0,) * count) for count in lets_in.HOW_MANY]
    values += [("set", frozenset(range(count))) for count in lets_in.HOW_MANY]
    records = [
        tuple(make({f"extended.{name}": gives(deepcopy, one)}) for _ in range(2))
        for name, one in values
    ]
    told_apart(*pairs_of(doctype, records))


def unshowable_values() -> None:
    """Equal values are equal also where one of them can't be shown (K06b)."""
    doctype, make = shaped(
        gives(Member, "set", gives(lets_in.holding, frozenset()), default=None)
    )
    one, two = (make({"extended.set": frozenset({10**5000})}) for _ in range(2))
    ((first, second),) = pairs_of(doctype, [(one, two)])
    for other in (first, second):
        same = gives(operator.eq, first, other)
        assert same is True


def record_of(schema: Schema) -> object:
    answer = record_from(the().Node, {"name": "a"}, schema)
    assert isinstance(answer, Accepted)
    return answer.value


def test_the_world_of_snapshots() -> None:
    beside()
    references()
    equal_but_apart()
    refusals()
    two_wrong()
    advancing()
    comparing()
    parts()
    extended()
    added_values()
    extensions()
    namesakes()
    other_classes()
    apart_schemas()
    empty_values()
    crossed_values()
    crossed_kinds()
    crossed_names()
    crossed_forms()
    crossed_keys()
    crossed_ids()
    crossed_counts()
    unshowable_values()
