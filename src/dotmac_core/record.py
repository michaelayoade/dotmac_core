"""Records from outside data, and records with fields from elsewhere."""

from collections.abc import Mapping
from dataclasses import replace

from dotmac_core.declared import check_name
from dotmac_core.fields import Accepted, DefinitionError, Rejected
from dotmac_core.same import is_same
from dotmac_core.schema import Record, Schema, SchemaFault, schema_of
from dotmac_core.values import Values


def _made[R: Record](record: type[R], schema: Schema, values: Values) -> R:
    one = object.__new__(record)
    one.__described__ = schema
    one.__values__ = values
    return one


def record_from[R: Record](
    record: type[R], given: Mapping[str, object], schema: Schema | None = None
) -> Accepted[R] | Rejected[SchemaFault]:
    """Make a record from data, or say everything that is wrong."""
    own = schema_of(record)
    judge = own if schema is None else schema
    if judge.name != own.name or not is_same(judge.part(""), own.members):
        rule = f"must be the schema of {record.__name__}, extended"
        raise DefinitionError(judge.name, rule)
    answer = judge.validate(given)
    if isinstance(answer, Rejected):
        return answer
    return Accepted(_made(record, judge, answer.value))


def values_of(record: Record) -> Values:
    """Give all values of a record, those of added fields too."""
    return record.__values__


def part_of[P: Record](record: Record, source: str, part: type[P]) -> P:
    """Give the fields of one source as the record that declared them."""
    check_name(source)
    own = schema_of(part)
    if not is_same(record.__described__.part(source), own.members):
        raise DefinitionError(source, f"is not a part declared by {part.__name__}")
    before = f"{source}."
    held = tuple(
        replace(one, name=one.name.removeprefix(before))
        for one in record.__values__.items
        if one.name.startswith(before)
    )
    return _made(part, own, Values(held))
