from dotmac_core.decimal_field import DecimalField

rate = DecimalField(
    required=True,
    max_digits=5,
    decimal_places=2,
    maximum=1.5,  # expect-mypy: arg-type expect-pyright: reportArgumentType
)
