from dotmac_core.fields import Accepted
from dotmac_core.integer_field import IntegerField

outcome = IntegerField(required=True).validate(1)
if isinstance(outcome, Accepted):
    text: str = outcome.value  # expect-mypy: assignment expect-pyright: reportAssignmentType
