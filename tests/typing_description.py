"""Descriptions, as both type checkers see them."""

from typing import assert_type

from dotmac_core.declared import Declared, field
from dotmac_core.description import Constraint, Description, constraints_of
from dotmac_core.doctype import (
    AnyDocType,
    define,
)
from dotmac_core.schema import Member, Record
from dotmac_core.text_field import TextField


class Node(Record):
    """A record with a kind."""

    name: Declared[str] = field(TextField(max_length=9))


class Tag(Record):
    """A record with another kind."""

    name: Declared[str] = field(TextField(max_length=9))


NODE = define("sample.node", 1, Node).doctype
about = Description(NODE)
assert_type(about, Description)
assert_type(about.doctype, AnyDocType)
assert_type(about.fields, tuple[Member, ...])
assert_type(about.beside, tuple[Member, ...])
constraints = constraints_of(about.fields[0])
assert_type(constraints, tuple[Constraint, ...])
assert_type(constraints[0].name, str)
assert_type(constraints[0].value, object)

# One made in the call, and descriptions of several kinds side by side.
several = (Description(define("sample.tag", 1, Tag).doctype), about)
assert_type(several, tuple[Description, Description])
