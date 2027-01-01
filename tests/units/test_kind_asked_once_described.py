"""D-125, DEC-053, where a description or a doctype is read: 0.2.

The other cases are in ``test_kind_asked_once.py``, which 0.1 runs alone.
"""

from collections.abc import Iterator

import pytest
from fixed import gives, read, said
from kind_table import (
    ASKED,
    GONE,
    MEANWHILE,
    ROADS,
    SAYS,
    Told,
    Writes,
    before_and_after,
    change,
    declared,
    reset,
)

from dotmac_core.description import Constraint, constraints_of
from dotmac_core.doctype import define
from dotmac_core.record import record_from
from dotmac_core.same import is_same
from dotmac_core.schema import Member, Schema, schema_of
from dotmac_core.text_field import TextField
from dotmac_core.unchangeable import cannot_change


@pytest.fixture(autouse=True)
def table() -> Iterator[None]:
    reset()
    yield
    SAYS.clear()
    MEANWHILE.clear()


@pytest.mark.parametrize("road", ROADS)
def test_nothing_is_asked_again_also_when_the_entry_is_gone(road: str) -> None:
    made = gives(declared, ROADS[road](Told()))
    record = gives(made, a=1)
    change("of", GONE)
    change("basic", GONE)
    ASKED.clear()
    member = schema_of(made).members[0]
    claim = read(gives(made, a=2), "a") == 2 and read(record, "a") == 1
    assert claim
    claim = read(member, "value_type") is int and read(member, "written_type") is int
    assert claim
    gives(constraints_of, member)
    extended = gives(schema_of(made).extended, "more", schema_of(made))
    gives(extended.part, "more")
    claim = gives(is_same, schema_of(made), schema_of(made))
    assert claim
    claim = not ASKED
    assert claim, ASKED


@pytest.mark.parametrize("road", ROADS)
def test_the_description_says_what_was_judged(road: str) -> None:
    first = TextField(max_length=3)
    change("basic", first)
    change("of", tuple)
    change("written", tuple[int, int])
    member = gives(Member, "a", ROADS[road](Writes()))
    shown = gives(repr, member)
    change("basic", TextField(max_length=9))
    change("written", tuple[str, str])
    change("of", str)
    claim = read(member, "value_type") is tuple
    assert claim
    claim = read(member, "written_type") == tuple[int, int]
    assert claim
    claim = read(member, "basic") is first
    assert claim
    limits = [(one.name, one.value) for one in gives(constraints_of, member)]
    claim = ("max_length", 3) in limits
    assert claim, limits
    claim = gives(repr, member) == shown and "Said" not in shown
    assert claim, shown


@pytest.mark.parametrize("which", ["value_type", "basic", "null", "brackets"])
def test_one_declared_before_and_one_after_are_not_the_same(which: str) -> None:
    before, after = before_and_after(which)
    old, new = schema_of(before), schema_of(after)
    claim = gives(is_same, old, new) is False
    assert claim
    for given, record in ((new, before), (old, after)):
        refused = said(record_from, record, {"a": 1}, given)
        claim = refused.startswith("DefinitionError")
        assert claim, refused
        refused = said(define, "app.made", 1, record, schema=given)
        claim = refused.startswith("DefinitionError")
        assert claim, refused


def test_what_is_kept_leaves_a_member_unchangeable() -> None:
    change("of", tuple)
    change("written", tuple[int, int])
    member = gives(Member, "a", Writes())
    claim = gives(cannot_change, member)
    assert claim
    schema = gives(Schema, "Shape", (member,))
    gives(Constraint, "shape", schema)
