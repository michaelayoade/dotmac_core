# mypy: misc
# pyright: reportAttributeAccessIssue
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.text_field import TextField

name = TextField(required=True, max_length=5)
name.max_length = 9
