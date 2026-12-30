from dotmac_core.choice_field import ChoiceField

state = ChoiceField(required=True, choices=["open"])  # expect-mypy: arg-type expect-mypy: var-annotated expect-pyright: reportArgumentType expect-pyright: reportUnknownVariableType
