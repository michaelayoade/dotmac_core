"""Every small case of declaring a field: names, places, and a second use."""

from dataclasses import dataclass
from functools import cache, partial
from itertools import product
from operator import eq, ne
from typing import ClassVar, cast, final, override

from apart import apart, gives, namesake, said, twice
from fixed import again, told_apart
from fixed import namesake as stranger

from dotmac_core.declared import (
    Body,
    Declaration,
    Declared,
    check_name,
    field,
    is_declared,
)
from dotmac_core.fields import MISSING, Accepted, FieldType, Rejected, WrongType
from dotmac_core.nullable import Nullable
from dotmac_core.record import record_from, values_of
from dotmac_core.schema import Record
from dotmac_core.text_field import TextField


@cache
def the_kind() -> object:
    return TextField(max_length=3)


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
    KIND = gives(the_kind)  # noqa: N806
    kinds = ("plain", "declared")
    wrong = []
    for names, first, second in product(
        (("a", "a", "b"), ("a", "b", "a"), ("b", "a", "a")), kinds, kinds
    ):
        body = gives(Body)
        made = {"plain": 1, "declared": gives(field, KIND)}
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
    KIND = gives(the_kind)  # noqa: N806
    return gives(field, KIND)


def test_a_declaration_knows_its_place_and_keeps_its_first_name() -> None:  # noqa: C901  # one world
    KIND = gives(the_kind)  # noqa: N806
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
        declaration = gives(field, KIND)
        for owner, name in zip((Body, Declaration), names, strict=True):
            declaration.__set_name__(owner, name)
        if apart(declaration.name) != apart(names[0]):
            wrong.append(("name", names))
    for value, is_one in (
        (gives(field, KIND), True),
        (KIND, False),
        (1, False),
        (None, False),
    ):
        if gives(is_declared, value) is not is_one:
            wrong.append(("is_declared", value))
    assert not wrong, wrong


def test_every_reading_of_a_value_and_two_records_side_by_side() -> None:
    KIND = gives(the_kind)  # noqa: N806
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
    KIND = gives(the_kind)  # noqa: N806

    def declared(name: str, kind: TextField, default: str) -> object:
        one = gives(field, kind, default=default)
        one.__set_name__(Body, name)
        return one

    told_apart(
        *gives(
            twice,
            partial(declared, "a", KIND, "x"),
            partial(declared, "ab", KIND, "x"),
            partial(declared, "a", gives(TextField, max_length=4), "x"),
            partial(declared, "a", KIND, "y"),
        )
    )


def test_a_refused_name_stays_refused() -> None:
    KIND = gives(the_kind)  # noqa: N806
    wrong = []
    for bad in ("_a", "a.b", ""):
        words = f"DefinitionError: {bad}: {RULE}"
        again(words, partial(check_name, bad), partial(check_name, "a"))
    body = gives(Body)
    gives(body.__setitem__, "a", gives(field, KIND))
    gives(body.__setitem__, "ab", 1)
    other = gives(field, KIND)
    again(
        "DefinitionError: a: must be there once",
        partial(body.__setitem__, "a", other),
        partial(body.__setitem__, "ab", 2),
    )
    assert not wrong, wrong[:3]


def test_case_tells_declarations_apart() -> None:
    KIND = gives(the_kind)  # noqa: N806
    body = gives(Body)
    gives(body.__setitem__, "a", gives(field, KIND))
    again(
        "DefinitionError: a: must be there once",
        partial(body.__setitem__, "a", gives(field, KIND)),
        partial(body.__setitem__, "A", gives(field, KIND)),
    )


def test_names_of_classes_that_only_look_like_python() -> None:
    bad = namesake(str)("a")
    again(
        f"DefinitionError: a: {RULE}",
        partial(check_name, bad),
        partial(check_name, "a"),
    )


def test_one_declaration_in_each_of_two_classes_is_two() -> None:
    KIND = gives(the_kind)  # noqa: N806
    one = gives(field, KIND)
    claim = gives(eq, gives(field, KIND), one)
    assert claim

    def declared_first() -> type:
        class First(Record):
            a: Declared[str] = field(KIND)

        return First

    First = gives(declared_first)  # noqa: N806

    def declared_second() -> type:
        class Second(Record):
            a: Declared[str] = field(KIND)

        return Second

    Second = gives(declared_second)  # noqa: N806

    first, second = gives(getattr, First, "a"), gives(getattr, Second, "a")
    claim_2 = gives(getattr, First, "a")
    same = gives(eq, first, claim_2)
    assert same
    differs = gives(ne, first, second)
    assert differs
    both = gives(set, (first, second))
    assert len(both) == 2


@dataclass(frozen=True)
class Span:
    """A value that has no truth, as many an array or a query has none."""

    wide: int = 0

    def __bool__(self) -> bool:
        msg = "a span is neither true nor false"
        raise TypeError(msg)


@dataclass(frozen=True)
class Wider(Span):
    """A span of a subclass, as fixed as a span."""


@final
@dataclass(frozen=True, slots=True)
class Spans(FieldType[Span, WrongType]):
    """Takes the class that the host has loaded at the moment."""

    loaded: ClassVar[type[object]] = Span

    @property
    @override
    def value_type(self) -> type[Span]:
        return cast("type[Span]", Spans.loaded)

    @override
    def validate(self, value: object) -> Accepted[Span] | Rejected[WrongType]:
        if type(value) is Spans.loaded:
            return Accepted(cast("Span", value))
        return Rejected((WrongType(),))


def test_a_value_without_a_truth_is_read_on_every_way() -> None:
    def declared_spanned() -> type:
        class Spanned(Record):
            given: Declared[Span] = field(Spans())
            left_out: Declared[Span] = field(Spans(), default=Span(2))

        return Spanned

    Spanned = gives(declared_spanned)  # noqa: N806

    made = gives(record_from, Spanned, {"given": Span(1)})
    assert type(made) is Accepted, made
    record = made.value
    for name, wide in (("given", 1), ("left_out", 2)):
        for value in (
            gives(getattr, record, name),
            gives(gives(values_of, record).read, name, Span),
            gives(gives(values_of, record).read_by, name, Spans()),
        ):
            claim_1_12 = gives(eq, (type(value), value.wide), (Span, wide))
            assert claim_1_12


def test_a_value_of_the_class_from_before_a_reload_is_still_read() -> None:
    def declared_spanned() -> type:
        class Spanned(Record):
            given: Declared[Span] = field(Spans())

        return Spanned

    Spanned = gives(declared_spanned)  # noqa: N806

    record = gives(Spanned, given=Span(1))
    # What is loaded later is another class to the field that was declared.
    for later in (Wider, namesake(Span)):
        Spans.loaded = later
        try:
            answer = said(Spanned, given=later(1))
            assert answer == "RecordError: Spanned: given WrongType"
            value = gives(getattr, record, "given")
            claim = (type(value), value.wide) == (Span, 1)
            assert claim
        finally:
            Spans.loaded = Span


@final
@dataclass(frozen=True, slots=True)
class Widens(FieldType[Wider, WrongType]):
    """Takes a span of the subclass."""

    @property
    @override
    def value_type(self) -> type[Wider]:
        return Wider

    @override
    def validate(self, value: object) -> Accepted[Wider] | Rejected[WrongType]:
        if type(value) is Wider:
            return Accepted(value)
        return Rejected((WrongType(),))


def test_a_declaration_asked_about_another_record_hands_out_no_other_class() -> None:
    def declared_spanned() -> type:
        class Spanned(Record):
            given: Declared[Span] = field(Spans())

        return Spanned

    def declared_widened() -> type:
        class Widened(Record):
            given: Declared[Wider] = field(Widens())

        return Widened

    # A value of a subclass is not of the class either.
    own, other = gives(declared_spanned), gives(declared_widened)
    declaration = own.__dict__["given"]
    words = "AttributeError: only a record holds values"
    again(
        words,
        partial(declaration.__get__, gives(other, given=Wider(1)), own),
        partial(declaration.__get__, gives(own, given=Span(1)), own),
    )


def test_a_list_that_is_empty_is_still_no_record() -> None:
    KIND = gives(the_kind)  # noqa: N806

    def declared_shelf() -> type:
        class Shelf(list[int]):
            first = field(KIND)

        return Shelf

    Shelf = gives(declared_shelf)  # noqa: N806

    words = "AttributeError: only a record holds values"
    again(words, partial(getattr, Shelf(), "first"), partial(getattr, Shelf, "first"))


@cache
def optionally_class() -> type:
    class Optionally(Record):
        a: Declared[str | None] = field(Nullable(TextField(max_length=3)))

    return Optionally


def test_null_is_read_like_any_value() -> None:
    Optionally = gives(optionally_class)  # noqa: N806
    record = gives(Optionally, a=None)
    claim = gives(getattr, record, "a")
    assert claim is None


def test_only_a_declaration_of_this_very_class_is_one() -> None:
    on_it = object.__new__(namesake(Declaration))
    for other in (stranger(Declaration), on_it):
        claim_1_8 = gives(is_declared, other)
        assert claim_1_8 is False, other
