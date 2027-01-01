"""D-125, DEC-053: what a kind said of itself when it was declared is what holds.

The kinds here take an ``int`` and a ``str`` alike, whatever they say: so what is
refused is refused by the package, and not by the rule of the kind.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from enum import Enum
from operator import eq
from threading import Event, Thread
from typing import Final, cast, final, override

import pytest
from fixed import assert_fixed, gives, read, refuses, said

from dotmac_core.conformance import problems
from dotmac_core.declared import Declaration, Declared, field
from dotmac_core.description import Constraint, constraints_of
from dotmac_core.doctype import define
from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
    Field,
    FieldType,
    Rejected,
    WrongType,
)
from dotmac_core.kinds import ReadyKind
from dotmac_core.nullable import Nullable
from dotmac_core.record import part_of, record_from, values_of
from dotmac_core.same import is_same
from dotmac_core.schema import (
    Member,
    Record,
    RecordError,
    Refused,
    Schema,
    schema_of,
)
from dotmac_core.text_field import TextField
from dotmac_core.unchangeable import Said, cannot_change, carried

#: What the author's table answers; the last answer of a list stays.
SAYS: Final[dict[str, list[object]]] = {}
ASKED: Final[list[str]] = []
#: What a program does while its kind is asked about null; each once.
MEANWHILE: Final[list[Callable[[], object]]] = []
#: The entry is gone, and the property raises; or somebody presses Ctrl-C.
GONE: Final = object()
STOP: Final = object()
#: Each question, and what is answered unless a test says otherwise.
START: Final[dict[str, object]] = {
    "of": int,
    "written": int,
    "basic": None,
    "null": False,
}


TAKEN: Final = True
NOT_TAKEN: Final = False


def change(what: str, *answers: object) -> None:
    SAYS[what] = list(answers)


@pytest.fixture(autouse=True)
def table() -> Iterator[None]:
    for what, answer in START.items():
        change(what, answer)
    ASKED.clear()
    yield
    SAYS.clear()
    MEANWHILE.clear()


def told(what: str) -> object:
    ASKED.append(what)
    answers = SAYS[what]
    answer = answers.pop(0) if len(answers) > 1 else answers[0]
    if answer is GONE:
        raise KeyError(what)
    if answer is STOP:
        raise KeyboardInterrupt
    return answer


@dataclass(frozen=True)
class Told(FieldType[object, str]):
    """A kind of an author whose answers come from a table."""

    longest: int = 0

    @property
    @override
    def value_type(self) -> type[object]:
        return cast("type[object]", told("of"))

    @property
    @override
    def basic(self) -> Field[object, str]:
        return cast("Field[object, str]", told("basic") or self)

    @override
    def validate(self, value: object) -> Accepted[object] | Rejected[str]:
        if value is None:
            if MEANWHILE:
                MEANWHILE.pop()()
            null = told("null")
            if type(null) is int:  # it has come to turn null into a value
                return Accepted(null)
            return Accepted(value) if null else Rejected(("no null",))
        if type(value) in (int, str):
            return Accepted(value)
        return Rejected(("another",))


@dataclass(frozen=True)
class Writes(Told):
    """One that says its written type too."""

    @property
    @override
    def written_type(self) -> type[object]:
        return cast("type[object]", told("written"))


@final
@dataclass(frozen=True)
class Around(FieldType[object, str]):
    """A kind of an author that hands on what another one says."""

    inner: FieldType[object, str]

    @property
    @override
    def value_type(self) -> type[object]:
        return self.inner.value_type

    @property
    @override
    def written_type(self) -> type[object]:
        return self.inner.written_type

    @property
    @override
    def basic(self) -> Field[object, object]:
        return self.inner.basic

    @override
    def validate(self, value: object) -> Accepted[object] | Rejected[str]:
        return self.inner.validate(value)


Road = Callable[[FieldType[object, str]], FieldType[object, object]]
ROADS: Final[dict[str, Road]] = {
    "plain": lambda kind: cast("FieldType[object, object]", kind),
    "nullable": lambda kind: cast("FieldType[object, object]", Nullable(kind)),
    "around": lambda kind: cast("FieldType[object, object]", Around(kind)),
}


def declared(kind: FieldType[object, object]) -> type[Record]:
    if type(kind) is Nullable:

        class Optional(Record):
            a: Declared[int | None] = field(cast("FieldType[int | None, str]", kind))

        return Optional

    class Made(Record):
        a: Declared[int] = field(cast("FieldType[int, str]", kind))

    return Made


def defaulted(kind: FieldType[object, object]) -> type[Record]:
    class Made(Record):
        a: Declared[int] = field(cast("FieldType[int, str]", kind), default=7)

    return Made


def refused_as(errors: object, name: str = "a") -> bool:
    return errors == (Refused(name, (WrongType(),)),)


def turned(record: type[Record], value: object) -> object:
    return cast("RecordError", refuses(RecordError, record, a=value)).errors


@pytest.mark.parametrize("road", ROADS)
def test_a_value_of_the_later_class_never_gets_in(road: str) -> None:
    kind = ROADS[road](Told())
    made = gives(declared, kind)
    member = gives(Member, "a", kind)
    extended = gives(schema_of(made).extended, "more", schema_of(made))
    change("of", str)
    later = gives(schema_of(made).extended, "later", schema_of(made))
    claim = refused_as(turned(made, "many"))
    assert claim
    claim = gives(member.validate, "many") == Rejected((WrongType(),))
    assert claim
    for schema, key in ((extended, "more.a"), (later, "later.a")):
        answer = gives(schema.validate, {"a": 1, key: "many"})
        claim = answer == Rejected((Refused(key, (WrongType(),)),))
        assert claim, answer
    claim = read(gives(made, a=1), "a") == 1
    assert claim
    claim = read(member, "value_type") is int
    assert claim


def test_a_default_is_judged_by_what_was_said_when_it_was_declared() -> None:
    made = gives(defaulted, Told())
    change("of", str)
    claim = read(gives(made), "a") == 7
    assert claim


@pytest.mark.parametrize("road", ROADS)
def test_nothing_is_asked_again_also_when_the_entry_is_gone(road: str) -> None:
    made = gives(declared, ROADS[road](Told()))
    record = gives(made, a=1)
    change("of", GONE)
    change("basic", GONE)
    ASKED.clear()
    member = schema_of(made).members[0]
    claim = read(gives(made, a=2), "a") == 2 and read(record, "a") == 1
    assert claim
    claim = read(member, "value_type") is int and read(member, "written_type") is int
    assert claim
    gives(constraints_of, member)
    extended = gives(schema_of(made).extended, "more", schema_of(made))
    gives(extended.part, "more")
    claim = gives(is_same, schema_of(made), schema_of(made))
    assert claim
    claim = not ASKED
    assert claim, ASKED


@pytest.mark.parametrize("road", ROADS)
def test_a_record_that_was_made_is_read_on_every_way(road: str) -> None:
    made = gives(declared, ROADS[road](Told()))
    extended = gives(schema_of(made).extended, "more", schema_of(made))
    record = gives(made, a=1)
    wide = cast(
        "Accepted[Record]",
        gives(record_from, made, {"a": 1, "more.a": 2}, extended),
    ).value
    change("of", str)
    claim = read(record, "a") == 1
    assert claim
    claim = read(gives(part_of, wide, "more", made), "a") == 2
    assert claim
    values = gives(values_of, record)
    claim = gives(values.read, "a", int) == 1 and gives(values.of, "a") == 1
    assert claim


@pytest.mark.parametrize("road", ["plain", "around"])
def test_null_that_was_not_taken_is_not_taken_later(road: str) -> None:
    kind = ROADS[road](Told())
    made = gives(declared, kind)
    member = gives(Member, "a", kind)
    extended = gives(schema_of(made).extended, "more", schema_of(made))
    change("null", TAKEN)
    claim = refused_as(turned(made, None))
    assert claim
    claim = gives(member.validate, None) == Rejected((WrongType(),))
    assert claim
    claim = read(member, "takes_null") is False
    assert claim
    answer = gives(extended.validate, {"a": 1, "more.a": None})
    claim = answer == Rejected((Refused("more.a", (WrongType(),)),))
    assert claim, answer


def test_null_that_was_taken_forces_no_yes() -> None:
    change("null", TAKEN)
    member = gives(Member, "a", Told())
    change("null", NOT_TAKEN)
    claim = gives(member.validate, None) == Rejected(("no null",))
    assert claim
    claim = read(member, "takes_null") is True
    assert claim


@pytest.mark.parametrize("road", ["plain", "around"])
def test_the_first_answer_is_the_one_that_is_kept(road: str) -> None:
    # A kind without a written type of its own says its value type twice.
    change("of", int, int, list)
    kept = gives(Member, "a", ROADS[road](Told()))
    claim = read(kept, "value_type") is int
    assert claim
    change("of", int, list)
    change("written", int, list)
    kept = gives(Member, "a", ROADS[road](Writes()))
    claim = read(kept, "value_type") is int and read(kept, "written_type") is int
    assert claim


@pytest.mark.parametrize("road", ROADS)
def test_a_kind_that_contradicts_itself_is_refused(road: str) -> None:
    for answers in ((int, str), (int, str, int)):
        change("of", *answers)
        claim = said(Member, "a", ROADS[road](Told()))
        assert claim == "DefinitionError: a: must be written as its own type"


def test_null_and_basic_are_asked_once() -> None:
    first = TextField(max_length=3)
    change("basic", first, TextField(max_length=9))
    no_then_yes = (False, True)
    change("null", *no_then_yes)
    member = gives(Member, "a", Told())
    claim = read(member, "takes_null") is False
    assert claim
    claim = ASKED.count("null") == 1
    assert claim, ASKED
    claim = read(member, "basic") is first
    assert claim
    claim = ASKED.count("basic") == 1
    assert claim, ASKED


@pytest.mark.parametrize("road", ROADS)
def test_the_description_says_what_was_judged(road: str) -> None:
    first = TextField(max_length=3)
    change("basic", first)
    change("of", tuple)
    change("written", tuple[int, int])
    member = gives(Member, "a", ROADS[road](Writes()))
    shown = gives(repr, member)
    change("basic", TextField(max_length=9))
    change("written", tuple[str, str])
    change("of", str)
    claim = read(member, "value_type") is tuple
    assert claim
    claim = read(member, "written_type") == tuple[int, int]
    assert claim
    claim = read(member, "basic") is first
    assert claim
    limits = [(one.name, one.value) for one in gives(constraints_of, member)]
    claim = ("max_length", 3) in limits
    assert claim, limits
    claim = gives(repr, member) == shown and "Said" not in shown
    assert claim, shown


#: Each of the four answers, before and after; the road the kind goes.
UNLIKE: Final[dict[str, tuple[type[Told], str, object, object]]] = {
    "value_type": (Told, "of", int, str),
    "written_type": (Writes, "written", int, int),
    "basic": (Told, "basic", None, TextField(max_length=3)),
    "null": (Told, "null", False, True),
}


@pytest.mark.parametrize("which", ["value_type", "basic", "null", "brackets"])
def test_one_declared_before_and_one_after_are_not_the_same(which: str) -> None:
    if which == "brackets":
        change("of", tuple)
        change("written", tuple[int, int])
        made_of, what, later = Writes, "written", tuple[int, str]
    else:
        made_of, what, _, later = UNLIKE[which]
    kind = made_of()
    # How each is written: before, and after.
    first, second = {
        "value_type": (int, str),
        "basic": (int, int),
        "null": (int, int | None),
        "brackets": (tuple[int, int], tuple[int, str]),
    }[which]

    def build(written: object) -> type[Record]:
        class Made(Record):
            a: Declared[written] = field(cast("FieldType[int, str]", kind))  # type: ignore[valid-type]

        return Made

    before = gives(build, first)
    change(what, later)
    after = gives(build, second)
    old, new = schema_of(before), schema_of(after)
    claim = gives(is_same, old, new) is False
    assert claim
    for given, record in ((new, before), (old, after)):
        refused = said(record_from, record, {"a": 1}, given)
        claim = refused.startswith("DefinitionError")
        assert claim, refused
        refused = said(define, "app.made", 1, record, schema=given)
        claim = refused.startswith("DefinitionError")
        assert claim, refused


def test_the_same_kind_declared_anew_is_judged_anew() -> None:
    kind = Told()
    old = gives(Member, "a", kind)
    change("of", str)
    new = gives(Member, "a", kind)
    claim = gives(new.validate, "many") == Accepted("many")
    assert claim
    claim = gives(old.validate, 1) == Accepted(1)
    assert claim
    claim = gives(old.validate, "many") == Rejected((WrongType(),))
    assert claim


@pytest.mark.parametrize(
    ("one", "other"),
    [
        (lambda: tuple[int, int], lambda: tuple[int, int]),
        (lambda: tuple[int | str, int], lambda: tuple[str | int, int]),
    ],
    ids=["made anew", "a union in the other order"],
)
def test_written_types_are_compared_as_types(
    one: Callable[[], object], other: Callable[[], object]
) -> None:
    change("of", tuple)
    change("written", one())
    first = gives(Member, "a", Writes())
    change("written", other())
    second = gives(Member, "a", Writes())
    claim = gives(is_same, first, second)
    assert claim


def test_what_is_kept_leaves_a_member_unchangeable() -> None:
    change("of", tuple)
    change("written", tuple[int, int])
    member = gives(Member, "a", Writes())
    claim = gives(cannot_change, member)
    assert claim
    schema = gives(Schema, "Shape", (member,))
    gives(Constraint, "shape", schema)


def test_only_a_declaration_makes_what_a_kind_said() -> None:
    refused = refuses(TypeError, Said)
    claim = str(refused) == "only check_kind makes it"
    assert claim


@pytest.mark.parametrize("what", ["of", "written", "basic"])
def test_a_kind_that_raises_while_it_is_asked_is_refused(what: str) -> None:
    change(what, GONE)
    claim = said(Member, "a", Writes())
    assert claim == "DefinitionError: a: must say what it is without raising"
    refused = refuses(DefinitionError, Member, "a", Writes())
    claim_none = refused.__context__ is None and refused.__cause__ is None
    assert claim_none


@pytest.mark.parametrize("what", ["of", "written", "basic"])
def test_what_is_no_exception_goes_through_a_declaration(what: str) -> None:
    change(what, STOP)
    with pytest.raises(KeyboardInterrupt):
        Member("a", Writes())


@pytest.mark.parametrize(
    "basic",
    ["no field", Around(cast("FieldType[object, str]", []))],
    ids=["a text", "one that can change"],
)
def test_a_basic_that_is_no_fixed_field_is_refused(basic: object) -> None:
    change("basic", basic)
    claim = said(Member, "a", Told())
    assert claim == "DefinitionError: a: must have a basic field that can't change"


def test_a_ready_kind_never_gives_null_when_it_was_not_asked_for() -> None:
    ready = gives(ReadyKind, "own.told", cast("FieldType[int, str]", Told()))
    change("null", TAKEN)
    claim = said(ready.build, {}, null=False)
    assert claim == "DefinitionError: own.told: null is chosen when the kind is used"
    gives(ready.build, {}, null=True)


def test_read_by_asks_the_readers_kind_once() -> None:
    values = gives(values_of, gives(gives(declared, ROADS["plain"](Told())), a=1))
    ASKED.clear()
    claim = gives(values.read_by, "a", Told()) == 1
    assert claim
    claim = ASKED == ["of"]
    assert claim, ASKED
    for answer in (str, GONE):
        change("of", answer)
        claim = said(values.read_by, "a", Told())
        assert claim == "TypeError: a is refused by Told"
    change("of", STOP)
    with pytest.raises(KeyboardInterrupt):
        values.read_by("a", Told())
    claim = gives(values.of, "a") == 1
    assert claim


def test_the_declaration_takes_the_answer_that_its_member_kept() -> None:
    change("of", int, str)
    made = gives(declared, ROADS["plain"](Writes()))
    claim = read(gives(made, a=1), "a") == 1
    assert claim


def test_null_that_was_not_taken_makes_no_value_either() -> None:
    made = gives(declared, Told())
    member = gives(Member, "a", Told())
    change("null", 5)
    claim = refused_as(turned(made, None))
    assert claim
    claim = gives(member.validate, None) == Rejected((WrongType(),))
    assert claim


def test_the_kit_asks_the_value_type_once() -> None:
    gives(problems, Writes(), good=(1,), wrong=())
    claim = ASKED.count("of") == 1
    assert claim, ASKED


def test_a_body_that_made_a_class_is_not_declared_again() -> None:
    kept: list[dict[str, object]] = []

    class Sale(Record):
        a: Declared[int] = field(cast("FieldType[int, str]", Told()))
        kept.append(locals())

    record = gives(Sale, a=1)
    change("of", str)
    claim = said(type(Sale), "Sale", (Record,), kept[0])
    assert claim == "DefinitionError: a: must not be used a second time"
    claim_read = read(record, "a") == 1
    assert claim_read


def test_a_body_whose_class_was_refused_has_used_nothing() -> None:
    kept: list[dict[str, object]] = []

    def refused() -> None:
        class Sale(Record):
            a: Declared[int] = field(cast("FieldType[int, str]", Told()))
            wrong = 1
            kept.append(locals())

    claim = said(refused)
    assert claim == "DefinitionError: wrong: must be declared with field(...)"
    del kept[0]["wrong"]
    gives(type(Record), "Sale", (Record,), kept[0])


@dataclass(frozen=True)
class Keeps(Told):
    """One with a setting that holds anything."""

    kept: object = None


def test_the_basic_that_a_member_keeps_is_looked_into() -> None:
    class Shade(Enum):
        RED = 1

    # A basic of its own, which no setting of the field holds.
    change("basic", Keeps(kept=Shade.RED))
    member = gives(Member, "a", Told())
    gives(Member, "b", Keeps(kept=member))
    gives(setattr, Shade.RED, "seen", [])
    claim = said(Member, "b", Keeps(kept=member))
    assert claim == "DefinitionError: b: must be a field that can't change"


def test_only_its_class_writes_on_a_declaration() -> None:
    kind = TextField(max_length=3)

    class Made(Record):
        a: Declared[str] = field(kind)

    used = Made.__dict__["a"]
    fresh = gives(Declaration, kind, MISSING, used.place, "a")
    # Neither shows nor counts what the class wrote on the one it used.
    claim = gives(eq, used, fresh)
    assert claim
    claim = "_of" not in gives(repr, used)
    assert claim
    refuses(TypeError, Declaration, kind, MISSING, None, "a", str)


def test_what_is_kept_can_not_be_changed() -> None:
    member = gives(Member, "a", Told())
    gives(assert_fixed, gives(carried, member)["_said"])


def test_only_what_a_check_made_is_compared_as_what_a_kind_said() -> None:
    # Somebody's own class under it: its parts are compared as any data's.
    own = type("Own", (Said,), {"__slots__": ()})

    def made(written: object) -> object:
        one = object.__new__(own)
        parts = (("value_type", int), ("written_type", written))
        for name, part in (*parts, ("basic", None), ("takes_null", False)):
            object.__setattr__(one, name, part)
        return one

    one, other = made(tuple[int | str]), made(tuple[str | int])
    claim = gives(is_same, one, other) is False
    assert claim


def kept_body() -> dict[str, object]:
    """Give the body of a class that was refused, mended."""
    kept: list[dict[str, object]] = []

    def refused() -> None:
        class Sale(Record):
            a: Declared[int] = field(cast("FieldType[int, str]", Told()))
            wrong = 1
            kept.append(locals())

    claim = said(refused)
    assert claim == "DefinitionError: wrong: must be declared with field(...)"
    body = kept[0]
    del body["wrong"]
    return body


def make(body: dict[str, object]) -> type[Record]:
    return cast("type[Record]", type(Record)("Sale", (Record,), body))


USED: Final = "DefinitionError: a: must not be used a second time"


def test_a_class_made_while_the_kind_is_asked_has_used_the_declaration() -> None:
    body = kept_body()
    made: list[type[Record]] = []
    MEANWHILE.append(lambda: made.append(gives(make, body)))
    claim = said(make, body)
    assert claim == USED
    claim_read = read(gives(made[0], a=1), "a") == 1
    assert claim_read


def test_a_class_made_by_another_thread_has_used_the_declaration() -> None:
    body = kept_body()
    waits, may_go_on = Event(), Event()
    answers: list[str] = []

    def pause() -> None:
        waits.set()
        may_go_on.wait(30)

    other = Thread(target=lambda: answers.append(said(make, body)))
    MEANWHILE.append(pause)
    other.start()
    claim = waits.wait(30)
    assert claim
    first = gives(make, body)
    may_go_on.set()
    other.join(30)
    claim_said = answers == [USED]
    assert claim_said, answers
    claim_read = read(gives(first, a=1), "a") == 1
    assert claim_read


def test_a_used_declaration_is_refused_before_its_kind_is_asked() -> None:
    body = kept_body()
    gives(make, body)
    ASKED.clear()
    claim = said(make, body)
    assert claim == USED
    claim_asked = ASKED == []
    assert claim_asked


def test_a_declaration_takes_the_name_of_the_class_that_was_made() -> None:
    body = kept_body()
    body["c"] = body.pop("a")
    written = cast("dict[str, object]", body["__annotations__"])
    written["c"] = written.pop("a")
    record = gives(gives(make, body), c=1)
    claim = read(record, "c") == 1
    assert claim


def test_a_class_that_is_refused_writes_on_none_of_its_declarations() -> None:
    body = kept_body()
    kind = cast("FieldType[int, str]", TextField(max_length=3))
    later = body.pop("a")
    body["b"] = gives(Declaration, kind, MISSING, later.place, "")  # type: ignore[attr-defined]
    body["a"] = later  # ``b`` is judged first, and used while ``a`` is judged
    written = cast("dict[str, object]", body["__annotations__"])
    written["b"] = Declared[str]
    made: list[type[Record]] = []

    def use_the_other() -> None:
        first, typed = body.pop("a"), written.pop("a")
        made.append(gives(make, body))
        body["a"], written["a"] = first, typed

    # While the kind of ``a`` is asked, a class is made that uses ``b`` alone.
    MEANWHILE.append(use_the_other)
    claim = said(make, body)
    assert claim == "DefinitionError: b: must not be used a second time"
    claim_made = len(made) == 1
    assert claim_made
    del body["b"], written["b"]
    record = gives(gives(make, body), a=1)
    claim_read = read(record, "a") == 1
    assert claim_read
