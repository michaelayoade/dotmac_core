from dotmac_core.optional import Optional

nothing: object = Optional("text")  # expect-mypy: arg-type expect-pyright: reportArgumentType expect-pyright: reportUnknownVariableType
