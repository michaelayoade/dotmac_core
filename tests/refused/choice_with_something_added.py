from enum import Enum


class State(Enum):
    OPEN = "open"


State.OPEN.more = "x"  # expect-mypy: attr-defined expect-pyright: reportAttributeAccessIssue
