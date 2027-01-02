"""D-133, D-134: what comes from outside gets a typed answer, never an exception.

Each case carries the number of its row in ``docs/kernel-plan/evidence/D-133-table.md``.
"""

import gc
import weakref
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from functools import cache, partial
from typing import ClassVar, NoReturn, cast, override

import pytest
from fixed import gives, said

from dotmac_core.conformance import problems
from dotmac_core.declared import Declared, field
from dotmac_core.fields import (
    Accepted,
    DefinitionError,
    FieldType,
    Rejected,
    WrongType,
    absence,
)
from dotmac_core.nullable import Nullable
from dotmac_core.record import record_from, values_of
from dotmac_core.schema import Record, Refused, UnknownField, schema_of
from dotmac_core.text_field import TextField
from dotmac_core.values import Values


@cache
def Example() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Example(Record):
            __qualname__ = "Example"

            name: Declared[str] = field(TextField(max_length=9))
            note: Declared[str | None] = field(
                Nullable(TextField(max_length=9)), default=None
            )

        return Example

    return gives(build)


W = "wrong type"
MISSING_NAME = "name is missing"


def answer(given: object) -> object:
    """What ``Schema.validate`` and ``record_from`` say, which has to be one thing.

    ``W`` for ``WrongType`` alone; the faults as (name, fault) pairs; or the values.
    """
    judged = gives(gives(schema_of, Example()).validate, given)
    made = gives(record_from, Example(), given)
    # Put into our own words before they are compared: a name may be the host's.
    one, other = gives(_told, judged), gives(_told, made)
    assert one == other, "record_from says something else"
    return one


def _told(judged: Accepted[object] | Rejected[object]) -> object:
    if isinstance(judged, Rejected):
        if judged.errors == (WrongType(),):
            return W
        return [_said(fault) for fault in judged.errors]
    held_in = judged.value
    values = values_of(held_in) if isinstance(held_in, Record) else held_in
    assert isinstance(values, Values)
    return {one.name: one.value for one in values.items}


def _said(fault: object) -> tuple[str, str]:
    if isinstance(fault, UnknownField):
        return (str.__str__(fault.name), "unknown")
    assert isinstance(fault, Refused)
    (error,) = fault.errors
    return (fault.name, type(error).__name__)


def held(name: object) -> dict[str, object]:
    return {"name": name, "note": None}


UNKNOWN_ZZ = [("zz", "unknown")]


class Pairs(Mapping[object, object]):
    """A mapping that is no dictionary; it finds a name by which object it is."""

    def __init__(self, *pairs: tuple[object, object]) -> None:
        self.pairs = pairs
        self.noted: list[object] = []

    @override
    def __iter__(self) -> Iterator[object]:
        self.noted.append("iter")
        return iter([name for name, _ in self.pairs])

    @override
    def __getitem__(self, name: object) -> object:
        self.noted.append(name)
        for one, value in self.pairs:
            if one is name:
                return value
        raise KeyError

    @override
    def __len__(self) -> int:
        self.noted.append("len")
        return len(self.pairs)

    @override
    def keys(self):  # noqa: ANN201  # only noted
        self.noted.append("keys")
        raise AssertionError

    @override
    def items(self):  # noqa: ANN201  # only noted
        self.noted.append("items")
        raise AssertionError

    @override
    def get(self, key: object, default: object = None) -> object:
        self.noted.append("get")
        raise AssertionError

    @override
    def __contains__(self, name: object) -> bool:
        self.noted.append("in")
        raise AssertionError

    def __bool__(self) -> bool:
        self.noted.append("bool")
        raise AssertionError


def boom(what: str) -> NoReturn:
    """Raise as a broken method of the host does."""
    raise RuntimeError(what)


def anew(text: str) -> str:
    return "".join(list(text))


def dead_proxy() -> object:
    class Gone(dict[object, object]):
        pass

    one = Gone()
    proxy = weakref.proxy(one)
    del one
    gc.collect()
    return proxy


class Text(str):
    """A text of the host's own class."""

    __slots__ = ("__weakref__",)


class NoHash(Text):
    __slots__ = ()
    __hash__: ClassVar[None] = None


class HashRaises(Text):
    __slots__ = ()

    @override
    def __hash__(self) -> int:
        msg = "hash"
        raise RuntimeError(msg)


class EqRaises(Text):
    __slots__ = ()

    @override
    def __eq__(self, other: object) -> bool:
        boom("eq")

    __hash__ = str.__hash__


class EqualsNothing(Text):
    __slots__ = ()

    @override
    def __eq__(self, other: object) -> bool:
        return False

    __hash__ = str.__hash__


class OtherHash(Text):
    __slots__ = ()

    @override
    def __hash__(self) -> int:
        return 7


class AnyCase(Text):
    __slots__ = ()

    @override
    def __eq__(self, other: object) -> bool:
        return isinstance(other, str) and str.lower(self) == str.lower(other)

    @override
    def __hash__(self) -> int:
        return hash(str.lower(self))


class NotShown(Text):
    __slots__ = ()

    @override
    def __str__(self) -> str:
        msg = "str"
        raise RuntimeError(msg)

    @override
    def __format__(self, spec: str) -> str:
        boom("format")


class ClassRaises:
    @property
    @override
    def __class__(self) -> type:
        boom("class")

    @__class__.setter
    def __class__(self, one: type) -> None:
        raise RuntimeError


class SaysText:
    @property
    @override
    def __class__(self) -> type:
        return str

    @__class__.setter
    def __class__(self, one: type) -> None:
        raise RuntimeError


def living_text_proxy() -> object:
    held_on = Text("name")
    _KEPT.append(held_on)
    return weakref.proxy(held_on)


_KEPT: list[object] = []


def test_s5_an_unknown_name_is_told_as_a_plain_text() -> None:
    judged = gives(gives(schema_of, Example()).validate, {Text("zz"): 1, "name": "a"})
    assert isinstance(judged, Rejected)
    classes = gives(lambda: [type(one.name) for one in judged.errors])
    assert classes == [str]


# ---- keys

ODD_KEYS: dict[str, Callable[[], object]] = {
    "list": lambda: ["a"],
    "set": lambda: {"a"},
    "dictionary": lambda: {"a": 1},
    "bytearray": lambda: bytearray(b"a"),
}


@pytest.mark.parametrize("key", ODD_KEYS.values(), ids=ODD_KEYS)
def test_k1_only_a_key_that_is_no_text(key: Callable[[], object]) -> None:
    assert answer(Pairs((key(), "a"))) == W


def test_k2_a_name_beside_a_key_that_cannot_be_hashed() -> None:
    assert answer(Pairs(("name", "a"), (["a"], "a"))) == W
    assert answer(Pairs((["a"], "a"), ("name", "a"))) == W


@pytest.mark.parametrize("key", [["a"], 1], ids=["list", "number"])
def test_k3_an_unknown_name_beside_a_key_that_is_no_text(key: object) -> None:
    assert answer(Pairs(("zz", "a"), (key, "a"))) == W
    assert answer(Pairs((key, "a"), ("zz", "a"))) == W


def test_k4_two_equal_keys_that_are_no_text() -> None:
    assert answer(Pairs((1, "a"), (True, "a"))) == W


@pytest.mark.parametrize(
    "key", [dead_proxy, living_text_proxy], ids=["dead", "living text"]
)
def test_k5_a_key_that_is_a_proxy(key: Callable[[], object]) -> None:
    assert answer(Pairs((key(), "a"))) == W


@pytest.mark.parametrize("key", [ClassRaises, SaysText], ids=["raises", "says str"])
def test_k6_a_key_that_is_asked_for_its_class(key: Callable[[], object]) -> None:
    assert answer(Pairs((key(), "a"))) == W


class NoValueForOddKeys(Pairs):
    @override
    def __getitem__(self, name: object) -> object:
        if type(name) is not str:
            boom("no value")
        return super().__getitem__(name)


@pytest.mark.parametrize("key", [["a"], 1], ids=["list", "number"])
def test_k7_no_value_is_asked_where_a_key_is_no_text(key: object) -> None:
    assert answer(NoValueForOddKeys((key, "a"))) == W


def test_k8_a_text_of_a_class_of_the_host_is_a_name() -> None:
    assert answer(Pairs((Text("name"), "a"))) == held("a")


def test_k9_a_text_without_a_hash_is_a_name() -> None:
    assert answer(Pairs((NoHash("name"), "a"))) == held("a")


def test_k10_an_unknown_text_without_a_hash() -> None:
    assert answer(Pairs(("name", "a"), (NoHash("zz"), "a"))) == UNKNOWN_ZZ


def test_k11_a_text_whose_hash_raises() -> None:
    assert answer(Pairs((HashRaises("name"), "a"))) == held("a")
    assert answer(Pairs(("name", "a"), (HashRaises("zz"), "a"))) == UNKNOWN_ZZ


def test_k12_a_text_whose_equality_raises() -> None:
    assert answer(Pairs((EqRaises("name"), "a"))) == held("a")
    assert answer({EqRaises("name"): "a"}) == held("a")


def test_k13_an_unknown_text_whose_equality_raises() -> None:
    assert answer(Pairs(("name", "a"), (EqRaises("zz"), "a"))) == UNKNOWN_ZZ


@pytest.mark.parametrize("kind", [EqualsNothing, OtherHash])
def test_k14_a_text_that_compares_in_its_own_way(kind: type[str]) -> None:
    assert answer(Pairs((kind("name"), "a"))) == held("a")


def test_k15_a_text_that_equals_in_any_case_is_judged_by_its_letters() -> None:
    want = [("name", "IsMissing"), ("NAME", "unknown")]
    assert answer(Pairs((AnyCase("NAME"), "a"))) == want


def test_k16_a_name_given_twice_has_the_last_value() -> None:
    assert answer(Pairs((anew("name"), "a"), (anew("name"), "b"))) == held("b")


def test_k17_a_text_without_a_hash_and_a_plain_one_with_its_letters() -> None:
    assert answer(Pairs((NoHash("name"), "a"), ("name", "b"))) == held("b")
    assert answer(Pairs(("name", "a"), (NoHash("name"), "b"))) == held("b")


def _loud() -> type[str]:
    """Make a text class of the host whose every special method raises.

    What ``str`` has, so that a new Python brings its own, and what a class of a
    text can add that a question about it would reach.
    """

    def raises(*_: object, **__: object) -> NoReturn:
        boom("a text was asked")

    has = {name for name in dir(str) if name.startswith("__")}
    kept = {"__new__", "__init__", "__class__", "__doc__"}
    kept |= {"__init_subclass__", "__subclasshook__"}
    asked = (has - kept) | {"__bool__", "__reversed__", "__getattr__", "__index__"}
    body: dict[str, object] = dict.fromkeys(asked, raises)
    body |= {"__slots__": (), "__class__": property(raises)}
    return type("Loud", (str,), body)


def test_k19_nothing_of_the_class_of_a_text_is_asked() -> None:
    loud = _loud()
    assert answer(Pairs((loud("name"), "a"))) == held("a")
    assert answer(Pairs(("name", "a"), (loud("zz"), "a"))) == UNKNOWN_ZZ


def test_k18_a_name_that_cannot_be_shown_is_told() -> None:
    want = "RecordError: Example: zz UnknownField"
    got = said(Example(), **{"name": "a", NotShown("zz"): 1})
    assert got == want
    assert answer(Pairs(("name", "a"), (NotShown("zz"), 1))) == UNKNOWN_ZZ


# ---- what is given


def test_g1_a_dead_proxy() -> None:
    assert answer(dead_proxy()) == W
    one = Text("a")
    proxy = weakref.proxy(one)
    del one
    gc.collect()
    assert answer(proxy) == W


class Held(dict[object, object]):
    """A dictionary of the host, to which a weak reference can be made."""


class HeldPairs(Pairs):
    pass


@pytest.mark.parametrize(
    "one",
    [lambda: Held(name="a"), lambda: HeldPairs(("name", "a"))],
    ids=["dictionary", "mapping"],
)
def test_g2_a_living_proxy_is_judged_as_its_mapping(
    one: Callable[[], object],
) -> None:
    made = one()
    assert answer(weakref.proxy(made)) == held("a")


def test_g3_a_living_proxy_of_something_else_and_a_reference() -> None:
    one = Text("a")
    assert answer(weakref.proxy(one)) == W
    assert answer(weakref.ref(one)) == W


def _says_class(raised: type[Exception]) -> object:
    class Says:
        @property
        @override
        def __class__(self) -> type:
            raise raised

        @__class__.setter
        def __class__(self, one: type) -> None:
            raise RuntimeError

    return Says()


def test_g4_what_raises_when_asked_for_its_class() -> None:
    assert answer(_says_class(RuntimeError)) == W


def test_g5_what_raises_attribute_error_when_asked_for_its_class() -> None:
    assert answer(_says_class(AttributeError)) == W


class SaysFive:
    @property
    @override
    def __class__(self) -> object:
        return 5

    @__class__.setter
    def __class__(self, one: type) -> None:
        raise RuntimeError


def test_g6_a_class_that_is_no_class() -> None:
    assert answer(SaysFive()) == W


class Unhashed(type):
    __hash__: ClassVar[None] = None

    @override
    def __eq__(cls, other: object) -> bool:
        return cls is other


class HashRaisesMeta(type):
    @override
    def __hash__(cls) -> int:
        msg = "hash"
        raise RuntimeError(msg)


@pytest.mark.parametrize("meta", [Unhashed, HashRaisesMeta])
def test_g7_a_class_that_cannot_be_hashed(meta: type) -> None:
    assert answer(meta("Odd", (), {})()) == W


@pytest.mark.parametrize("meta", [Unhashed, HashRaisesMeta])
def test_g8_an_odd_dictionary_that_cannot_be_told_for_one(meta: type) -> None:
    assert answer(meta("Odd", (dict,), {})(name="a")) == W


def test_g8_an_odd_dictionary_whose_class_raises() -> None:
    class Odd(dict[object, object]):
        @property
        @override
        def __class__(self) -> type:
            boom("class")

        @__class__.setter
        def __class__(self, one: type) -> None:
            raise RuntimeError

    assert answer(Odd(name="a")) == W


def test_g9_a_dictionary_that_says_it_is_a_number() -> None:
    class SaysInt(dict[object, object]):
        @property
        @override
        def __class__(self) -> type:
            return int

        @__class__.setter
        def __class__(self, one: type) -> None:
            raise RuntimeError

    assert answer(SaysInt(name="a")) == held("a")


class NoIteration(dict[object, object]):
    __iter__: ClassVar[None] = None


class IterationGivesFive(dict[object, object]):
    @override
    def __iter__(self) -> Iterator[object]:
        return cast("Iterator[object]", 5)


@pytest.mark.parametrize("given", [NoIteration(), IterationGivesFive()])
def test_g11_what_a_dictionary_raises_when_walked_comes_out(given: object) -> None:
    for call in (
        partial(gives(schema_of, Example()).validate, given),
        partial(record_from, Example(), given),
    ):
        got = said(call)
        assert got.startswith("TypeError: ")


@pytest.mark.parametrize(
    "given",
    [None, [], [("name", "a")], "ab", 3, {"name"}, dict],
    ids=["none", "list", "pairs", "text", "number", "set", "class"],
)
def test_g12_what_is_no_mapping(given: object) -> None:
    assert answer(given) == W


# ---- what a mapping raises comes out


RAISED: dict[str, Callable[[], BaseException]] = {
    "KeyError": lambda: KeyError("k"),
    "TypeError": lambda: TypeError("t"),
    "ReferenceError": lambda: ReferenceError("r"),
    "RecursionError": lambda: RecursionError("d"),
    "StopIteration": lambda: StopIteration("s"),
    "DefinitionError": partial(DefinitionError, "a", "b"),
    "KeyboardInterrupt": KeyboardInterrupt,
}


def comes_out(given: Callable[[BaseException], object], made: BaseException) -> None:
    """Both ways in let the very object out, with nothing added to it."""
    calls = (
        partial(gives(schema_of, Example()).validate, given(made)),
        partial(record_from, Example(), given(made)),
    )
    for call in calls:
        got: BaseException | None = None
        try:
            call()
        except BaseException as raised:  # noqa: BLE001  # its identity is asserted
            got = raised
        assert got is made
        assert got.__context__ is None
        assert got.__cause__ is None


class GetRaises(Pairs):
    def __init__(self, raised: BaseException) -> None:
        super().__init__(("name", "a"))
        self.raised = raised

    @override
    def __getitem__(self, name: object) -> object:
        raise self.raised


class IterRaises(Pairs):
    def __init__(self, raised: BaseException) -> None:
        super().__init__()
        self.raised = raised

    @override
    def __iter__(self) -> Iterator[object]:
        raise self.raised


class NextRaises(Pairs):
    first: ClassVar[object] = "name"

    def __init__(self, raised: BaseException) -> None:
        super().__init__((self.first, "a"))
        self.raised = raised

    @override
    def __iter__(self) -> Iterator[object]:
        yield_from = [self.first]
        raised = self.raised

        class Walk:
            def __iter__(self) -> "Walk":
                return self

            def __next__(self) -> object:
                if yield_from:
                    return yield_from.pop()
                raise raised

        return Walk()


class NextRaisesAfterNumber(NextRaises):
    first: ClassVar[object] = 1


def _param() -> list[object]:
    return [pytest.param(make, id=name) for name, make in RAISED.items()]


@pytest.mark.parametrize("make", _param())
def test_e1_what_name_lookup_raises_comes_out(
    make: Callable[[], BaseException],
) -> None:
    comes_out(GetRaises, make())


@pytest.mark.parametrize("make", _param())
def test_e2_what_walking_raises_comes_out(make: Callable[[], BaseException]) -> None:
    comes_out(IterRaises, make())


@pytest.mark.parametrize("make", [one for one in _param() if one.id != "StopIteration"])
def test_e3_what_the_next_name_raises_comes_out(
    make: Callable[[], BaseException],
) -> None:
    comes_out(NextRaises, make())


def test_e4_what_the_next_name_raises_after_a_key_that_is_no_text() -> None:
    comes_out(NextRaisesAfterNumber, KeyError("k"))


# ---- read once


def _asked(call: str, pairs: Pairs) -> list[object]:
    if call == "validate":
        gives(gives(schema_of, Example()).validate, pairs)
    else:
        gives(record_from, Example(), pairs)
    return pairs.noted


WAYS = ("validate", "record_from")


@pytest.mark.parametrize("way", WAYS)
def test_r1_a_mapping_is_walked_once_and_each_name_asked_once(way: str) -> None:
    pairs = Pairs(("name", "a"), ("note", None), ("extra", 1))
    assert _asked(way, pairs) == ["iter", "name", "note", "extra"]


ODD_ORDERS = {
    "first": ((1, "a"), ("name", "a"), ("extra", 1)),
    "middle": (("name", "a"), (1, "a"), ("extra", 1)),
    "last": (("name", "a"), ("extra", 1), (1, "a")),
    "unhashable": (("name", "a"), (["a"], "a"), ("extra", 1)),
}


@pytest.mark.parametrize("way", WAYS)
@pytest.mark.parametrize("pairs", ODD_ORDERS.values(), ids=ODD_ORDERS)
def test_r1_where_a_key_is_no_text_no_name_is_asked(
    way: str, pairs: tuple[tuple[object, object], ...]
) -> None:
    assert _asked(way, Pairs(*pairs)) == ["iter"]


# ---- text instead of types


def _module(written: str, *, future: bool) -> tuple[str, dict[str, object]]:
    source = (
        ("from __future__ import annotations\n" if future else "")
        + "from dotmac_core.declared import Declared, field\n"
        + "from dotmac_core.schema import Record\n"
        + "from dotmac_core.text_field import TextField\n\n\n"
        + "class Row(Record):\n"
        + f"    a: {written} = field(TextField(max_length=3))\n"
    )
    space: dict[str, object] = {"__name__": "r3"}
    code = compile(source, "<r3>", "exec", dont_inherit=True)
    return said(exec, code, space), space


def test_r3_with_the_future_import_only_declared_is_checked() -> None:
    made, space = _module("Declared[int]", future=True)
    assert made == "made"
    row = space["Row"]
    right = gives(answer_of, row, {"a": "x"})
    wrong = gives(answer_of, row, {"a": 1})
    assert right == {"a": "x"}
    assert wrong == [("a", "WrongType")]
    (member,) = gives(schema_of, row).members
    value_type = gives(getattr, member, "value_type")
    assert value_type is str


def answer_of(record: type[Record], given: object) -> object:
    judged = schema_of(record).validate(given)
    if isinstance(judged, Rejected):
        return [_said(one) for one in judged.errors]
    return {one.name: one.value for one in judged.value.items}


RULE = "DefinitionError: a: must have its type written as Declared[str]"


def test_r3_without_the_import_a_wrong_type_is_refused() -> None:
    assert _module("Declared[int]", future=False)[0] == RULE


@pytest.mark.parametrize("written", ["int", "Declared", "Undeclared[int]"])
def test_r3_with_the_import_only_declared_counts(written: str) -> None:
    assert _module(written, future=True)[0] == RULE


# ---- the author's tool (D-134)


@dataclass(frozen=True)
class Box:
    held: object


@dataclass(frozen=True)
class BoxField(FieldType[Box, object]):
    @property
    @override
    def value_type(self) -> type[Box]:
        return Box

    @override
    def validate(self, value: object) -> Accepted[Box] | Rejected[object]:
        return Accepted(value) if type(value) is Box else absence(value)


@pytest.mark.parametrize(
    "inside",
    [dead_proxy, lambda: _says_class(RuntimeError)],
    ids=["gone", "class raises"],
)
def test_p1_a_good_value_with_something_gone_inside_gives_a_line(
    inside: Callable[[], object],
) -> None:
    found = gives(problems, BoxField(), good=(Box(inside()),), wrong=("x",))
    assert any(line.startswith("good value 1: ") for line in found)


@dataclass(frozen=True)
class Uncomparable:
    @override
    def __eq__(self, other: object) -> bool:
        boom("eq")

    __hash__ = object.__hash__


@dataclass(frozen=True)
class CarelessField(FieldType[str, object]):
    @property
    @override
    def value_type(self) -> type[str]:
        return str

    @override
    def validate(self, value: object) -> Accepted[str] | Rejected[object]:
        if type(value) is str:
            return Accepted(value)
        return Rejected((Uncomparable(),))


def test_p2_a_fault_that_raises_when_compared_gives_a_line() -> None:
    found = gives(problems, CarelessField(), good=("a",), wrong=(1,))
    first = gives(lambda: found[0] == "nothing given: IsMissing is expected")
    assert first


# ---- what is no ``Exception`` goes through every step


class StopClass:
    def __init__(self, raised: BaseException) -> None:
        self.raised = raised

    @property
    @override
    def __class__(self) -> type:
        raise self.raised

    @__class__.setter
    def __class__(self, one: type) -> None:
        raise RuntimeError


STOPS: dict[str, Callable[[], BaseException]] = {
    "KeyboardInterrupt": KeyboardInterrupt,
    "SystemExit": SystemExit,
    "GeneratorExit": GeneratorExit,
}


@pytest.mark.parametrize("given", [StopClass, GetRaises, IterRaises])
@pytest.mark.parametrize("make", STOPS.values(), ids=STOPS)
def test_what_is_no_exception_goes_through(
    make: Callable[[], BaseException], given: Callable[[BaseException], object]
) -> None:
    comes_out(given, make())


# ---- found by the review of the repair


@pytest.mark.parametrize("raised", [KeyError, OSError])
def test_g4_any_exception_while_it_is_asked_what_it_is(
    raised: type[Exception],
) -> None:
    assert answer(_says_class(raised)) == W


class Part(dict[object, object]):
    """A part of a value, to which a weak reference can be made."""


def living_part() -> object:
    one = Part()
    _KEPT.append(one)
    return weakref.proxy(one)


@dataclass(frozen=True)
class AnswersGone(BoxField):
    """Answers with a new value, whose part is gone."""

    @override
    def validate(self, value: object) -> Accepted[Box] | Rejected[object]:
        if type(value) is not Box:
            return absence(value)
        gone = Box(dead_proxy())
        return Accepted(Box(gone) if type(value.held) is Box else gone)


@pytest.mark.parametrize("deep", [False, True], ids=["a part", "deeper"])
def test_p3_an_answer_with_something_gone_inside_is_another_value(
    *, deep: bool
) -> None:
    good = Box(Box(living_part())) if deep else Box(living_part())
    kind = AnswersGone()
    found = gives(problems, kind, good=(good,), wrong=("x",))
    told = gives(lambda: "good value 1: changed" in found)
    assert told


@dataclass(frozen=True)
class Gone:
    raises: ClassVar[type[BaseException]] = ReferenceError

    @override
    def __eq__(self, other: object) -> bool:
        raise self.raises

    __hash__ = object.__hash__


@dataclass(frozen=True, eq=False)
class Interrupted(Gone):
    raises: ClassVar[type[BaseException]] = KeyboardInterrupt


@dataclass(frozen=True)
class FaultField(CarelessField):
    fault: type[Gone] = Gone

    @override
    def validate(self, value: object) -> Accepted[str] | Rejected[object]:
        if type(value) is str:
            return Accepted(value)
        return Rejected((self.fault(),))


def test_p4_a_fault_that_raises_reference_error_when_compared() -> None:
    found = gives(problems, FaultField(), good=("a",), wrong=(1,))
    told = gives(lambda: "nothing given: IsMissing is expected" in found)
    assert told


def test_p5_an_interrupt_from_a_comparison_comes_out() -> None:
    call = partial(problems, FaultField(Interrupted), good=("a",), wrong=(1,))
    got: BaseException | None = None
    try:
        call()
    except BaseException as raised:  # noqa: BLE001  # its class is asserted
        got = raised
    assert type(got) is KeyboardInterrupt


@dataclass(frozen=True)
class Reads:
    held: Part
    beside: int = 0  # something else can go here, the gone part staying

    def __post_init__(self) -> None:
        len(self.held)


@dataclass(frozen=True)
class ReadsField(FieldType[Reads, object]):
    @property
    @override
    def value_type(self) -> type[Reads]:
        return Reads

    @override
    def validate(self, value: object) -> Accepted[Reads] | Rejected[object]:
        return Accepted(value) if type(value) is Reads else absence(value)


def test_p6_a_class_that_reads_a_part_that_is_gone_refuses() -> None:
    part = Part()
    good = Reads(cast("Part", weakref.proxy(part)))
    del part
    gc.collect()
    found = gives(problems, ReadsField(), good=(good,), wrong=("x",))
    told = gives(
        lambda: (
            "good value 1: can't be tried with something else inside: Reads" in found
        )
    )
    assert told
