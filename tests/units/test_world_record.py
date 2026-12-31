"""Every small record with fields from elsewhere: two authors, and their parts."""

from itertools import permutations, product

from fixed import gives, said

from dotmac_core.declared import Declared, field
from dotmac_core.fields import Accepted
from dotmac_core.integer_field import IntegerField
from dotmac_core.record import part_of, record_from, values_of
from dotmac_core.schema import Member, Record, Schema, schema_of
from dotmac_core.text_field import TextField


class Base(Record):
    a: Declared[str] = field(TextField(max_length=3))
    b: Declared[int] = field(IntegerField(), default=1)


class Grading(Record):
    one: Declared[int] = field(IntegerField(), default=1)
    two: Declared[str] = field(TextField(max_length=3))
    three: Declared[int] = field(IntegerField(), default=3)


FIELDS = {
    "one": (IntegerField(), 1),
    "two": (TextField(max_length=3), None),
    "three": (IntegerField(), 3),
}
GIVEN = {"one": 11, "two": "x", "three": 33}


def authored(changed: str = "", place: int = 0) -> Schema:
    """Make the fields of a module from data, maybe one of them declared otherwise."""
    members = []
    for at, (first_name, (first_kind, first_default)) in enumerate(FIELDS.items()):
        name, kind, default = first_name, first_kind, first_default
        if at == place and changed == "kind":
            kind, default = TextField(max_length=9), None
        if at == place and changed == "default":
            default = 9 if default is not None else "z"
        if at == place and changed == "name":
            name = "other"
        rest = {} if default is None else {"default": default}
        members.append(Member(name, kind, **rest))
    return Schema("Grading", tuple(members))


def full_schema(sources: tuple[str, ...]) -> Schema:
    full = schema_of(Base)
    for source in sources:
        full = full.extended(source, schema_of(Grading))
    return full


def test_every_part_of_every_record_and_two_at_once() -> None:
    wrong = []
    records = []
    for sources in permutations(("hr", "hr2", "crm")):
        for offset in (0, 100):
            schema = full_schema(sources)
            data = {"a": "q"}
            said_values = {"a": ("q", True), "b": (1, False)}
            for source in sources:
                number = offset + len(source)
                data[f"{source}.one"] = number
                data[f"{source}.two"] = source[:3]
                said_values[f"{source}.one"] = (number, True)
                said_values[f"{source}.two"] = (source[:3], True)
                said_values[f"{source}.three"] = (3, False)
            answer = gives(record_from, Base, data, schema)
            assert isinstance(answer, Accepted)
            records.append((answer.value, sources, offset, said_values))
            data["a"] = "changed afterwards"
    for one, sources, offset, said_values in records + records[::-1]:
        held = {v.name: (v.value, v.given) for v in gives(values_of, one).items}
        if held != said_values or list(held) != list(said_values):
            wrong.append((sources, offset, "values"))
        for source in ("hr", "hr2", "crm"):
            part = gives(part_of, one, source, Grading)
            got = [(v.name, v.value, v.given) for v in values_of(part).items]
            number = offset + len(source)
            expected = [
                ("one", number, True),
                ("two", source[:3], True),
                ("three", 3, False),
            ]
            if got != expected or type(part) is not Grading:
                wrong.append((sources, offset, source, got))
    assert not wrong, wrong[:3]


def filled(*sources: tuple[str, Schema]) -> dict[str, object]:
    data: dict[str, object] = {"a": "q"}
    for source, more in sources:
        for member in more.members:
            whole = type(member.field) is IntegerField
            data[f"{source}.{member.name}"] = 1 if whole else "x"
    return data


def test_every_change_of_a_part_in_every_place() -> None:
    wrong = []
    refusal = "DefinitionError: hr: is not a part declared by Grading"
    for place, changed in product(range(3), ("", "kind", "default", "name")):
        more = authored(changed, place)
        schema = schema_of(Base).extended("hr", more)
        record = gives(record_from, Base, filled(("hr", more)), schema).value
        answer = said(part_of, record, "hr", Grading)
        if answer != ("made" if not changed else refusal):
            wrong.append((place, changed, answer))
    assert not wrong, wrong


def test_a_source_that_is_not_there_and_one_that_starts_alike() -> None:
    hr, custom = authored(), authored()
    schema = schema_of(Base).extended("hr", hr).extended("hrx", custom)
    data = filled(("hr", hr), ("hrx", custom))
    data |= {"hrx.one": 7}
    record = gives(record_from, Base, data, schema).value
    wrong = []
    for source, expected in (("hr", 1), ("hrx", 7), ("h", None), ("other", None)):
        answer = said(part_of, record, source, Grading)
        refusal = f"DefinitionError: {source}: is not a part declared by Grading"
        if answer != (refusal if expected is None else "made"):
            wrong.append((source, answer))
        elif expected is not None:
            part = gives(part_of, record, source, Grading)
            got = [v.name for v in values_of(part).items]
            if part.one != expected or got != ["one", "two", "three"]:
                wrong.append((source, got))
    assert not wrong, wrong


class Other(Record):
    a: Declared[str] = field(TextField(max_length=3))
    b: Declared[int] = field(IntegerField(), default=1)


def test_every_schema_that_is_not_that_of_the_record() -> None:
    wrong = []
    a, b = schema_of(Base).members
    kind = TextField(max_length=3)
    wrong_ones = {
        "name": Schema("Base2", (a, b)),
        "first": Schema("Base", (Member("a", TextField(max_length=4)), b)),
        "second": Schema("Base", (a, Member("b", IntegerField(), default=True and 2))),
        "equal": Schema("Base", (a, Member("b", IntegerField(), default=1.0 and 1))),
        "order": Schema("Base", (b, a)),
        "one": Schema("Base", (a,)),
        "more": Schema("Base", (a, b, Member("c", kind))),
    }
    for label, schema in wrong_ones.items():
        answer = said(record_from, Base, {"a": "q"}, schema)
        if label == "equal":
            expected = "made"
        else:
            expected = f"DefinitionError: {schema.name}: must be the schema of Base, "
            expected += "extended"
        if answer != expected:
            wrong.append((label, answer))
    for schema in (schema_of(Base), schema_of(Other)):
        answer = said(record_from, Base, {"a": "q"}, schema)
        expected = "made" if schema is schema_of(Base) else answer
        if schema is schema_of(Other):
            expected = "DefinitionError: Other: must be the schema of Base, extended"
        if answer != expected:
            wrong.append(("other", answer))
    assert not wrong, wrong
