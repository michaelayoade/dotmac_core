from dotmac_core.boolean_field import BooleanField
from dotmac_core.fields import Accepted

outcome = BooleanField().validate(None)
if isinstance(outcome, Accepted):
    value: str = outcome.value  # expect-mypy: assignment expect-pyright: reportAssignmentType
