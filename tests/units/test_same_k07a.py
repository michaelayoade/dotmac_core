"""What ``test_same.py`` asks that needs K07a: links, and the rows before them."""

from collections.abc import Callable
from operator import eq
from typing import Any

import pytest
from fixed import gives, refuses
from test_same import _twins
from test_same import test_a_class_in_a_written_type_is_itself_only as itself_only

from dotmac_core.declared import Declared
from dotmac_core.declared import field as declare
from dotmac_core.doctype import define
from dotmac_core.fields import DefinitionError
from dotmac_core.link import Link
from dotmac_core.same import is_same
from dotmac_core.schema import Member, Record, Schema
from dotmac_core.snapshot import Ref

#: The written types of ``test_same.py`` that hold a ``Ref``.
WRITTEN: tuple[Callable[[Any], object], ...] = (
    lambda x: Ref[x],
    lambda x: Declared[Ref[x] | None],
)


@pytest.mark.parametrize("hashed", [False, True], ids=["unhashable", "own hash"])
@pytest.mark.parametrize("written", WRITTEN, ids=["<lambda>2", "<lambda>19"])
def test_a_class_in_a_written_type_is_itself_only(
    written: Callable[[Any], object], *, hashed: bool
) -> None:
    itself_only(written, hashed=hashed)


@pytest.mark.parametrize("hashed", [False, True], ids=["unhashable", "own hash"])
def test_classes_are_the_same_by_identity_only(*, hashed: bool) -> None:
    one, two = _twins(hashed=hashed)
    claim = gives(is_same, (one,), (one,))
    assert claim
    claim_2 = not gives(is_same, one, two)
    assert claim_2
    claim_3 = not gives(is_same, (one,), (two,))
    assert claim_3
    first = gives(Member, "x", gives(Link, "s.a", Ref[one]))
    claim_4 = gives(is_same, first, gives(Member, "x", gives(Link, "s.a", Ref[one])))
    assert claim_4
    claim_5 = not gives(
        is_same, first, gives(Member, "x", gives(Link, "s.a", Ref[two]))
    )
    assert claim_5


@pytest.mark.parametrize("hashed", [False, True], ids=["unhashable", "own hash"])
def test_a_link_is_not_declared_as_one_to_another_class(*, hashed: bool) -> None:
    one, two = _twins(hashed=hashed)
    link = gives(Link, "s.a", Ref[two])

    def attempt() -> None:
        class Wrong(Record):
            x: Declared[Ref[one]] = declare(link)

    refused = refuses(DefinitionError, attempt)

    assert "must have its type written as" in refused.rule


@pytest.mark.parametrize("hashed", [False, True], ids=["unhashable", "own hash"])
def test_a_schema_does_not_turn_a_link_to_another_class(*, hashed: bool) -> None:
    one, two = _twins(hashed=hashed)

    def declared_row() -> type:
        class Row(Record):
            x: Declared[Ref[one]] = declare(gives(Link, "s.a", Ref[one]))

        return Row

    Row = gives(declared_row)  # noqa: N806

    made = gives(define, "s.row", 1, Row).doctype
    claim = gives(eq, made, gives(define, "s.row", 1, Row).doctype)
    assert claim
    claim_2 = gives(hash, made)
    claim_3 = gives(hash, gives(define, "s.row", 1, Row).doctype)
    assert claim_2 == claim_3
    other = gives(Schema, "Row", (gives(Member, "x", gives(Link, "s.a", Ref[two])),))
    refused = refuses(DefinitionError, define, "s.row", 1, Row, schema=other)
    assert str(refused) == "s.row: must have the schema of Row, extended"


@pytest.mark.parametrize("hashed", [False, True], ids=["unhashable", "own hash"])
def test_a_kind_of_a_twin_class_can_be_hashed(*, hashed: bool) -> None:
    one, _ = _twins(hashed=hashed)
    made = gives(define, "s.one", 1, one).doctype
    claim = gives(hash, made)
    claim_2 = gives(hash, gives(define, "s.one", 1, one).doctype)
    assert claim == claim_2
