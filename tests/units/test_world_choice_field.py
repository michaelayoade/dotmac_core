"""Every small choice: each value of two lists, side by side."""

from enum import Enum, IntEnum
from functools import partial
from itertools import product
from weakref import proxy

from apart import NOTHINGS, apart, gives, said, several, twice
from fixed import again, read, told_apart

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


def test_every_value_of_two_lists_side_by_side() -> None:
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
    for kind, one in fields.items():
        if type(one) is not ChoiceField or one.choices is not kind:
            wrong.append((kind.__name__, "what was made"))
        if read(one, "value_type") is not kind:
            wrong.append((kind.__name__, read(one, "value_type")))
    for (kind, one), (label, value) in product(fields.items(), values.items()):
        answer = gives(one.validate, value)
        if label.startswith(f"{kind.__name__}."):
            fine = type(answer) is Accepted and answer.value is value
        else:
            fault = {"missing": IsMissing, "null": IsNull}.get(label, WrongType)
            fine = apart(answer) == (Rejected, several((fault,)))
        if not fine:
            wrong.append((kind.__name__, label, answer))
    assert not wrong, wrong[:3]


def test_a_choice_that_cannot_stand_in_any_place() -> None:
    wrong = []
    for place in range(3):
        values: list[object] = [1, 2, 3]
        values[place] = [1]
        made = Enum("Made", list(zip("abc", values, strict=True)))
        answer = said(ChoiceField, choices=made)
        if answer != "DefinitionError: choices: must hold only what can't change":
            wrong.append((place, answer))
    assert not wrong, wrong


def test_lists_tell_fields_apart_and_a_refusal_stays() -> None:
    told_apart(
        *gives(
            twice,
            partial(ChoiceField, choices=State),
            partial(ChoiceField, choices=Twin),
        )
    )
    listed = Enum("Listed", [("a", [1])])
    again(
        "DefinitionError: choices: must hold only what can't change",
        partial(ChoiceField, choices=listed),
        partial(ChoiceField, choices=State),
    )


def test_nothing_is_no_list_of_choices() -> None:
    words = "DefinitionError: choices: must be an enumeration with choices"
    for bad in (*NOTHINGS, None):
        again(
            words,
            partial(ChoiceField, choices=bad),
            partial(ChoiceField, choices=State),
        )


def test_what_only_looks_like_a_choice_is_none() -> None:
    number = IntEnum("Number", [("one", 1)])
    one = gives(ChoiceField, choices=number)
    claim = apart(gives(one.validate, 1))
    assert claim == (Rejected, several((WrongType,)))
    missing = Enum("Missing", [("a", 1)])
    claim_2 = said(ChoiceField, choices=missing)
    assert claim_2 == "made"


def test_a_reference_to_an_enumeration_is_none() -> None:
    class Behind(Enum):
        ONE = 1

    answer = said(ChoiceField, choices=proxy(Behind))
    rule = "must be an enumeration with choices"
    assert answer == f"DefinitionError: choices: {rule}", answer
