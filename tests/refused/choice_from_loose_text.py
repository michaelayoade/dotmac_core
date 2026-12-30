from dotmac_core.choice_field import ChoiceField

state = ChoiceField(choices=["open"])  # expect-mypy: arg-type expect-mypy: var-annotated expect-pyright: reportArgumentType expect-pyright: reportUnknownVariableType
