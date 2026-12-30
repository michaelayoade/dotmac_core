from datetime import date

from dotmac_core.datetime_field import DateTimeField

seen = DateTimeField(
    required=True,
    minimum=date(2026, 1, 1),  # expect-mypy: arg-type expect-pyright: reportArgumentType
)
