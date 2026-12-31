"""K06a DocType: the public calls, written by hand from docs/K06a-doctype.md."""

from types import SimpleNamespace

from fixed import gives, read

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import Defined, check_doctype, check_key, define
from dotmac_core.record import record_from
from dotmac_core.schema import Record, schema_of
from dotmac_core.text_field import TextField

MODULE = "dotmac_core.doctype"
#: Each public name and what it has.
MEMBERS = {
    "AnyDocType": {"key", "revision", "record", "schema"},
    "DocType": {"checked"},
    "Defined": {"doctype"},
    "check_key": set(),
    "check_doctype": set(),
    "define": set(),
}
#: Each callable and its parameters, as ``rows.MARKS`` says. No call makes a
#: ``DocType`` or an ``AnyDocType``, so neither stands here.
HOW = {
    "define": "key revision record *schema=",
    "Defined": "doctype",
    "DocType.checked": "record",
    "check_key": "key",
    "check_doctype": "doctype",
}


def world() -> SimpleNamespace:
    """The parts of the right calls."""

    def declare() -> type[Record]:
        class Node(Record):
            name: Declared[str] = field(TextField(max_length=9))

        return Node

    node = gives(declare)
    defined = gives(define, "sample.node", 1, node)
    doctype = read(defined, "doctype")
    answer = gives(record_from, node, {"name": "a"}, gives(schema_of, node))
    return SimpleNamespace(
        Node=node,
        doctype=doctype,
        record=read(answer, "value"),
    )


def right(w: SimpleNamespace) -> dict[str, tuple[object, dict[str, object]]]:
    """One right call of each, with every parameter."""
    schema = gives(schema_of, w.Node)
    checked = read(w.doctype, "checked")
    return {
        "define": (
            define,
            {"key": "sample.node", "revision": 1, "record": w.Node, "schema": schema},
        ),
        "Defined": (Defined, {"doctype": w.doctype}),
        "DocType.checked": (checked, {"record": w.record}),
        "check_key": (check_key, {"key": "sample.node"}),
        "check_doctype": (check_doctype, {"doctype": w.doctype}),
    }
