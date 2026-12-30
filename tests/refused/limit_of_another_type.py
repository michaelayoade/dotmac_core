from decimal import Decimal

from dotmac_core.fields import TooSmall


def mixed(error: TooSmall[Decimal]) -> TooSmall[int]:
    return error  # expect-mypy: return-value expect-pyright: reportReturnType
