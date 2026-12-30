from dotmac_core.schema import Values


def shade(values: Values) -> int | None:
    return values.read("custom.shade", str)  # expect-mypy: return-value expect-mypy: arg-type expect-pyright: reportReturnType


def surely(values: Values) -> str:
    return values.read("custom.shade", str)  # expect-mypy: return-value expect-pyright: reportReturnType
