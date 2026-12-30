from dotmac_core.fields import Accepted
from dotmac_core.optional import Optional
from dotmac_core.text_field import TextField

outcome = Optional(TextField(max_length=5)).validate("a")
if isinstance(outcome, Accepted):
    text: str = outcome.value  # expect-mypy: assignment expect-pyright: reportAssignmentType
