# mypy: assignment
# pyright: reportAssignmentType
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.text_field import TextField

name = TextField(required=True, max_length=5)
outcome = name.validate("a")
if isinstance(outcome, Accepted):
    number: int = outcome.value
