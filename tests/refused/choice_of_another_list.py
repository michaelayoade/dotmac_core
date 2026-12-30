from enum import Enum

from dotmac_core.choice_field import ChoiceField


class State(Enum):
    OPEN = "open"


class Other(Enum):
    OPEN = "open"


def mixed(field: ChoiceField[State]) -> ChoiceField[Other]:
    return field  # expect-mypy: return-value expect-pyright: reportReturnType

