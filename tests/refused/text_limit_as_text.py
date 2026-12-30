from dotmac_core.text_field import TextField

name = TextField(required=True, max_length="5")  # expect-mypy: arg-type expect-pyright: reportArgumentType
