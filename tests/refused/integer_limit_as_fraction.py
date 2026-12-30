from dotmac_core.integer_field import IntegerField

quantity = IntegerField(required=True, minimum=0.5)  # expect-mypy: arg-type expect-pyright: reportArgumentType
