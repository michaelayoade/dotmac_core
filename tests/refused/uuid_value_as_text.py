from dotmac_core.uuid_field import UuidField
from dotmac_core.fields import Accepted

outcome = UuidField(required=True).validate(None)
if isinstance(outcome, Accepted):
    value: str = outcome.value  # expect-mypy: assignment expect-pyright: reportAssignmentType
