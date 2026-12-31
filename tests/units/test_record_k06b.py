"""What ``test_record.py`` asks of a record that needs K06b: a snapshot."""

from copy import copy, deepcopy
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from operator import eq
from typing import override
from uuid import UUID

import pytest
from fixed import gives

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.fields import Absence, Accepted, FieldType, Rejected, absence
from dotmac_core.schema import Record, schema_of
from dotmac_core.snapshot import Ref


class Colour(Enum):
    """Its values are markers: each is itself only."""

    RED = object()


@dataclass(frozen=True)
class Note:
    part: object


@pytest.mark.parametrize(
    "setting",
    [
        object(),
        Colour.RED,
        frozenset({Note(float("nan"))}),
        frozenset({Note(Decimal("NaN"))}),
        UUID(int=1, is_safe="safe"),
    ],
    ids=["marker", "choice", "no number", "no decimal", "odd UUID"],
)
def test_a_copy_still_belongs_to_its_kind(setting: object) -> None:
    @dataclass(frozen=True)
    class Marked(FieldType[str, Absence]):
        setting: object

        @override
        @property
        def value_type(self) -> type[str]:
            return str

        @override
        def validate(self, value: object) -> Accepted[str] | Rejected[Absence]:
            return Accepted(value) if type(value) is str else absence(value)

    def declared_row() -> type:
        class Row(Record):
            x: Declared[str] = field(Marked(setting))

        return Row

    Row = gives(declared_row)  # noqa: N806

    doc = gives(define, "sample.row", 1, Row).doctype
    row = Row(x="a")
    for duplicate in (copy, deepcopy):
        copied = gives(duplicate, row)
        assert copied is row
        claim_1_8 = gives(doc.checked, copied)
        assert claim_1_8 is row
        claim_2_8 = gives(gives(duplicate, doc).checked, row)
        assert claim_2_8 is row
    claim = gives(
        eq,
        gives(
            define, "sample.row", 1, Row, schema=gives(deepcopy, gives(schema_of, Row))
        ).doctype,
        doc,
    )
    assert claim
    shot = gives(gives(Ref, doc, UUID(int=2)).at, doc, 1, row)
    claim_2 = gives(eq, gives(gives(deepcopy, shot).next, row).version, 2)
    assert claim_2
