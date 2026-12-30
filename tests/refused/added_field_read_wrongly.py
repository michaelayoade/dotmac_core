from dotmac_core.values import Values


def shade(values: Values) -> int | None:
    return values.read("custom.shade", str)  # expect-mypy: return-value expect-pyright: reportReturnType


def surely(values: Values) -> str:
    return values.read("custom.shade", str)  # expect-mypy: return-value expect-pyright: reportReturnType


class Point: ...


def pair(values: Values) -> tuple[int, int] | None:
    return values.read("custom.size", tuple)  # expect-mypy: return-value expect-pyright: reportReturnType


def outside(values: Values) -> Point | None:
    return values.read("custom.at", Point)  # expect-mypy: return-value expect-pyright: reportReturnType


class Reader[T]:
    def __init__(self, sample: T) -> None:
        self.kind = type(sample)

    def get(self, values: Values) -> T | None:
        return values.read("custom.size", self.kind)  # expect-mypy: return-value expect-pyright: reportReturnType
