"""Every small case of "the same": what a value or a written type is built from.

A case is built from a description, and two cases are the same exactly if their
descriptions are equal. The descriptions are plain tuples of labels.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal
from itertools import permutations, product
from typing import Any, Literal, Union

from fixed import gives

from dotmac_core.same import is_same, is_same_type


class _Every(type):
    def __eq__(cls, other: object) -> bool:
        return True

    def __hash__(cls) -> int:
        return 0


def _author() -> type[object]:
    class Same(metaclass=_Every):
        pass

    return Same


#: Two authors' classes, alike in name and equal for Python.
First, Second = _author(), _author()


@dataclass(frozen=True)
class Three:
    one: object
    two: object
    three: object
    unseen: object = field(default=None, compare=False)


@dataclass
class Changing:
    one: object
    two: object
    three: object


#: A label, and how to make its value anew. No two labels are the same value.
ATOMS: dict[str, Callable[[], object]] = {
    "1": lambda: int("1"),
    "True": lambda: True,
    "1.0 float": lambda: float("1"),
    "Decimal 1.0": lambda: Decimal("1.0"),
    "Decimal 1.00": lambda: Decimal("1.00"),
    "0.0": lambda: float("0"),
    "-0.0": lambda: float("-0"),
    "a": lambda: "a",
    "None": lambda: None,
    "First": lambda: First,
    "Second": lambda: Second,
}
PARTS = ("1", "True", "a")
CLASSES: dict[str, type[object]] = {
    "int": int,
    "str": str,
    "bytes": bytes,
    "First": First,
    "Second": Second,
}


def value(spec: tuple[str, ...]) -> object:
    form, *parts = spec
    if form == "atom":
        return ATOMS[parts[0]]()
    made = [ATOMS[one]() for one in parts]
    if form == "tuple":
        return tuple(made)
    if form == "set":
        return frozenset(made)
    if form == "shared":  # one object where one label stands twice
        inner = {one: (ATOMS[one](),) for one in parts}
        return tuple(inner[one] for one in parts)
    if form == "data":
        return Three(*made, unseen=object())
    return (Three(frozenset(made[:2]), made[2], None),)


def descriptions() -> list[tuple[str, ...]]:
    found: list[tuple[str, ...]] = [("atom", one) for one in ATOMS]
    for form in ("tuple", "data", "deep", "shared"):
        found += [(form, *parts) for parts in product(PARTS, repeat=3)]
    found += [("tuple", "1", "1"), ("tuple", "a")]
    found += [("set", "a", "Decimal 1.0"), ("set", "a", "Decimal 1.00")]
    found += [("set", "1", "a"), ("set", "True", "a"), ("set", "a"), ("set", "1")]
    # A set of 1 and True holds only one of them, and which is Python's choice:
    # no description puts both into one set.
    return [
        one
        for one in found
        if not (one[0] == "deep" and {"1", "True"} <= set(one[1:3]))
    ]


def meaning(spec: tuple[str, ...]) -> object:
    form, *parts = spec
    if form == "set":
        return form, frozenset(parts)
    if form == "deep":  # the first two parts are a set, in no order
        return form, frozenset(parts[:2]), parts[2]
    return spec


def test_every_pair_of_values() -> None:
    specs = descriptions()
    made = [(value(one), value(one), meaning(one)) for one in specs]
    wrong = []
    compared = 0
    for at, (one, _, said) in enumerate(made):
        for to, (_, other, too) in enumerate(made):
            answer = gives(is_same, one, other)
            compared += 1
            if answer is not (said == too):
                wrong.append((specs[at], specs[to], answer))
    assert compared == 121 * 121
    assert not wrong, wrong[:3]


def test_a_value_that_holds_itself_and_one_that_changes() -> None:
    wrong = []
    for at, label in product(range(3), ("True", "a", "1")):
        one, other = Changing(1, 1, 1), Changing(1, 1, 1)
        for whole in (one, other):
            whole.one = whole.two = whole.three = whole
            setattr(whole, ("one", "two", "three")[(at + 1) % 3], 1)
        name = ("one", "two", "three")[at]
        setattr(one, name, ATOMS["1"]())
        setattr(other, name, ATOMS["1"]())
        answers = [gives(is_same, one, other)]
        setattr(other, name, ATOMS[label]())
        answers.append(gives(is_same, one, other))
        setattr(other, name, ATOMS["1"]())
        answers.append(gives(is_same, one, other))
        right = [True, label == "1", True]
        if [a is r for a, r in zip(answers, right, strict=True)] != [True] * 3:
            wrong.append((at, label, answers))
    assert not wrong, wrong


def written(spec: tuple[str, ...]) -> object:
    form, *parts = spec
    made: list[Any] = [CLASSES.get(one, one) for one in parts]
    if form == "class":
        return made[0]
    if form == "tuple":
        return tuple[*made]
    if form == "list":  # the arguments of a function type stand in a list
        return Callable[made, int]
    if form == "or":
        return made[0] | made[1] | made[2]
    if form == "Union":
        return Union[tuple(made)]  # noqa: UP007  # both ways of writing it
    return Literal[tuple({"1": 1, "True": True, "a": "a"}[one] for one in parts)]


def sense(spec: tuple[str, ...]) -> object:
    form, *parts = spec
    if form in ("or", "Union"):
        said = frozenset(parts)
        return ("class", *said) if len(said) == 1 else ("union", said)
    if form == "Literal":
        return form, frozenset(parts)
    return spec


def types() -> list[tuple[str, ...]]:
    names = ("int", "str", "bytes")
    found = [("class", one) for one in CLASSES]
    for form in ("tuple", "list"):
        found += [(form, *parts) for parts in product(names, repeat=3)]
        found += [(form, "int", "str"), (form, "int")]
    for form in ("or", "Union"):
        found += [(form, *parts) for parts in permutations(names)]
        found += [(form, "int", "int", "str"), (form, "str", "str", "str")]
    for place in range(3):
        for one in ("First", "Second"):
            parts = ["int", "int", "int"]
            parts[place] = one
            found.append(("tuple", *parts))
    found += [("Literal", one) for one in PARTS]
    found += [("Literal", "1", "a"), ("Literal", "a", "1"), ("Literal", "True", "a")]
    return found


def test_an_answer_is_the_same_each_time() -> None:
    wrong = []
    for one, other, same in (
        ((1,), (True,), False),
        ((1,), (1,), True),
        (Decimal("1.0"), Decimal("1.00"), False),
    ):
        answers = [gives(is_same, one, other) for _ in range(3)]
        if any(answer is not same for answer in answers):
            wrong.append((one, other, answers))
    for one, other, same in ((int, str, False), (tuple[int], tuple[int], True)):
        answers = [gives(is_same_type, one, other) for _ in range(3)]
        if any(answer is not same for answer in answers):
            wrong.append((one, other, answers))
    assert not wrong, wrong


def test_every_pair_of_written_types() -> None:
    specs = types()
    made = [(written(one), written(one), sense(one)) for one in specs]
    wrong = []
    for at, (one, _, said) in enumerate(made):
        for to, (_, other, too) in enumerate(made):
            answer = gives(is_same_type, one, other)
            if answer is not (said == too):
                wrong.append((specs[at], specs[to], answer))
    assert not wrong, wrong[:3]


def test_texts_that_begin_alike_are_not_the_same() -> None:
    wrong = []
    for short, long in (("point", "points"), ("crm.point", "crm.points"), ("", "a")):
        for one, other in permutations((short, long)):
            for first, second in (
                (one, other),
                ((one,), (other,)),
                (frozenset({one}), frozenset({other})),
                (Three(one, 1, 1), Three(other, 1, 1)),
            ):
                if gives(is_same, first, second) is not False:
                    wrong.append((first, second))
            if gives(is_same_type, Literal[one], Literal[other]) is not False:
                wrong.append(("written", one, other))
    assert not wrong, wrong[:3]
