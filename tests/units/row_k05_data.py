"""K05.1b and the modules of its paper's table: the public calls, written by hand.

One table for each module, in the shape of the other rows (``ROWS``). The calls
and their parameters are those of the module's paper (K05.1b names it). The
names of a module that no paper writes are listed as they are, so that a new
one is seen; they have no call here. ``DefinitionError`` and ``RecordError``
are not asked: two equal calls of theirs give two unequal errors.
"""

from collections.abc import Callable
from datetime import UTC, date, datetime
from decimal import Decimal
from enum import Enum
from types import SimpleNamespace
from typing import Any
from uuid import UUID

from fixed import gives

from dotmac_core.boolean_field import BooleanField
from dotmac_core.choice_field import ChoiceField
from dotmac_core.date_field import DateField
from dotmac_core.datetime_field import DateTimeField
from dotmac_core.decimal_field import (
    DecimalField,
    NotFinite,
    TooManyPlaces,
    TooManyWholeDigits,
)
from dotmac_core.declared import Declared, check_name, field, is_declared
from dotmac_core.fields import (
    Accepted,
    Caught,
    IsMissing,
    IsNull,
    NoAnswer,
    Rejected,
    TooLarge,
    TooSmall,
    WrongType,
    ask,
    is_tuple_of_faults,
    judge,
)
from dotmac_core.integer_field import IntegerField
from dotmac_core.nullable import Nullable
from dotmac_core.record import part_of, record_from, values_of
from dotmac_core.same import (
    is_data,
    is_same,
    is_same_type,
    is_set,
    is_tuple,
    is_union,
)
from dotmac_core.schema import (
    Member,
    Record,
    Refused,
    Schema,
    UnknownField,
    check_kind,
    extends,
    schema_of,
    whole_name,
)
from dotmac_core.text_field import (
    ForbiddenCharacter,
    IsEmpty,
    TextField,
    TooLong,
    TooShort,
)
from dotmac_core.unchangeable import (
    cannot_change,
    carried,
    holds_only_fixed,
    is_fixed_as_declared,
    makes_unchangeable,
)
from dotmac_core.uuid_field import UuidField
from dotmac_core.values import Value, Values

type Right = dict[str, tuple[object, dict[str, object]]]


class State(Enum):
    NEW = "new"


def table(
    module: str,
    members: dict[str, set[str]],
    how: dict[str, str],
    right: Callable[[SimpleNamespace], Right],
) -> SimpleNamespace:
    return SimpleNamespace(
        MODULE=f"dotmac_core.{module}",
        MEMBERS=members,
        HOW=how,
        world=world,
        right=right,
        __name__=module,
    )


def world() -> SimpleNamespace:
    """The parts of the right calls."""
    number = gives(IntegerField)

    def one_part() -> type[Record]:
        class One(Record):
            count: Declared[int] = field(number, default=1)

        return One

    def more_parts() -> type[Record]:
        class More(Record):
            size: Declared[int] = field(number, default=2)

        return More

    record = gives(one_part)
    more = gives(more_parts)
    schema = gives(schema_of, record)
    extended = gives(schema.extended, "hr", gives(schema_of, more))
    member = gives(Member, "count", number)
    value = gives(Value, "count", 1, given=True)
    return SimpleNamespace(
        number=number,
        record=record,
        more=more,
        schema=schema,
        extended=extended,
        member=member,
        value=value,
        values=gives(Values, (value,)),
        made=gives(record_from, record, {}, extended).value,
    )


def validated(kind: object, value: object) -> tuple[object, dict[str, object]]:
    asks: Any = kind
    return asks.validate, {"value": value}


def plain(call: object, **given: object) -> tuple[object, dict[str, object]]:
    return call, given


def same(_: SimpleNamespace) -> Right:
    return {
        "is_data": plain(is_data, value=1),
        "is_tuple": plain(is_tuple, value=()),
        "is_set": plain(is_set, value=frozenset()),
        "is_union": plain(is_union, written=int),
        "is_same_type": plain(is_same_type, one=int, other=int),
        "is_same": plain(is_same, one=1, other=1),
    }


def schema(w: SimpleNamespace) -> Right:
    return {
        "check_kind": plain(check_kind, name="count", kind=w.number),
        "Refused": plain(Refused, name="count", errors=()),
        "UnknownField": plain(UnknownField, name="count"),
        "Member": plain(Member, name="count", field=w.number, default=1, source="hr"),
        "Schema": plain(Schema, name="One", members=(w.member,)),
        "Schema.extended": plain(
            w.schema.extended, source="hr", more=gives(schema_of, w.more)
        ),
        "Schema.validate": plain(w.schema.validate, given={}),
        "Schema.part": plain(w.extended.part, source="hr"),
        "schema_of": plain(schema_of, record=w.record),
        "extends": plain(extends, schema=w.extended, own=w.schema),
        "whole_name": plain(whole_name, source="hr", name="count"),
    }


def declared(w: SimpleNamespace) -> Right:
    return {
        "field": plain(field, kind=w.number, default=1),
        "is_declared": plain(is_declared, value=1),
        "check_name": plain(check_name, name="count"),
    }


def values(w: SimpleNamespace) -> Right:
    return {
        "Value": plain(Value, name="count", value=1, given=True),
        "Values": plain(Values, items=(w.value,)),
        "Values.of": plain(w.values.of, name="count"),
        "Values.read": plain(w.values.read, name="count", kind=int),
        "Values.read_by": plain(w.values.read_by, name="count", kind=w.number),
    }


def unchangeable(w: SimpleNamespace) -> Right:
    return {
        "holds_only_fixed": plain(holds_only_fixed, choice=State.NEW),
        "cannot_change": plain(cannot_change, value=1),
        "makes_unchangeable": plain(makes_unchangeable, kind=type(w.number)),
        "carried": plain(carried, value=(1,)),
        "is_fixed_as_declared": plain(is_fixed_as_declared, value=(1,)),
    }


def fields(w: SimpleNamespace) -> Right:
    return {
        "IsMissing": plain(IsMissing),
        "IsNull": plain(IsNull),
        "WrongType": plain(WrongType),
        "TooSmall": plain(TooSmall, minimum=1),
        "TooLarge": plain(TooLarge, maximum=1),
        "Accepted": plain(Accepted, value=1),
        "Rejected": plain(Rejected, errors=()),
        "NoAnswer": plain(NoAnswer, raised="ValueError"),
        "Caught": plain(Caught, raised=""),
        "ask": plain(ask, kind=w.number, value=1),
        "judge": plain(judge, kind=w.number, value=1),
        "is_tuple_of_faults": plain(is_tuple_of_faults, errors=()),
    }


def record(w: SimpleNamespace) -> Right:
    return {
        "record_from": plain(record_from, record=w.record, given={}, schema=w.schema),
        "values_of": plain(values_of, record=w.made),
        "part_of": plain(part_of, record=w.made, source="hr", part=w.more),
    }


def choice_field(_: SimpleNamespace) -> Right:
    return {
        "ChoiceField": plain(ChoiceField, choices=State),
        "ChoiceField.validate": validated(gives(ChoiceField, choices=State), State.NEW),
    }


def integer_field(w: SimpleNamespace) -> Right:
    return {
        "IntegerField": plain(IntegerField, minimum=1, maximum=2),
        "IntegerField.validate": validated(w.number, 1),
    }


def text_field(_: SimpleNamespace) -> Right:
    return {
        "IsEmpty": plain(IsEmpty),
        "ForbiddenCharacter": plain(ForbiddenCharacter, position=0),
        "TooShort": plain(TooShort, minimum=2, actual=1),
        "TooLong": plain(TooLong, maximum=1, actual=2),
        "TextField": plain(TextField, max_length=9, min_length=1),
        "TextField.validate": validated(gives(TextField, max_length=9), "a"),
    }


def decimal_field(_: SimpleNamespace) -> Right:
    one = Decimal(1)
    number = gives(DecimalField, max_digits=5, decimal_places=2)
    limits = {"max_digits": 5, "decimal_places": 2, "minimum": one, "maximum": one}
    return {
        "NotFinite": plain(NotFinite),
        "TooManyWholeDigits": plain(TooManyWholeDigits, maximum=1, actual=2),
        "TooManyPlaces": plain(TooManyPlaces, maximum=1, actual=2),
        "DecimalField": (DecimalField, limits),
        "DecimalField.validate": validated(number, one),
    }


def boolean_field(_: SimpleNamespace) -> Right:
    return {
        "BooleanField": plain(BooleanField),
        "BooleanField.validate": validated(gives(BooleanField), value=True),
    }


def uuid_field(_: SimpleNamespace) -> Right:
    return {
        "UuidField": plain(UuidField),
        "UuidField.validate": validated(gives(UuidField), UUID(int=1)),
    }


def date_field(_: SimpleNamespace) -> Right:
    day = date(2026, 1, 1)
    return {
        "DateField": plain(DateField, minimum=day, maximum=day),
        "DateField.validate": validated(gives(DateField), day),
    }


def datetime_field(_: SimpleNamespace) -> Right:
    moment = datetime(2026, 1, 1, tzinfo=UTC)
    return {
        "DateTimeField": plain(DateTimeField, minimum=moment, maximum=moment),
        "DateTimeField.validate": validated(gives(DateTimeField), moment),
    }


def nullable(w: SimpleNamespace) -> Right:
    return {
        "Nullable": plain(Nullable, field=w.number),
        "Nullable.validate": validated(gives(Nullable, w.number), None),
    }


ROWS = (
    table(
        "same",
        {
            "Data": set(),
            "is_data": set(),
            "is_tuple": set(),
            "is_set": set(),
            "is_union": set(),
            "is_same_type": set(),
            "is_same": set(),
        },
        {
            "is_data": "value",
            "is_tuple": "value",
            "is_set": "value",
            "is_union": "written",
            "is_same_type": "one other",
            "is_same": "one other",
        },
        same,
    ),
    table(
        "schema",
        {
            "check_kind": set(),
            "Refused": {"name", "errors"},
            "UnknownField": {"name"},
            "SchemaFault": set(),
            "RecordError": set(),
            "Member": {
                "name",
                "field",
                "default",
                "source",
                "key",
                "required",
                "basic",
                "takes_null",
                "value_type",
                "written_type",
                "validate",
            },
            "Schema": {"name", "members", "extended", "part", "validate"},
            "extends": set(),
            "Record": set(),
            "schema_of": set(),
            "whole_name": set(),
        },
        {
            "check_kind": "name kind",
            "Refused": "name errors",
            "UnknownField": "name",
            "Member": "name field *default= *source=",
            "Schema": "name members",
            "Schema.extended": "source more",
            "Schema.validate": "given",
            "Schema.part": "source",
            "schema_of": "record",
            "extends": "schema own",
            "whole_name": "source name",
        },
        schema,
    ),
    table(
        "declared",
        {
            "Declaration": {"field", "default", "place", "name"},
            "Declared": set(),
            "is_declared": set(),
            "check_name": set(),
            "Body": set(),
            "field": set(),
        },
        {"field": "kind *default=", "is_declared": "value", "check_name": "name"},
        declared,
    ),
    table(
        "values",
        {
            "Value": {"name", "value", "given"},
            "Values": {"items", "of", "read", "read_by"},
            "Holder": set(),
        },
        {
            "Value": "name value given",
            "Values": "items",
            "Values.of": "name",
            "Values.read": "name kind",
            "Values.read_by": "name kind",
        },
        values,
    ),
    table(
        "unchangeable",
        {
            "Spelling": {"alias"},
            "Said": {"value_type", "written_type", "basic", "takes_null"},
            "holds_only_fixed": set(),
            "cannot_change": set(),
            "makes_unchangeable": set(),
            "carried": set(),
            "is_fixed_as_declared": set(),
        },
        {
            "holds_only_fixed": "choice",
            "cannot_change": "value",
            "makes_unchangeable": "kind",
            "carried": "value",
            "is_fixed_as_declared": "value",
        },
        unchangeable,
    ),
    table(
        "fields",
        {
            "Missing": {"MISSING"},
            "MISSING": set(),
            "IsMissing": set(),
            "IsNull": set(),
            "WrongType": set(),
            "Absence": set(),
            "TooSmall": {"minimum"},
            "TooLarge": {"maximum"},
            "Accepted": {"value"},
            "Rejected": {"errors"},
            "DefinitionError": set(),
            "is_text": set(),
            "shown": set(),
            "named": set(),
            "before_brackets": set(),
            "in_brackets": set(),
            "needs_brackets": set(),
            "is_class": set(),
            "Field": {"basic", "validate", "value_type", "written_type"},
            "KeepsIdentity": set(),
            "FieldType": {
                "accepts",
                "basic",
                "validate",
                "value_type",
                "written_type",
            },
            "derives": set(),
            "absence": set(),
            "check_whole": set(),
            "Ordered": set(),
            "check_order": set(),
            "outside": set(),
            "NoAnswer": set(),
            "Caught": {"raised"},
            "ask": set(),
            "judge": set(),
            "is_tuple_of_faults": set(),
        },
        {
            "IsMissing": "",
            "IsNull": "",
            "WrongType": "",
            "TooSmall": "minimum",
            "TooLarge": "maximum",
            "Accepted": "value",
            "Rejected": "errors",
            "NoAnswer": "raised",
            "Caught": "raised=",
            "ask": "kind value",
            "judge": "kind value",
            "is_tuple_of_faults": "errors",
        },
        fields,
    ),
    table(
        "record",
        {"record_from": set(), "values_of": set(), "part_of": set()},
        {
            "record_from": "record given schema=",
            "values_of": "record",
            "part_of": "record source part",
        },
        record,
    ),
    table(
        "choice_field",
        {
            "ChoiceFault": set(),
            "ChoiceField": {"choices", "validate", "value_type"},
        },
        {"ChoiceField": "*choices", "ChoiceField.validate": "value"},
        choice_field,
    ),
    table(
        "integer_field",
        {
            "IntegerFault": set(),
            "IntegerField": {"minimum", "maximum", "validate", "value_type"},
        },
        {"IntegerField": "*minimum= *maximum=", "IntegerField.validate": "value"},
        integer_field,
    ),
    table(
        "text_field",
        {
            "IsEmpty": set(),
            "ForbiddenCharacter": {"position"},
            "TooShort": {"minimum", "actual"},
            "TooLong": {"maximum", "actual"},
            "TextFault": set(),
            "TextField": {"max_length", "min_length", "validate", "value_type"},
        },
        {
            "IsEmpty": "",
            "ForbiddenCharacter": "position",
            "TooShort": "minimum actual",
            "TooLong": "maximum actual",
            "TextField": "*max_length *min_length=",
            "TextField.validate": "value",
        },
        text_field,
    ),
    table(
        "decimal_field",
        {
            "NotFinite": set(),
            "TooManyWholeDigits": {"maximum", "actual"},
            "TooManyPlaces": {"maximum", "actual"},
            "DigitFault": set(),
            "DecimalFault": set(),
            "DecimalField": {
                "max_digits",
                "decimal_places",
                "minimum",
                "maximum",
                "validate",
                "value_type",
            },
        },
        {
            "NotFinite": "",
            "TooManyWholeDigits": "maximum actual",
            "TooManyPlaces": "maximum actual",
            "DecimalField": "*max_digits *decimal_places *minimum= *maximum=",
            "DecimalField.validate": "value",
        },
        decimal_field,
    ),
    table(
        "date_field",
        {
            "DateFault": set(),
            "DateField": {"minimum", "maximum", "validate", "value_type"},
        },
        {"DateField": "*minimum= *maximum=", "DateField.validate": "value"},
        date_field,
    ),
    table(
        "datetime_field",
        {
            "NotUtc": set(),
            "DateTimeFault": set(),
            "DateTimeField": {"minimum", "maximum", "validate", "value_type"},
        },
        {"DateTimeField": "*minimum= *maximum=", "DateTimeField.validate": "value"},
        datetime_field,
    ),
    table(
        "nullable",
        {"Nullable": {"field", "basic", "validate", "value_type", "written_type"}},
        {"Nullable": "field", "Nullable.validate": "value"},
        nullable,
    ),
    table(
        "boolean_field",
        {"BooleanFault": set(), "BooleanField": {"validate", "value_type"}},
        {"BooleanField": "", "BooleanField.validate": "value"},
        boolean_field,
    ),
    table(
        "uuid_field",
        {"UuidFault": set(), "UuidField": {"validate", "value_type"}},
        {"UuidField": "", "UuidField.validate": "value"},
        uuid_field,
    ),
)
