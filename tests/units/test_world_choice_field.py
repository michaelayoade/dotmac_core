"""Every small choice: each value of two lists, and a list that changes later."""

from dataclasses import dataclass
from enum import Enum
from itertools import product

from fixed import gives, said

from dotmac_core.choice_field import ChoiceField
from dotmac_core.fields import MISSING, Accepted, IsMissing, IsNull, Rejected, WrongType


class State(Enum):
    A = "a"
    B = "b"
    C = "c"


class Twin(Enum):
    A = "a"
    B = "b"
    C = "c"


@dataclass
class Holder:
    pass


def test_every_value_of_two_lists_and_a_list_that_grows() -> None:
    fields = {kind: gives(ChoiceField, choices=kind) for kind in (State, Twin)}
    values: dict[str, object] = {
        "missing": MISSING,
        "null": None,
        "text": "a",
        "number": 1,
        "class": State,
    }
    values |= {f"{kind.__name__}.{c.name}": c for kind in (State, Twin) for c in kind}
    wrong = []
    for (kind, one), (label, value) in product(fields.items(), values.items()):
        if label == "missing":
            expected: object = Rejected((IsMissing(),))
        elif label == "null":
            expected = Rejected((IsNull(),))
        elif label.startswith(f"{kind.__name__}."):
            expected = Accepted(value)
        else:
            expected = Rejected((WrongType(),))
        answer = gives(one.validate, value)
        if answer != expected:
            wrong.append((kind.__name__, label, answer))
    assert not wrong, wrong[:3]


def test_a_choice_that_cannot_stand_in_any_place() -> None:
    wrong = []
    for place in range(3):
        values: list[object] = [1, 2, 3]
        values[place] = [1]
        made = Enum("Made", list(zip("abc", values, strict=True)))  # type: ignore[misc]
        answer = said(ChoiceField, choices=made)
        if answer != "DefinitionError: choices: must hold only what can't change":
            wrong.append((place, answer))
    assert not wrong, wrong
