"""Every small case of declaring a field: names, places, and a second use."""

from functools import partial
from itertools import product

from apart import alike, apart, gives, namesake, said
from fixed import again

from dotmac_core.declared import (
    Body,
    Declaration,
    Declared,
    check_name,
    field,
    is_declared,
)
from dotmac_core.fields import MISSING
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
        elif taken and gives(check_name, name) is not None:
            wrong.append((name, "something was given"))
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
        kept = {name: body.get(name) for name in names}
        stands = made[first] if refused else made[second]
        if answers == expected and kept["a"] is not stands:
            wrong.append((names, first, second, "what is kept"))
        if answers != expected:
            wrong.append((names, first, second, answers))
    assert not wrong, wrong[:3]


def helper() -> object:
    return field(KIND)


def test_a_declaration_knows_its_place_and_keeps_its_first_name() -> None:  # noqa: C901  # one world
    wrong = []
    for default in ((), ("z",)):
        keywords = {"default": default[0]} if default else {}
        for one in (gives(field, KIND, **keywords), helper()):
            if type(one) is not Declaration or one.field is not KIND:
                wrong.append(("made", one))
            elif one.place is not None or apart(one.name) != apart(""):
                wrong.append(("no class", one))
        one = gives(field, KIND, **keywords)
        if one.default is not (default[0] if default else MISSING):
            wrong.append(("default", one.default))
    for names in (("x", "y"), ("y", "x")):
        declaration = field(KIND)
        for owner, name in zip((Body, Declaration), names, strict=True):
            declaration.__set_name__(owner, name)
        if apart(declaration.name) != apart(names[0]):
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
    first = gives(two, a="p", b="q")
    second = gives(two, a="r", b="s")
    for one, said_values in ((first, "pq"), (second, "rs"), (first, "pq")):
        if apart((one.a, one.b)) != apart(tuple(said_values)):
            wrong.append(("read", said_values))
    for name in ("a", "b"):
        declared = getattr(two, name)
        second = getattr(two, name)
        kept = declared.field is KIND and declared.default is MISSING
        if apart(declared.name) != apart(name) or second is not declared or not kept:
            wrong.append(("class", name))
        answer = said(declared.__get__, object(), object)
        if answer != "AttributeError: only a record holds values":
            wrong.append(("other", answer))
        answer = said(declared.__set__, first, "z")
        if answer != "AttributeError: a value can't be set":
            wrong.append(("set", answer))
    assert not wrong, wrong


def test_declarations_differ_in_one_part() -> None:
    # The place of a declaration is not promised to count, so it stays None here.
    def declared(name: str, kind: TextField, default: str) -> object:
        one = field(kind, default=default)
        one.__set_name__(Body, name)
        return one

    wrong = alike(
        partial(declared, "a", KIND, "x"),
        partial(declared, "ab", KIND, "x"),
        partial(declared, "a", TextField(max_length=4), "x"),
        partial(declared, "a", KIND, "y"),
    )
    assert not wrong, wrong


def test_a_refused_name_stays_refused() -> None:
    wrong = []
    for bad in ("_a", "a.b", ""):
        words = f"DefinitionError: {bad}: {RULE}"
        again(words, partial(check_name, bad), partial(check_name, "a"))
    body = Body()
    body["a"] = field(KIND)
    body["ab"] = 1
    other = field(KIND)
    again(
        "DefinitionError: a: must be there once",
        partial(body.__setitem__, "a", other),
        partial(body.__setitem__, "ab", 2),
    )
    assert not wrong, wrong[:3]


def test_case_tells_declarations_apart() -> None:
    body = Body()
    body["a"] = field(KIND)
    again(
        "DefinitionError: a: must be there once",
        partial(body.__setitem__, "a", field(KIND)),
        partial(body.__setitem__, "A", field(KIND)),
    )


def test_names_of_classes_that_only_look_like_python() -> None:
    bad = namesake(str)("a")
    again(
        f"DefinitionError: a: {RULE}",
        partial(check_name, bad),
        partial(check_name, "a"),
    )


def test_one_declaration_in_each_of_two_classes_is_two() -> None:
    one = gives(field, KIND)
    assert gives(field, KIND) == one

    class First(Record):
        a: Declared[str] = field(KIND)

    class Second(Record):
        a: Declared[str] = field(KIND)

    first, second = gives(getattr, First, "a"), gives(getattr, Second, "a")
    assert first == gives(getattr, First, "a")
    assert first != second
    assert len({first, second}) == 2
