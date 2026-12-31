"""Every small way to make a DocType, and what two of them know of each other.

The expected answers come from the K06a paper. Which of two broken rules is told
first isn't promised, so either may be.
"""

import re
from dataclasses import dataclass, replace
from decimal import Decimal
from functools import cache, partial
from itertools import islice, permutations, product
from operator import eq, getitem, ne
from types import SimpleNamespace
from typing import TYPE_CHECKING, final, override

import fixed
from apart import NOTHINGS, apart, authored, gives, namesake, said, twice
from fixed import again, read, told_apart
from lets_in import (
    ADDED_ONLY,
    FIELD_NAMES,
    HOW_MANY,
    IDS,
    KEYS,
    KINDS,
    LIKE_KEYS,
    LIKE_NAMES,
    LIKE_SOURCES,
    SOURCES,
    VALUES,
    allowed_kinds,
    doctypes,
    holding,
    links,
    node,
    refs,
    schemas,
    states,
)

from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import (
    AnyDocType,
    Defined,
    DocType,
    check_doctype,
    check_key,
    define,
)
from dotmac_core.fields import MISSING, Accepted, FieldType, Rejected, WrongType
from dotmac_core.integer_field import IntegerField
from dotmac_core.link import Link
from dotmac_core.record import record_from
from dotmac_core.schema import Member, Record, Schema, schema_of
from dotmac_core.snapshot import Ref

if TYPE_CHECKING:
    from enum import Enum

KEY = re.compile(r"[A-Za-z][A-Za-z0-9_]*\.[A-Za-z][A-Za-z0-9_]*")
NAME = "must be an owner and a name"


#: The fields and the default that the test puts into its classes itself.
ONE = 1


def _declare() -> SimpleNamespace:
    """Declare what these tests are asked with."""

    node_fields = (IntegerField(), IntegerField(), IntegerField())

    leaf_fields = (IntegerField(), IntegerField(), IntegerField())

    class Node(Record):
        a: Declared[int] = field(node_fields[0])
        b: Declared[int] = field(node_fields[1], default=ONE)
        c: Declared[int] = field(node_fields[2])

    class Leaf(Record):
        a: Declared[int] = field(leaf_fields[0])
        b: Declared[int] = field(leaf_fields[1], default=ONE)
        c: Declared[int] = field(leaf_fields[2])

    def _another_author() -> type[Record]:
        class Node(Record):
            a: Declared[int] = field(node_fields[0])
            b: Declared[int] = field(node_fields[1], default=ONE)
            c: Declared[int] = field(node_fields[2])

        return Node

    #: The same name and the same fields, from somebody else.
    other_author = gives(_another_author)

    wide = Member("a", IntegerField(maximum=9))

    class Capital(Record):
        A: Declared[int] = field(node_fields[0])

    @final
    @dataclass(frozen=True, slots=True)
    class Tagged(FieldType[int, WrongType]):
        """A whole number; what else it is set to shows in the field only."""

        tag: object

        @property
        @override
        def value_type(self) -> type[int]:
            return int

        @override
        def validate(self, value: object) -> Accepted[int] | Rejected[WrongType]:
            return Accepted(value) if type(value) is int else Rejected((WrongType(),))

    class Tags(Record):
        a: Declared[int] = field(Tagged(1))

    return SimpleNamespace(
        node_fields=node_fields,
        leaf_fields=leaf_fields,
        Node=Node,
        Leaf=Leaf,
        _another_author=_another_author,
        other_author=other_author,
        wide=wide,
        Capital=Capital,
        Tagged=Tagged,
        Tags=Tags,
    )


@cache
def own() -> SimpleNamespace:
    """Declare on first use, inside ``gives``: at no time of loading."""
    return gives(_declare)


PARTS = ("a", "B1", "a_", "a__b", "_bad", "1x", "", "a b", "\u00e9", "x.y")


def keys() -> list[object]:
    found: list[object] = [f"{o}.{n}" for o, n in product(PARTS, repeat=2)]
    found += ["a", "a.b.c", ".", ""]
    return found


def members_of(schema: Schema) -> list[tuple[object, ...]]:
    """Give every member by what it is: its name, source and field."""
    return [
        (apart(one.name), apart(one.source), one.field, one.default)
        for one in schema.members
    ]


def looks_like(
    made: object,
    key: str,
    revision: int,
    record: type[Record],
    expected: list[tuple[object, ...]],
) -> bool:
    """Look at every part of what was made."""
    if type(made) is not Defined or type(made.doctype) is not DocType:
        return False
    kind = made.doctype
    if type(kind.schema) is not Schema or len(kind.schema.members) != len(expected):
        return False
    parts = zip(members_of(kind.schema), expected, strict=True)
    alike = all(
        have[0] == apart(name)
        and have[1] == apart(source)
        and have[2] is first
        and have[3] is default
        for have, (name, source, first, default) in parts
    )
    return (
        alike
        and apart(read(kind, "key")) == apart(key)
        and apart(kind.revision) == apart(revision)
        and kind.record is record
    )


def written(source: str, fields_: tuple[object, ...]) -> list[tuple[object, ...]]:
    """Write down three members as the class above declares them."""
    return [
        ("a", source, fields_[0], MISSING),
        ("b", source, fields_[1], ONE),
        ("c", source, fields_[2], MISSING),
    ]


def told(record: type[Record], *sources: str) -> list[tuple[object, ...]]:
    """Write down the members of a record, then those of each source."""
    found = written(
        "", own().leaf_fields if record is own().Leaf else own().node_fields
    )
    for source in sources:
        found += written(source, own().leaf_fields)
    return found


def test_every_key() -> None:
    wrong = []
    for key in keys():
        answer = said(define, key, 1, own().Node)
        good = bool(KEY.fullmatch(str(key)))
        expected = "made" if good else f"DefinitionError: {key}: {NAME}"
        if answer != expected:
            wrong.append((key, answer))
        elif good:
            made = gives(define, key, 1, own().Node)
            if not looks_like(made, str(key), 1, own().Node, told(own().Node)):
                wrong.append((key, "what was made"))
    for key, shown in (
        (None, "None"),
        (7, "7"),
        (b"a.b", "bytes"),
        (("a", "b"), "tuple"),
    ):
        answer = said(define, key, 1, own().Node)
        if answer != f"DefinitionError: {shown}: {NAME}":
            wrong.append((key, answer))
    assert not wrong, wrong[:3]


REVISIONS = (1, 2, 2**63, 2**64 + 1, 10**30, 0, -1, True, False, 1.0, "1", None)


def extended() -> Schema:
    return gives(
        gives(schema_of, own().Node).extended, "hr", gives(schema_of, own().Leaf)
    )


def test_two_authors_classes_of_one_name() -> None:
    wrong = []
    for record in (own().Node, own().other_author, own().Node):
        made = gives(define, "sample.node", 1, record)
        if not looks_like(made, "sample.node", 1, record, told(record)):
            wrong.append(record)
    assert not wrong, wrong


def test_every_revision_of_every_schema() -> None:
    wrong = []
    schemas = ((None, ()), (gives(schema_of, own().Node), ()), (extended(), ("hr",)))
    for revision, (schema, sources) in product(REVISIONS, schemas):
        answer = said(define, "sample.node", revision, own().Node, schema=schema)
        whole = type(revision) is int and revision >= 1
        refusal = "DefinitionError: sample.node: must have a whole number from 1"
        if answer != ("made" if whole else refusal):
            wrong.append((revision, answer))
        elif whole:
            made = gives(define, "sample.node", revision, own().Node, schema=schema)
            if not looks_like(
                made, "sample.node", revision, own().Node, told(own().Node, *sources)
            ):
                wrong.append((revision, sources, "what was made"))
    assert not wrong, wrong


def made_record(names: tuple[str, ...]) -> type[Record]:
    body = [f"{name}: Declared[int] = field(IntegerField())" for name in names]
    space: dict[str, object] = {"Record": Record, "Declared": Declared}
    space |= {"field": field, "IntegerField": IntegerField}
    gives(exec, "\n    ".join(["class Made(Record):", *body]), space)
    return space["Made"]


def test_every_kept_name_in_every_place() -> None:  # noqa: C901  # one world
    wrong = []
    ordinary = ("tenant_", "versions", "owner")
    cases = [ordinary]
    for place, kept in product(range(4), ("tenant", "version")):
        cases.append((*ordinary[:place], kept, *ordinary[place:]))
    cases += [
        (*ordinary[:1], *two, *ordinary[1:])
        for two in permutations(("tenant", "version"))
    ]
    for names in cases:
        record = made_record(names)
        schema = gives(schema_of, record)
        kept = [name for name in names if name in ("tenant", "version")]
        said_ones = [
            f"DefinitionError: sample.node.{name}: must not be a field of a record"
            for name in kept
        ]
        extended = gives(schema.extended, "hr", gives(schema_of, own().Leaf))
        for given, added in ((None, False), (schema, False), (extended, True)):
            answer = said(define, "sample.node", 1, record, schema=given)
            if answer not in (said_ones or ["made"]):
                wrong.append((names, answer))
            elif not kept:
                made = gives(define, "sample.node", 1, record, schema=given)
                keys_ = gives(
                    lambda made=made: [
                        apart(m.key) for m in made.doctype.schema.members
                    ]
                )
                expected = [apart(n) for n in names]
                if added:
                    expected += [apart(f"hr.{n}") for n in "abc"]
                if keys_ != expected or made.doctype.record is not record:
                    wrong.append((names, "what was made", keys_))
    # The same names, added by another source, say something else.
    for place, name in product(range(3), ("tenant", "version")):
        extra = [gives(Member, n, gives(IntegerField)) for n in ("x", "y", "z")]
        extra[place] = gives(Member, name, gives(IntegerField))
        schema = gives(
            gives(schema_of, own().Node).extended,
            "hr",
            gives(Schema, "More", tuple(extra)),
        )
        again = said(define, "sample.node", 2, own().Node, schema=schema)
        if again != "made":
            wrong.append((place, name, again))
        answer = said(define, "sample.node", 1, own().Node, schema=schema)
        if answer != "made":
            wrong.append((place, name, answer))
        else:
            made = gives(define, "sample.node", 1, own().Node, schema=schema)
            keys_ = gives(
                lambda made=made: [apart(m.key) for m in made.doctype.schema.members]
            )
            expected = [apart(n) for n in "abc"]
            expected += [apart(f"hr.{member.name}") for member in extra]
            if keys_ != expected:
                wrong.append((place, name, keys_))
    assert not wrong, wrong[:3]


def test_every_record_and_every_schema() -> None:
    wrong = []
    a, b, c = gives(schema_of, own().Node).members
    for record in (Record, int, gives(own().Node, a=1, c=1), None, "Node"):
        answer = said(define, "sample.node", 1, record)
        if answer != "DefinitionError: sample.node: must have a record with fields":
            wrong.append((record, answer))
    nine = gives(IntegerField, maximum=9)
    schemas = {
        "own": (gives(schema_of, own().Node), True),
        "one source": (extended(), True),
        "two sources": (
            gives(extended().extended, "crm", gives(schema_of, own().Leaf)),
            True,
        ),
        "another record": (gives(schema_of, own().Leaf), False),
        "other name": (gives(Schema, "Nodes", (a, b, c)), False),
        "first": (gives(Schema, "Node", (gives(Member, "a", nine), b, c)), False),
        "middle": (gives(Schema, "Node", (a, gives(Member, "b", nine), c)), False),
        "last": (gives(Schema, "Node", (a, b, gives(Member, "c", nine))), False),
        "other default": (
            gives(
                Schema,
                "Node",
                (a, gives(Member, "b", gives(IntegerField), default=2), c),
            ),
            False,
        ),
        "fewer": (gives(Schema, "Node", (a, b)), False),
        "order": (gives(Schema, "Node", (b, a, c)), False),
        "no schema": (own().Node, False),
    }
    for label, (schema, fits) in schemas.items():
        answer = said(define, "sample.node", 1, own().Node, schema=schema)
        refusal = "DefinitionError: sample.node: must have the schema of Node, extended"
        if answer != ("made" if fits else refusal):
            wrong.append((label, answer))
        elif fits:
            made = gives(define, "sample.node", 1, own().Node, schema=schema)
            sources = {"own": (), "one source": ("hr",), "two sources": ("hr", "crm")}
            expected = told(own().Node, *sources[label])
            if not looks_like(made, "sample.node", 1, own().Node, expected):
                wrong.append((label, "what was made"))
    assert not wrong, wrong


def four() -> dict[str, DocType[Record]]:
    kinds = {}
    for key, revision, record, schema in product(
        ("sample.node", "other.node"), (1, 2), (own().Node, own().Leaf), (False, True)
    ):
        given = gives(schema_of, record)
        if schema:
            given = gives(given.extended, "hr", gives(schema_of, own().Leaf))
        made = gives(define, key, revision, record, schema=given).doctype
        kinds[f"{key} {revision} {record.__name__} {schema}"] = made
    return kinds


def test_every_two_doctypes_side_by_side() -> None:  # noqa: C901  # one world
    kinds, again = four(), four()
    wrong = []
    for one, other in product(kinds, again):
        first, second = gives(getitem, kinds, one), gives(getitem, again, other)
        same = one == other
        if (
            gives(eq, first, second) is not same
            or (gives(hash, first) == gives(hash, second)) < same
        ):
            wrong.append((one, other))
    records = {}
    for record, schema in product(
        (own().Node, own().Leaf, own().other_author), (False, True)
    ):
        data = {"a": 1, "c": 1} | ({"hr.a": 1, "hr.c": 1} if schema else {})
        full = (
            gives(gives(schema_of, record).extended, "hr", gives(schema_of, own().Leaf))
            if schema
            else None
        )
        answer = gives(record_from, record, data, full)
        assert type(answer) is Accepted, answer
        records[record, schema, 1] = answer.value
        equal = gives(record_from, record, data, full)
        assert type(equal) is Accepted, equal
        records[record, schema, 2] = equal.value
    for name, kind in [*kinds.items(), *reversed(kinds.items())]:
        key, revision, record_name, schema = name.split()
        chosen = {"Node": own().Node, "Leaf": own().Leaf}[record_name]
        said_here = [apart(read(kind, "key")), apart(kind.revision)]
        if said_here != [apart(key), apart(int(revision))]:
            wrong.append((name, said_here))
        elif kind.record is not chosen:
            wrong.append((name, "another class"))
        if gives(repr, kind) != f"DocType({key}, revision {revision})":
            wrong.append((name, "what it shows"))
        for (record, extended_, _), value in records.items():
            fits = record is chosen
            fits = fits and str(extended_) == schema
            refusal = f"DefinitionError: {key}: must have a record of this DocType"
            told = said(kind.checked, value)
            if told != ("made" if fits else refusal):
                wrong.append((name, record.__name__, extended_, told))
            elif fits and gives(kind.checked, value) is not value:
                wrong.append((name, "another record"))
    assert not wrong, wrong[:3]


def test_no_other_way_to_make_one() -> None:
    wrong = []
    made = gives(define, "sample.node", 1, own().Node)
    for args in ((), ("sample.node", 1, own().Node), (made,)):
        answer = said(DocType, *args)
        if not answer.startswith(("TypeError: ", "DefinitionError: doctype: ")):
            wrong.append((args, answer))
    for value in (None, 1, "a", own().Node, made, gives(schema_of, own().Node)):
        answer = said(Defined, value)
        if answer != "DefinitionError: doctype: must be a DocType":
            wrong.append((value, answer))
    got = said(DocType, 0)
    assert got == "DefinitionError: doctype: must be made by define"
    assert not wrong, wrong


def descriptor(
    key: str = "sample.node",
    revision: int = 1,
    record: type[Record] | None = None,
    source: str = "hr",
    added: tuple[tuple[str, int, int | None], ...] = (("a", 9, None),),
) -> DocType[Record]:
    """Make a DocType with one added source, each part of which can be chosen."""
    record = own().Node if record is None else record
    members = tuple(
        gives(Member, name, gives(IntegerField, maximum=most))
        if default is None
        else gives(Member, name, gives(IntegerField, maximum=most), default=default)
        for name, most, default in added
    )
    schema = gives(
        gives(schema_of, record).extended, source, gives(Schema, "More", members)
    )
    return gives(define, key, revision, record, schema=schema).doctype


def test_doctypes_that_differ_in_one_part_only() -> None:
    told_apart(
        *twice(
            descriptor,
            partial(descriptor, key="sample.nodes"),
            partial(descriptor, key="samples.node"),
            partial(descriptor, revision=2),
            partial(descriptor, record=own().other_author),
            partial(descriptor, source="hrplus"),
            partial(descriptor, source="h"),
            partial(descriptor, added=(("ab", 9, None),)),
            partial(descriptor, added=(("a", 8, None),)),
            partial(descriptor, added=(("a", 9, 1),)),
            partial(descriptor, added=(("a", 9, None), ("b", 9, None))),
        )
    )
    plain_one = partial(gives, define, "sample.node", 1, own().Node)
    told_apart(
        *twice(
            lambda: plain_one().doctype,
            lambda: gives(define, "sample.node", 1, own().other_author).doctype,
            descriptor,
        )
    )
    told_apart(
        *twice(
            plain_one,
            partial(gives, define, "sample.node", 2, own().Node),
            partial(gives, define, "sample.node", 1, own().other_author),
        )
    )


def record_with(source: str, record: type[Record] | None = None) -> Record:
    record = own().Node if record is None else record
    data = {"a": 1, "c": 1, f"{source}.a": 1}
    schema = gives(
        gives(schema_of, record).extended, source, gives(Schema, "More", (own().wide,))
    )
    answer = gives(record_from, record, data, schema)
    assert type(answer) is Accepted, answer
    return answer.value


def test_a_record_of_another_source_or_author_is_refused_each_time() -> None:
    sources = ("hr", "hrplus", "h", "crm")
    kinds = {}
    for source in sources:
        schema = gives(
            gives(schema_of, own().Node).extended,
            source,
            gives(Schema, "More", (own().wide,)),
        )
        made = gives(define, "sample.node", 1, own().Node, schema=schema)
        kinds[source] = made.doctype
    words = "DefinitionError: sample.node: must have a record of this DocType"
    wrong = []
    for one, other in permutations(sources, 2):
        kind = kinds[one]
        fits = record_with(one)
        for bad in (record_with(other), record_with(one, own().other_author)):
            again(words, partial(kind.checked, bad), partial(kind.checked, fits))
    assert not wrong, wrong[:3]


def test_every_refused_definition_stays_refused() -> None:
    good = partial(define, "sample.node", 1, own().Node)
    tenant = made_record(("a", "tenant"))
    leaf = gives(schema_of, own().Leaf)
    cases = [
        (f"sample._a: {NAME}", partial(define, "sample._a", 1, own().Node)),
        (
            "sample.node: must have a whole number from 1",
            partial(define, "sample.node", 0, own().Node),
        ),
        (
            "sample.node: must have a record with fields",
            partial(define, "sample.node", 1, Record),
        ),
        (
            "sample.node.tenant: must not be a field of a record",
            partial(define, "sample.node", 1, tenant),
        ),
        (
            "sample.node: must have the schema of Node, extended",
            partial(define, "sample.node", 1, own().Node, schema=leaf),
        ),
        ("doctype: must be a DocType", partial(Defined, None)),
    ]
    wrong = []
    for words, bad in cases:
        again(f"DefinitionError: {words}", bad, good)
    for key in ("sample.node", "sample.nodes", "sample.nod", "samples.node"):
        made = gives(define, key, 1, own().Node)
        if apart(read(made.doctype, "key")) != apart(key):
            wrong.append((key, made))
    assert not wrong, wrong[:3]


def test_names_of_added_fields_and_of_the_record_that_begin_alike() -> None:
    def build(name: str) -> DocType[Record]:
        return descriptor(source="crm", added=((name, 9, None),))

    wrong = []
    for one, other in permutations(("point", "points")):
        told_apart(*twice(partial(build, one), partial(build, other)))
        kind = build(one)
        bad, fits = (
            made_with(build(name), {f"crm.{name}": 1}) for name in (other, one)
        )
        words = "DefinitionError: sample.node: must have a record of this DocType"
        again(words, partial(kind.checked, bad), partial(kind.checked, fits))
    for name in ("ten", "tenants", "versio", "versions", "a_tenant"):
        record = made_record((name,))
        if said(define, "sample.node", 1, record) != "made":
            wrong.append((name, "is not a kept name"))
    assert not wrong, wrong[:3]


def made_with(kind: DocType[Record], more: dict[str, object]) -> Record:
    answer = gives(record_from, own().Node, {"a": 1, "c": 1} | more, kind.schema)
    assert type(answer) is Accepted, answer
    return answer.value


def test_case_and_what_python_calls_equal_tell_doctypes_apart() -> None:
    def build(
        key: str = "sample.node", source: str = "crm", name: str = "a", tag: object = 1
    ) -> DocType[Record]:
        more = gives(Schema, "More", (gives(Member, name, own().Tagged(tag)),))
        schema = gives(gives(schema_of, own().Node).extended, source, more)
        return gives(define, key, 1, own().Node, schema=schema).doctype

    others = [
        partial(build, key="sample.Node"),
        partial(build, key="Sample.node"),
        partial(build, source="CRM"),
        partial(build, name="A"),
        *(partial(build, tag=tag) for tag in (True, 1.0, Decimal(1))),
    ]
    told_apart(*twice(build, *others))
    words = "DefinitionError: sample.node: must have a record of this DocType"
    kind = build()
    fits = made_with(kind, {"crm.a": 1})
    for other in others[2:]:
        bad_kind = other()
        last = bad_kind.schema.members[-1]
        data = dict.fromkeys(("a", "c", gives(lambda last=last: last.key)), 1)
        bad = gives(record_from, own().Node, data, bad_kind.schema).value
        again(words, partial(kind.checked, bad), partial(kind.checked, fits))
    for tag in (True, 1.0, Decimal(1)):
        schema = gives(Schema, "Tags", (gives(Member, "a", own().Tagged(tag)),))
        again(
            "DefinitionError: sample.tags: must have the schema of Tags, extended",
            partial(define, "sample.tags", 1, own().Tags, schema=schema),
            partial(define, "sample.tags", 1, own().Tags),
        )
    for name in ("Tenant", "VERSION", "Version"):
        got = said(define, "sample.node", 1, made_record((name,)))
        assert got == "made", name


def test_nothing_and_look_alikes_are_refused_in_a_definition() -> None:
    good = partial(define, "sample.node", 1, own().Node)
    for bad in (*NOTHINGS, None, namesake(int)(1)):
        words = "DefinitionError: sample.node: must have a whole number from 1"
        again(words, partial(define, "sample.node", bad, own().Node), good)
    for bad in NOTHINGS:
        words = "DefinitionError: sample.node: must have the schema of Node, extended"
        again(words, partial(define, "sample.node", 1, own().Node, schema=bad), good)
    look = gives(namesake(Schema), "Node", gives(schema_of, own().Node).members)
    again(words, partial(define, "sample.node", 1, own().Node, schema=look), good)


def test_classes_that_only_look_like_what_is_asked_for() -> None:
    good = partial(define, "sample.node", 1, own().Node)
    look = authored("DocType")()
    again("DefinitionError: doctype: must be a DocType", partial(Defined, look), good)
    space: dict[str, object] = {"Base": Record, "Declared": Declared, "field": field}
    space["IntegerField"] = IntegerField
    body = "\n    a: Declared[int] = field(IntegerField())"
    gives(exec, "class Record(Base):" + body, space)
    got = said(define, "sample.node", 1, space["Record"])
    assert got == "made"


def test_a_key_of_another_class_than_text() -> None:
    again(
        "DefinitionError: sample.node: must be an owner and a name",
        partial(define, namesake(str)("sample.node"), 1, own().Node),
        partial(define, "sample.node", 1, own().Node),
    )


def test_a_subclass_of_a_doctype_is_none() -> None:
    made = gives(define, "sample.node", 1, own().Node)
    heir = object.__new__(namesake(DocType))
    for part in ("key", "revision", "record", "schema"):
        object.__setattr__(heir, part, read(made.doctype, part))
    again(
        "DefinitionError: doctype: must be a DocType",
        partial(Defined, heir),
        partial(Defined, made.doctype),
    )


# The crossing with the shared list of what may come in (DEC-026). The expected
# answer is worked out here from the paper and from which example was given.

#: The list's links, made twice while the files are loaded. Later in a whole run
#: ``Ref["Node"]`` may hold the ``str`` subclass that ``test_link.py`` writes (D-095).
# D-095: take this line out once work/worlds-links is joined, and call ``links()``
# where ``LINKS`` is read. It is the one call into the core while the file loads.
LINKS = (links(), links())

#: Examples that are one value built otherwise: two tuples of equal points
#: (``lets_in``, at ``VALUES``), and the UUID of zeros, which is also an ID.
ONE_VALUE = (
    ("a tuple of one point twice", "a tuple of two equal points"),
    ("a UUID of zeros", "ID zero"),
)


def examples() -> dict[str, object]:
    """Give every example of the list that can be handed over as it is."""
    found: dict[str, object] = dict(VALUES)
    for group, choices in gives(states).items():
        found |= {f"state {group} {at}": one for at, one in enumerate(choices)}
    found |= {f"ID {name}": one for name, one in IDS.items()}
    found |= {f"link {name}": one for name, one in LINKS[0].items()}
    found |= {f"ref {name}": one for name, one in gives(refs).items()}
    found |= {f"allowed kind {at}": one for at, one in enumerate(gives(allowed_kinds))}
    return found


def shown_as(one: object) -> str:
    """Write down how a wrong key is shown: simple ones as text, else the class."""
    if type(one) is str:
        return one
    return str(one) if one is None or type(one) is int else type(one).__name__


def test_every_example_at_every_place_of_a_definition() -> None:
    """A wrong key, revision, record, schema or DocType, each refused twice."""
    record = gives(node)
    plain_one = gives(define, "sample.node", 1, record)
    good = gives(record_from, record, {"name": "n"}, gives(schema_of, record))
    assert type(good) is Accepted, good
    wrong = []
    asked = 0
    for name, one in examples().items():
        revision = said(define, "sample.node", one, record)
        whole = name == "one"  # the only whole number from 1 in the list
        refusal = "DefinitionError: sample.node: must have a whole number from 1"
        answers = {
            "key": (
                said(define, one, 1, record),
                f"DefinitionError: {shown_as(one)}: {NAME}",
            ),
            "check_key": (
                said(check_key, one),
                f"DefinitionError: {shown_as(one)}: {NAME}",
            ),
            "revision": (revision, "made" if whole else refusal),
            "record": (
                said(define, "sample.node", 1, one),
                "DefinitionError: sample.node: must have a record with fields",
            ),
            "schema": (
                said(define, "sample.node", 1, record, schema=one),
                "made"
                if one is None
                else "DefinitionError: sample.node: "
                "must have the schema of Node, extended",
            ),
            "Defined": (
                said(Defined, one),
                "DefinitionError: doctype: must be a DocType",
            ),
            "check_doctype": (
                said(check_doctype, one),
                "DefinitionError: doctype: must be a DocType",
            ),
            "checked": (
                said(plain_one.doctype.checked, one),
                "DefinitionError: sample.node: must have a record of this DocType",
            ),
        }
        asked += len(answers)
        made = said(DocType, one)
        if made != "DefinitionError: doctype: must be made by define":
            wrong.append((name, "DocType", made))
        replaced = (
            said(replace, plain_one.doctype, revision=one),
            said(replace, plain_one, doctype=one),
        )
        wrong.extend(
            (name, "replace", got)
            for got in replaced
            if not got.startswith(("TypeError: ", "ValueError: "))
        )
        wrong += [(name, at, got) for at, (got, want) in answers.items() if got != want]
        # Both sides; on the other, a state that calls all equal answers for itself.
        sides = [(plain_one.doctype, one), (one, plain_one.doctype)]
        asked_sides = 1 if "equal to each other" in name else 2
        for first, second in islice(sides, asked_sides):
            if gives(eq, first, second) or not gives(ne, first, second):
                wrong.append((name, "equal to a DocType"))
    assert asked == 8 * len(examples()) == 592, asked
    assert not wrong, wrong[:3]


def test_every_key_of_the_list() -> None:
    wrong = []
    keys_ = (*KEYS, *LIKE_KEYS)
    for key in keys_:
        if said(check_key, key) != "made":
            wrong.append((key, "check_key"))
        kind = gives(define, key, 1, gives(node)).doctype
        shown = gives(repr, kind)
        if (
            apart(read(kind, "key")) != apart(key)
            or shown != f"DocType({key}, revision 1)"
        ):
            wrong.append((key, "what was made"))
    alone = (*SOURCES, *LIKE_SOURCES, *LIKE_NAMES)
    wrong.extend(
        (name, "one part alone")
        for name in alone
        if said(check_key, name) != f"DefinitionError: {name}: {NAME}"
    )
    for one, other in product(keys_, repeat=2):
        first, second = gives(doctypes, one)["plain"], gives(doctypes, other)["plain"]
        if gives(eq, first, second) is not (one == other):
            wrong.append((one, other))
        answer = said(first.checked, fitting(second))
        # A record says nothing of a key: the same class and schema are one record.
        if answer != "made":
            wrong.append((one, other, answer))
    assert (len(keys_), len(alone)) == (8, 13)
    assert not wrong, wrong[:3]


def fitting(kind: AnyDocType) -> Record:
    """Make a record of this class and schema, every added value its default."""
    # A link without a default is given a reference to its kind.
    reference = gives(
        Ref, gives(define, "sample.node", 1, gives(node)).doctype, IDS["one"]
    )
    data = gives(
        lambda: {
            member.key: reference if member.default is MISSING else member.default
            for member in kind.schema.members
            if member.default is not MISSING or type(member.field) is Link
        }
    )
    answer = gives(record_from, kind.record, data, kind.schema)
    assert type(answer) is Accepted, answer
    record: Record = answer.value
    return record


def asked_of_every_two(
    one: dict[str, DocType[Record]],
    other: dict[str, DocType[Record]],
    same: set[tuple[str, str]],
    one_schema: set[str] | None = None,
) -> list[tuple[str, ...]]:
    """Ask ``==``, ``hash`` and ``checked`` of each with each, made apart.

    A record says its class and schema and no key or revision: ``one_schema`` names
    those of one schema and class though they aren't equal.
    """
    wrong: list[tuple[str, ...]] = []
    records = {name: fitting(kind) for name, kind in other.items()}
    for (first, kind), (second, another) in product(one.items(), other.items()):
        alike = first == second or (first, second) in same
        if gives(eq, kind, another) is not alike or gives(ne, kind, another) is alike:
            wrong.append((first, second, "=="))
        if alike and gives(hash, kind) != gives(hash, another):
            wrong.append((first, second, "hash"))
        answer = said(kind.checked, records[second])
        key = read(kind, "key")
        refused = f"DefinitionError: {key}: must have a record of this DocType"
        fits = alike or {first, second} <= (one_schema or set())
        if answer != ("made" if fits else refused):
            wrong.append((first, second, "checked", answer))
    return wrong


def with_added(member: Member, revision: int = 1) -> DocType[Record]:
    """Make a DocType of ``node`` with one added field, and look at what was made."""
    record = gives(node)
    schema = gives(
        gives(schema_of, record).extended, "hr", gives(Schema, "More", (member,))
    )
    kind = gives(define, "sample.node", revision, record, schema=schema).doctype
    members = read(kind.schema, "members")
    last = gives(getitem, members, -1)
    assert (apart(last.name), apart(last.source)) == (
        apart(member.name),
        apart("hr"),
    ), "the added field"
    assert (last.default is member.default, last.field is member.field) == (True, True)
    got = gives(repr, kind)
    assert got == f"DocType(sample.node, revision {revision})", "no default"
    return kind


def defaulting(value: object) -> DocType[Record]:
    return with_added(gives(Member, "x", gives(holding, value), default=value))


def test_every_value_as_a_default_on_both_sides() -> None:
    values: dict[str, object] = dict(VALUES)
    values |= {f"ID {name}": one for name, one in IDS.items()}
    one = {name: defaulting(value) for name, value in values.items()}
    other = {name: defaulting(value) for name, value in values.items()}
    same = {pair for two in ONE_VALUE for pair in permutations(two)}
    assert {name for two in ONE_VALUE for name in two} <= set(values)
    assert len(one) == len(values) > 40
    assert not (wrong := asked_of_every_two(one, other, same)), wrong[:3]


def test_every_state_and_kind_and_link_as_a_field() -> None:
    groups = gives(states)  # one enumeration for both sides

    def made(side: int) -> dict[str, DocType[Record]]:
        found = {}
        for group, choices in groups.items():
            for at, choice in enumerate(choices):
                kind: ChoiceField[Enum] = gives(ChoiceField, choices=type(choice))
                member = gives(Member, "x", kind, default=choice)
                found[f"state {group} {at}"] = with_added(member)
        for name, (make, good, _) in KINDS.items():
            found[f"kind {name}"] = with_added(
                gives(Member, "x", gives(make), default=good)
            )
        for name, link in LINKS[side].items():
            found[f"link {name}"] = with_added(gives(Member, "x", link))
        for name, ref in gives(refs).items():
            member = gives(
                Member, "x", gives(Link, "sample.node", Ref[Record]), default=ref
            )
            found[f"ref {name}"] = with_added(member)
        return found

    one, other = made(0), made(1)
    chosen = sum(len(choices) for choices in groups.values())
    assert len(one) == chosen + len(KINDS) + len(LINKS[0]) + len(IDS) > 30
    assert not (wrong := asked_of_every_two(one, other, set())), wrong[:3]


def test_every_doctype_of_the_list_beside_every_other() -> None:
    one, other = dict(gives(doctypes)), dict(gives(doctypes))
    assert len(one) == 10, "as many as the list gives"
    plain_schema = {"plain", "revision 2", "revision 9", "revision 10"}
    for second in (other, one):
        wrong = asked_of_every_two(one, second, set(), plain_schema)
        assert not wrong, wrong[:3]
    words = "DefinitionError: doctype: must be made by define"
    for name, kind in one.items():
        got = said(check_doctype, kind)
        assert got == "made", name
        made = gives(Defined, kind)
        assert made.doctype is kind, name
        number = name.removeprefix("revision ") if "revision" in name else "1"
        got = gives(repr, kind)
        assert got == f"DocType(sample.node, revision {number})", name
        for bad in (partial(replace, kind, revision=3), partial(DocType, kind)):
            got = said(bad)
            assert got.startswith(("TypeError: ", words)), name
        for bad in (partial(replace, made, doctype=kind), partial(replace, made)):
            got = said(bad)
            assert got.startswith(("TypeError: ", "ValueError: ")), name


def test_every_schema_of_the_list_and_every_count() -> None:
    record = gives(node)
    listed = dict(gives(schemas))
    made = {
        name: gives(define, "sample.node", 1, record, schema=schema).doctype
        for name, schema in listed.items()
    }
    assert len(made) == 3
    assert not (wrong := asked_of_every_two(made, dict(made), set())), wrong[:3]
    counted = {}
    for sources, fields_ in product(HOW_MANY, HOW_MANY[1:]):
        schema = gives(schema_of, record)
        names = ["name"]
        for source in SOURCES[:sources]:
            more = tuple(
                gives(Member, n, gives(IntegerField), default=1)
                for n in FIELD_NAMES[:fields_]
            )
            schema = gives(schema.extended, source, gives(Schema, "More", more))
            names += [f"{source}.{n}" for n in FIELD_NAMES[:fields_]]
        kind = gives(define, "sample.node", 1, record, schema=schema).doctype
        got = gives(lambda kind=kind: [m.key for m in kind.schema.members])
        assert got == names, (
            sources,
            fields_,
        )
        counted[f"{min(sources, 1) * fields_} of {sources}"] = kind
    again_ = dict(counted)
    assert len(counted) == 10, "none, and one to three of one to three sources"
    assert not (wrong := asked_of_every_two(counted, again_, set())), wrong[:3]
    got = said(Schema, "More", ())
    assert got == "DefinitionError: More: must have a field"


def test_every_name_under_every_source() -> None:
    sources = (*SOURCES, *LIKE_SOURCES)
    names = (*FIELD_NAMES, *ADDED_ONLY, *LIKE_NAMES)
    record = gives(node)
    made = {}
    for source, name in product(dict.fromkeys(sources), dict.fromkeys(names)):
        member = gives(Member, name, gives(IntegerField), default=1)
        schema = gives(
            gives(schema_of, record).extended, source, gives(Schema, "More", (member,))
        )
        kind = gives(define, "sample.node", 1, record, schema=schema).doctype
        members = read(kind.schema, "members")
        last = gives(getitem, members, -1)
        got = gives(lambda last=last: apart(last.key))
        assert got == apart(f"{source}.{name}")
        made[source, name] = kind
    assert len(made) == 8 * 11, "each source once with each name once"
    wrong = [
        (one, other)
        for one, other in product(made, repeat=2)
        if gives(eq, made[one], made[other]) is not (one == other)
    ]
    records = {at: fitting(kind) for at, kind in made.items()}
    refused = "DefinitionError: sample.node: must have a record of this DocType"
    wrong += [
        (one, other)
        for one, other in product(made, repeat=2)
        if fixed.said(made[one].checked, records[other])  # once: 7,744 of them
        != ("made" if one == other else refused)
    ]
    assert not wrong, wrong[:3]


def test_every_name_as_a_field_of_the_record() -> None:
    # A keyword comes only from data (K04 line 119).
    names = [n for n in (*FIELD_NAMES, *LIKE_NAMES) if n != "class"]
    for name in names:
        kind = gives(define, "sample.node", 1, made_record((name,))).doctype
        got = gives(lambda kind=kind: [m.key for m in kind.schema.members])
        assert got == [name]
    for name in ADDED_ONLY:
        words = f"DefinitionError: sample.node.{name}: must not be a field of a record"
        got = said(define, "sample.node", 1, made_record((name,)))
        assert got == words
    assert (len(names), len(ADDED_ONLY)) == (8, 2)


def test_what_only_says_that_it_is_of_the_records_class_is_refused() -> None:
    """``checked`` asks the class itself, not what a value calls its class."""
    record = gives(node)
    kind = gives(define, "sample.node", 1, record).doctype
    body = {
        "__class__": property(lambda _: record),
        "__described__": gives(schema_of, record),
    }
    look = type("Node", (), body)()
    got = gives(isinstance, look, record)
    assert got, "Python believes what it says"
    words = "DefinitionError: sample.node: must have a record of this DocType"
    again(words, partial(kind.checked, look), partial(kind.checked, fitting(kind)))
