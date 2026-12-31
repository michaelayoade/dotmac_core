"""Every small way to make a DocType, and what two of them know of each other.

The expected answers come from the K06a paper. The paper names no order between two
refusals, so where two rules are broken either may be told.
"""

import re
from itertools import permutations, product

from fixed import gives, said

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import Defined, DocType, define
from dotmac_core.integer_field import IntegerField
from dotmac_core.record import record_from
from dotmac_core.schema import Member, Record, Schema, schema_of

KEY = re.compile(r"[A-Za-z][A-Za-z0-9_]*\.[A-Za-z][A-Za-z0-9_]*")
NAME = "must be an owner and a name"


class Node(Record):
    a: Declared[int] = field(IntegerField())
    b: Declared[int] = field(IntegerField(), default=1)
    c: Declared[int] = field(IntegerField())


class Leaf(Record):
    a: Declared[int] = field(IntegerField())
    b: Declared[int] = field(IntegerField(), default=1)
    c: Declared[int] = field(IntegerField())


def _another_author() -> type[Record]:
    class Node(Record):
        a: Declared[int] = field(IntegerField())
        b: Declared[int] = field(IntegerField(), default=1)
        c: Declared[int] = field(IntegerField())

    return Node


#: The same name and the same fields, from somebody else.
OTHER = _another_author()


PARTS = ("a", "B1", "a_", "a__b", "_bad", "1x", "", "a b", "\u00e9", "x.y")


def keys() -> list[object]:
    found: list[object] = [f"{o}.{n}" for o, n in product(PARTS, repeat=2)]
    found += ["a", "a.b.c", ".", ""]
    return found


def test_every_key() -> None:
    wrong = []
    for key in keys():
        answer = said(define, key, 1, Node)
        shown = key
        good = bool(KEY.fullmatch(str(key)))
        expected = "made" if good else f"DefinitionError: {shown}: {NAME}"
        if answer != expected:
            wrong.append((key, answer))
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


REVISIONS = (1, 2, 10**30, 0, -1, True, False, 1.0, "1", None)


def extended() -> Schema:
    return schema_of(Node).extended("hr", schema_of(Leaf))


def test_every_revision_of_every_schema() -> None:
    wrong = []
    for revision, schema in product(REVISIONS, (None, schema_of(Node), extended())):
        answer = said(define, "sample.node", revision, Node, schema=schema)
        whole = type(revision) is int and revision >= 1
        refusal = "DefinitionError: sample.node: must have a whole number from 1"
        if answer != ("made" if whole else refusal):
            wrong.append((revision, answer))
    assert not wrong, wrong


def made_record(names: tuple[str, ...]) -> type[Record]:
    body = [f"{name}: Declared[int] = field(IntegerField())" for name in names]
    space: dict[str, object] = {"Record": Record, "Declared": Declared}
    space |= {"field": field, "IntegerField": IntegerField}
    gives(exec, "\n    ".join(["class Made(Record):", *body]), space)
    return space["Made"]


def test_every_kept_name_in_every_place() -> None:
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
        for given in (None, schema, schema.extended("hr", schema_of(Leaf))):
            answer = said(define, "sample.node", 1, record, schema=given)
            if answer not in (said_ones or ["made"]):
                wrong.append((names, answer))
    # The same names, added by another source, say something else.
    for place, name in product(range(3), ("tenant", "version")):
        extra = [Member(n, IntegerField()) for n in ("x", "y", "z")]
        extra[place] = Member(name, IntegerField())
        schema = schema_of(Node).extended("hr", Schema("More", tuple(extra)))
        answer = said(define, "sample.node", 1, Node, schema=schema)
        if answer != "made":
            wrong.append((place, name, answer))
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


def test_every_two_doctypes_side_by_side() -> None:
    kinds, again = four(), four()
    wrong = []
    for one, other in product(kinds, again):
        first, second = kinds[one], again[other]
        same = one == other
        if (first == second) is not same or (hash(first) == hash(second)) < same:
            wrong.append((one, other))
    records = {
        (record, schema): gives(
            record_from,
            record,
            {"a": 1, "c": 1} | ({"hr.a": 1, "hr.c": 1} if schema else {}),
            schema_of(record).extended("hr", schema_of(Leaf)) if schema else None,
        ).value
        for record, schema in product((Node, Leaf, OTHER), (False, True))
    }
    for name, kind in [*kinds.items(), *reversed(kinds.items())]:
        key, revision, record_name, schema = name.split()
        if (kind.key, kind.revision, kind.record.__name__) != (
            key,
            int(revision),
            record_name,
        ) or repr(kind) != f"DocType({key}, revision {revision})":
            wrong.append((name, "what it says"))
        for (record, extended_), value in records.items():
            fits = record is {"Node": Node, "Leaf": Leaf}[record_name]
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
