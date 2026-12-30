from datetime import datetime

from dotmac_core.date_field import DateField
from dotmac_core.fields import Accepted

outcome = DateField(required=True).validate(None)
if isinstance(outcome, Accepted):
    value: datetime = outcome.value  # expect-mypy: assignment expect-pyright: reportAssignmentType
