def double(value):  # expect-mypy: no-untyped-def expect-pyright: reportUnknownParameterType expect-pyright: reportMissingParameterType
    return value  # expect-mypy: misc expect-pyright: reportUnknownVariableType
