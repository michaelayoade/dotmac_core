from enum import Enum


class State(Enum):
    OPEN = "open"


State.OPEN.more = []  # expect-mypy: attr-defined expect-pyright: reportAttributeAccessIssue
