# mypy: union-attr
# pyright: reportAttributeAccessIssue
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.text_field import TextField

name = TextField(required=True, max_length=5)
text = name.validate("a").value
