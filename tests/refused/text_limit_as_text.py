# mypy: arg-type
# pyright: reportArgumentType
from dotmac_core.text_field import TextField

name = TextField(required=True, max_length="5")
