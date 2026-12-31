"""Every small case of declaring a field: names, places, and a second use."""

from itertools import product

from fixed import gives, said

from dotmac_core.declared import (
    Body,
    Declaration,
    Declared,
    check_name,
    field,
    is_declared,
)
from dotmac_core.schema import Record
from dotmac_core.text_field import TextField

KIND = TextField(max_length=3)

# Each name, and whether the paper takes it: ASCII letters, digits and _, not
# starting with a digit or _.
NAMES: list[tuple[object, bool]] = [
    ("a", True),
    ("A_1", True),
    ("a__b", True),
    ("_a", False),
    ("1a", False),
    ("a.b", False),
    ("a b", False),
    ("", False),
    ("\u00e9", False),
    ("a\u00e9", False),
    (1, False),
    (None, False),
    (b"a", False),
]
RULE = "must be ASCII letters, digits and _, starting with a letter"


def test_every_name() -> None:
    wrong = []
    for name, taken in NAMES:
        shown = name if type(name) is str else "1" if name == 1 else None
        shown = shown if shown is not None else "None" if name is None else "bytes"
        expected = "made" if taken else f"DefinitionError: {shown}: {RULE}"
        answer = said(check_name, name)
        if answer != expected:
            wrong.append((name, answer))
    assert not wrong, wrong[:3]


def test_every_second_setting_of_a_name_in_one_body() -> None:
    kinds = ("plain", "declared")
    wrong = []
    for names, first, second in product(
        (("a", "a", "b"), ("a", "b", "a"), ("b", "a", "a")), kinds, kinds
    ):
        body = Body()
        made = {"plain": 1, "declared": field(KIND)}
        answers = []
        seen = 0
        for name in names:
            value = made["plain"]
            if name == "a":
                value = made[first if seen == 0 else second]
                seen += 1
            answers.append(said(body.__setitem__, name, value))
        repeat = [n for n, name in enumerate(names) if name == "a"][1]
        refused = "declared" in (first, second)
        expected = ["made"] * 3
        if refused:
            expected[repeat] = "DefinitionError: a: must be there once"
        if answers != expected:
            wrong.append((names, first, second, answers))
    assert not wrong, wrong[:3]


def helper() -> object:
    return field(KIND)


def test_a_declaration_knows_its_place_and_keeps_its_first_name() -> None:
    outside_a_class = (field(KIND), helper())
    wrong = [
        ("no class", one)
        for one in outside_a_class
        if one.place is not None  # type: ignore[attr-defined]
    ]
    for names in (("x", "y"), ("y", "x")):
        declaration = field(KIND)
        for owner, name in zip((Body, Declaration), names, strict=True):
            declaration.__set_name__(owner, name)
        if declaration.name != names[0]:  # type: ignore[attr-defined]
            wrong.append(("name", names))
    for value, is_one in (
        (field(KIND), True),
        (KIND, False),
        (1, False),
        (None, False),
    ):
        if gives(is_declared, value) is not is_one:
            wrong.append(("is_declared", value))
    assert not wrong, wrong


def test_every_reading_of_a_value_and_two_records_side_by_side() -> None:
    wrong = []
    source = "class Two(Record):\n    a: Declared[str] = field(KIND)\n"
    source += "    b: Declared[str] = field(KIND)\n"
    space: dict[str, object] = {"Record": Record, "Declared": Declared}
    space |= {"field": field, "KIND": KIND}
    gives(exec, source, space)
    two = space["Two"]
    first = gives(two, a="p", b="q")  # type: ignore[arg-type]
    second = gives(two, a="r", b="s")  # type: ignore[arg-type]
    for one, said_values in ((first, "pq"), (second, "rs"), (first, "pq")):
        if (one.a, one.b) != tuple(said_values):  # type: ignore[attr-defined]
            wrong.append(("read", said_values))
    for name in ("a", "b"):
        declared = getattr(two, name)
        if declared.name != name or getattr(two, name) is not declared:
            wrong.append(("class", name))
        answer = said(declared.__get__, object(), object)
        if answer != "AttributeError: only a record holds values":
            wrong.append(("other", answer))
        answer = said(declared.__set__, first, "z")
        if answer != "AttributeError: a value can't be set":
            wrong.append(("set", answer))
    assert not wrong, wrong
