from dotmac_core.text_field import TextField

name = TextField(required=True, max_length=5)
text = name.validate("a").value  # expect-mypy: union-attr expect-mypy: misc expect-pyright: reportAttributeAccessIssue expect-pyright: reportUnknownMemberType expect-pyright: reportUnknownVariableType
