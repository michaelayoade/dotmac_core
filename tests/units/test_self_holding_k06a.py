"""What ``test_self_holding.py`` asks that needs K06a: a DocType."""

from fixed import gives, refuses
from test_self_holding import Holding, Numbered, Pair, numbered, time_limit

from dotmac_core.doctype import define
from dotmac_core.fields import DefinitionError
from dotmac_core.schema import Member, Schema, schema_of

#: Fails a comparison that has no end, here too.
__all__ = ["time_limit"]


def test_a_doctype_with_another_schema_is_refused() -> None:
    own = gives(numbered, 1)
    wrong = gives(
        Schema,
        gives(schema_of, own).name,
        (gives(Member, "x", Numbered(Pair(2, Holding()))),),
    )
    refuses(DefinitionError, define, "a.row", 1, own, schema=wrong)
