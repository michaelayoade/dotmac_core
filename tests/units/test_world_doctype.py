"""Every small way to make a DocType, and what two of them know of each other.

The expected answers come from the K06a paper. Which of two broken rules is told
first isn't promised, so either may be.
"""

import re
from dataclasses import dataclass
from decimal import Decimal
from functools import partial
from itertools import permutations, product
from typing import final, override

from apart import NOTHINGS, apart, authored, gives, namesake, said, twice
from fixed import again, told_apart

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import Defined, DocType, define
from dotmac_core.fields import MISSING, Accepted, FieldType, Rejected, WrongType
from dotmac_core.integer_field import IntegerField
from dotmac_core.record import record_from
from dotmac_core.schema import Member, Record, Schema, schema_of

KEY = re.compile(r"[A-Za-z][A-Za-z0-9_]*\.[A-Za-z][A-Za-z0-9_]*")
NAME = "must be an owner and a name"


#: The fields and the default that the test puts into its classes itself.
ONE = 1
NODE_FIELDS = (IntegerField(), IntegerField(), IntegerField())
LEAF_FIELDS = (IntegerField(), IntegerField(), IntegerField())


class Node(Record):
    a: Declared[int] = field(NODE_FIELDS[0])
    b: Declared[int] = field(NODE_FIELDS[1], default=ONE)
    c: Declared[int] = field(NODE_FIELDS[2])


class Leaf(Record):
    a: Declared[int] = field(LEAF_FIELDS[0])
    b: Declared[int] = field(LEAF_FIELDS[1], default=ONE)
    c: Declared[int] = field(LEAF_FIELDS[2])


def _another_author() -> type[Record]:
    class Node(Record):
        a: Declared[int] = field(NODE_FIELDS[0])
        b: Declared[int] = field(NODE_FIELDS[1], default=ONE)
        c: Declared[int] = field(NODE_FIELDS[2])

    return Node


#: The same name and the same fields, from somebody else.
OTHER = _another_author()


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
        and apart(kind.key) == apart(key)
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
    found = written("", LEAF_FIELDS if record is Leaf else NODE_FIELDS)
    for source in sources:
        found += written(source, LEAF_FIELDS)
    return found


def test_every_key() -> None:
    wrong = []
    for key in keys():
        answer = said(define, key, 1, Node)
        good = bool(KEY.fullmatch(str(key)))
        expected = "made" if good else f"DefinitionError: {key}: {NAME}"
        if answer != expected:
            wrong.append((key, answer))
        elif good:
            made = gives(define, key, 1, Node)
            if not looks_like(made, str(key), 1, Node, told(Node)):
                wrong.append((key, "what was made"))
    for key, shown in (
        (None, "None"),
        (7, "7"),
        (b"a.b", "bytes"),
        (("a", "b"), "tuple"),
    ):
        answer = said(define, key, 1, Node)
        if answer != f"DefinitionError: {shown}: {NAME}":
            wrong.append((key, answer))
    assert not wrong, wrong[:3]


REVISIONS = (1, 2, 2**63, 2**64 + 1, 10**30, 0, -1, True, False, 1.0, "1", None)


def extended() -> Schema:
    return schema_of(Node).extended("hr", schema_of(Leaf))


def test_two_authors_classes_of_one_name() -> None:
    wrong = []
    for record in (Node, OTHER, Node):
        made = gives(define, "sample.node", 1, record)
        if not looks_like(made, "sample.node", 1, record, told(record)):
            wrong.append(record)
    assert not wrong, wrong


def test_every_revision_of_every_schema() -> None:
    wrong = []
    schemas = ((None, ()), (schema_of(Node), ()), (extended(), ("hr",)))
    for revision, (schema, sources) in product(REVISIONS, schemas):
        answer = said(define, "sample.node", revision, Node, schema=schema)
        whole = type(revision) is int and revision >= 1
        refusal = "DefinitionError: sample.node: must have a whole number from 1"
        if answer != ("made" if whole else refusal):
            wrong.append((revision, answer))
        elif whole:
            made = gives(define, "sample.node", revision, Node, schema=schema)
            if not looks_like(
                made, "sample.node", revision, Node, told(Node, *sources)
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
        schema = schema_of(record)
        kept = [name for name in names if name in ("tenant", "version")]
        said_ones = [
            f"DefinitionError: sample.node.{name}: must not be a field of a record"
            for name in kept
        ]
        extended = schema.extended("hr", schema_of(Leaf))
        for given, added in ((None, False), (schema, False), (extended, True)):
            answer = said(define, "sample.node", 1, record, schema=given)
            if answer not in (said_ones or ["made"]):
                wrong.append((names, answer))
            elif not kept:
                made = gives(define, "sample.node", 1, record, schema=given)
                keys_ = [apart(m.key) for m in made.doctype.schema.members]
                expected = [apart(n) for n in names]
                if added:
                    expected += [apart(f"hr.{n}") for n in "abc"]
                if keys_ != expected or made.doctype.record is not record:
                    wrong.append((names, "what was made", keys_))
    # The same names, added by another source, say something else.
    for place, name in product(range(3), ("tenant", "version")):
        extra = [Member(n, IntegerField()) for n in ("x", "y", "z")]
        extra[place] = Member(name, IntegerField())
        schema = schema_of(Node).extended("hr", Schema("More", tuple(extra)))
        again = said(define, "sample.node", 2, Node, schema=schema)
        if again != "made":
            wrong.append((place, name, again))
        answer = said(define, "sample.node", 1, Node, schema=schema)
        if answer != "made":
            wrong.append((place, name, answer))
        else:
            made = gives(define, "sample.node", 1, Node, schema=schema)
            keys_ = [apart(m.key) for m in made.doctype.schema.members]
            expected = [apart(n) for n in "abc"]
            expected += [apart(f"hr.{member.name}") for member in extra]
            if keys_ != expected:
                wrong.append((place, name, keys_))
    assert not wrong, wrong[:3]


def test_every_record_and_every_schema() -> None:
    wrong = []
    a, b, c = schema_of(Node).members
    for record in (Record, int, Node(a=1, c=1), None, "Node"):
        answer = said(define, "sample.node", 1, record)
        if answer != "DefinitionError: sample.node: must have a record with fields":
            wrong.append((record, answer))
    nine = IntegerField(maximum=9)
    schemas = {
        "own": (schema_of(Node), True),
        "one source": (extended(), True),
        "two sources": (extended().extended("crm", schema_of(Leaf)), True),
        "another record": (schema_of(Leaf), False),
        "other name": (Schema("Nodes", (a, b, c)), False),
        "first": (Schema("Node", (Member("a", nine), b, c)), False),
        "middle": (Schema("Node", (a, Member("b", nine), c)), False),
        "last": (Schema("Node", (a, b, Member("c", nine))), False),
        "other default": (
            Schema("Node", (a, Member("b", IntegerField(), default=2), c)),
            False,
        ),
        "fewer": (Schema("Node", (a, b)), False),
        "order": (Schema("Node", (b, a, c)), False),
        "no schema": (Node, False),
    }
    for label, (schema, fits) in schemas.items():
        answer = said(define, "sample.node", 1, Node, schema=schema)
        refusal = "DefinitionError: sample.node: must have the schema of Node, extended"
        if answer != ("made" if fits else refusal):
            wrong.append((label, answer))
        elif fits:
            made = gives(define, "sample.node", 1, Node, schema=schema)
            sources = {"own": (), "one source": ("hr",), "two sources": ("hr", "crm")}
            expected = told(Node, *sources[label])
            if not looks_like(made, "sample.node", 1, Node, expected):
                wrong.append((label, "what was made"))
    assert not wrong, wrong


def four() -> dict[str, DocType[Record]]:
    kinds = {}
    for key, revision, record, schema in product(
        ("sample.node", "other.node"), (1, 2), (Node, Leaf), (False, True)
    ):
        given = schema_of(record)
        if schema:
            given = given.extended("hr", schema_of(Leaf))
        made = gives(define, key, revision, record, schema=given).doctype
        kinds[f"{key} {revision} {record.__name__} {schema}"] = made
    return kinds


def test_every_two_doctypes_side_by_side() -> None:  # noqa: C901  # one world
    kinds, again = four(), four()
    wrong = []
    for one, other in product(kinds, again):
        first, second = kinds[one], again[other]
        same = one == other
        if (first == second) is not same or (hash(first) == hash(second)) < same:
            wrong.append((one, other))
    records = {}
    for record, schema in product((Node, Leaf, OTHER), (False, True)):
        data = {"a": 1, "c": 1} | ({"hr.a": 1, "hr.c": 1} if schema else {})
        full = schema_of(record).extended("hr", schema_of(Leaf)) if schema else None
        answer = gives(record_from, record, data, full)
        assert type(answer) is Accepted, answer
        records[record, schema, 1] = answer.value
        equal = gives(record_from, record, data, full)
        assert type(equal) is Accepted, equal
        records[record, schema, 2] = equal.value
    for name, kind in [*kinds.items(), *reversed(kinds.items())]:
        key, revision, record_name, schema = name.split()
        chosen = {"Node": Node, "Leaf": Leaf}[record_name]
        said_here = [apart(kind.key), apart(kind.revision)]
        if said_here != [apart(key), apart(int(revision))]:
            wrong.append((name, said_here))
        elif kind.record is not chosen:
            wrong.append((name, "another class"))
        if repr(kind) != f"DocType({key}, revision {revision})":
            wrong.append((name, "what it shows"))
        for (record, extended_, _), value in records.items():
            fits = record is chosen
            fits = fits and str(extended_) == schema
            refusal = f"DefinitionError: {key}: must have a record of this DocType"
            answer = said(kind.checked, value)
            if answer != ("made" if fits else refusal):
                wrong.append((name, record.__name__, extended_, answer))
            elif fits and gives(kind.checked, value) is not value:
                wrong.append((name, "another record"))
    assert not wrong, wrong[:3]


def test_no_other_way_to_make_one() -> None:
    wrong = []
    made = define("sample.node", 1, Node)
    for args in ((), ("sample.node", 1, Node), (made,)):
        answer = said(DocType, *args)
        if not answer.startswith(("TypeError: ", "DefinitionError: doctype: ")):
            wrong.append((args, answer))
    for value in (None, 1, "a", Node, made, schema_of(Node)):
        answer = said(Defined, value)
        if answer != "DefinitionError: doctype: must be a DocType":
            wrong.append((value, answer))
    assert said(DocType, 0) == "DefinitionError: doctype: must be made by define"
    assert not wrong, wrong


def descriptor(
    key: str = "sample.node",
    revision: int = 1,
    record: type[Record] = Node,
    source: str = "hr",
    added: tuple[tuple[str, int, int | None], ...] = (("a", 9, None),),
) -> DocType[Record]:
    """Make a DocType with one added source, each part of which can be chosen."""
    members = tuple(
        Member(name, IntegerField(maximum=most))
        if default is None
        else Member(name, IntegerField(maximum=most), default=default)
        for name, most, default in added
    )
    schema = schema_of(record).extended(source, Schema("More", members))
    return gives(define, key, revision, record, schema=schema).doctype


def test_doctypes_that_differ_in_one_part_only() -> None:
    told_apart(
        *twice(
            descriptor,
            partial(descriptor, key="sample.nodes"),
            partial(descriptor, key="samples.node"),
            partial(descriptor, revision=2),
            partial(descriptor, record=OTHER),
            partial(descriptor, source="hrplus"),
            partial(descriptor, source="h"),
            partial(descriptor, added=(("ab", 9, None),)),
            partial(descriptor, added=(("a", 8, None),)),
            partial(descriptor, added=(("a", 9, 1),)),
            partial(descriptor, added=(("a", 9, None), ("b", 9, None))),
        )
    )
    plain_one = partial(define, "sample.node", 1, Node)
    told_apart(
        *twice(
            lambda: plain_one().doctype,
            lambda: gives(define, "sample.node", 1, OTHER).doctype,
            descriptor,
        )
    )
    told_apart(
        *twice(
            plain_one,
            partial(define, "sample.node", 2, Node),
            partial(define, "sample.node", 1, OTHER),
        )
    )


def record_with(source: str, record: type[Record] = Node) -> Record:
    data = {"a": 1, "c": 1, f"{source}.a": 1}
    schema = schema_of(record).extended(source, Schema("More", (WIDE,)))
    answer = gives(record_from, record, data, schema)
    assert type(answer) is Accepted, answer
    return answer.value


WIDE = Member("a", IntegerField(maximum=9))


def test_a_record_of_another_source_or_author_is_refused_each_time() -> None:
    sources = ("hr", "hrplus", "h", "crm")
    kinds = {}
    for source in sources:
        schema = schema_of(Node).extended(source, Schema("More", (WIDE,)))
        made = gives(define, "sample.node", 1, Node, schema=schema)
        kinds[source] = made.doctype
    words = "DefinitionError: sample.node: must have a record of this DocType"
    wrong = []
    for one, other in permutations(sources, 2):
        kind = kinds[one]
        fits = record_with(one)
        for bad in (record_with(other), record_with(one, OTHER)):
            again(words, partial(kind.checked, bad), partial(kind.checked, fits))
    assert not wrong, wrong[:3]


def test_every_refused_definition_stays_refused() -> None:
    good = partial(define, "sample.node", 1, Node)
    tenant = made_record(("a", "tenant"))
    leaf = schema_of(Leaf)
    cases = [
        (f"sample._a: {NAME}", partial(define, "sample._a", 1, Node)),
        (
            "sample.node: must have a whole number from 1",
            partial(define, "sample.node", 0, Node),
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
            partial(define, "sample.node", 1, Node, schema=leaf),
        ),
        ("doctype: must be a DocType", partial(Defined, None)),
    ]
    wrong = []
    for words, bad in cases:
        again(f"DefinitionError: {words}", bad, good)
    for key in ("sample.node", "sample.nodes", "sample.nod", "samples.node"):
        made = gives(define, key, 1, Node)
        if apart(made.doctype.key) != apart(key):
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
    answer = gives(record_from, Node, {"a": 1, "c": 1} | more, kind.schema)
    assert type(answer) is Accepted, answer
    return answer.value


class Capital(Record):
    A: Declared[int] = field(NODE_FIELDS[0])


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


def test_case_and_what_python_calls_equal_tell_doctypes_apart() -> None:
    def build(
        key: str = "sample.node", source: str = "crm", name: str = "a", tag: object = 1
    ) -> DocType[Record]:
        more = Schema("More", (Member(name, Tagged(tag)),))
        schema = schema_of(Node).extended(source, more)
        return gives(define, key, 1, Node, schema=schema).doctype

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
        data = dict.fromkeys(("a", "c", bad_kind.schema.members[-1].key), 1)
        bad = gives(record_from, Node, data, bad_kind.schema).value
        again(words, partial(kind.checked, bad), partial(kind.checked, fits))
    for tag in (True, 1.0, Decimal(1)):
        schema = Schema("Tags", (Member("a", Tagged(tag)),))
        again(
            "DefinitionError: sample.tags: must have the schema of Tags, extended",
            partial(define, "sample.tags", 1, Tags, schema=schema),
            partial(define, "sample.tags", 1, Tags),
        )
    for name in ("Tenant", "VERSION", "Version"):
        assert said(define, "sample.node", 1, made_record((name,))) == "made", name


def test_nothing_and_look_alikes_are_refused_in_a_definition() -> None:
    good = partial(define, "sample.node", 1, Node)
    for bad in (*NOTHINGS, None, namesake(int)(1)):
        words = "DefinitionError: sample.node: must have a whole number from 1"
        again(words, partial(define, "sample.node", bad, Node), good)
    for bad in NOTHINGS:
        words = "DefinitionError: sample.node: must have the schema of Node, extended"
        again(words, partial(define, "sample.node", 1, Node, schema=bad), good)
    look = gives(namesake(Schema), "Node", schema_of(Node).members)
    again(words, partial(define, "sample.node", 1, Node, schema=look), good)


def test_classes_that_only_look_like_what_is_asked_for() -> None:
    good = partial(define, "sample.node", 1, Node)
    look = authored("DocType")()
    again("DefinitionError: doctype: must be a DocType", partial(Defined, look), good)
    space: dict[str, object] = {"Base": Record, "Declared": Declared, "field": field}
    space["IntegerField"] = IntegerField
    body = "\n    a: Declared[int] = field(IntegerField())"
    gives(exec, "class Record(Base):" + body, space)
    assert said(define, "sample.node", 1, space["Record"]) == "made"


def test_a_key_of_another_class_than_text() -> None:
    again(
        "DefinitionError: sample.node: must be an owner and a name",
        partial(define, namesake(str)("sample.node"), 1, Node),
        partial(define, "sample.node", 1, Node),
    )


def test_a_subclass_of_a_doctype_is_none() -> None:
    made = gives(define, "sample.node", 1, Node)
    heir = object.__new__(namesake(DocType))
    for part in ("key", "revision", "record", "schema"):
        object.__setattr__(heir, part, getattr(made.doctype, part))
    again(
        "DefinitionError: doctype: must be a DocType",
        partial(Defined, heir),
        partial(Defined, made.doctype),
    )
