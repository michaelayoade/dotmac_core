"""Which states a record may have, and which moves there are between them."""

import io
import pickle
import weakref
from collections.abc import Callable
from copy import copy, deepcopy
from dataclasses import dataclass, replace
from dataclasses import field as data_field
from enum import Enum, Flag
from typing import ClassVar, final, override

import pytest
from fixed import anew, assert_fixed, tried

from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declaration, Declared, field
from dotmac_core.doctype import DocType, define
from dotmac_core.fields import (
    MISSING,
    Absence,
    Accepted,
    DefinitionError,
    FieldType,
    Rejected,
    absence,
)
from dotmac_core.lifecycle import (
    Blocked,
    Life,
    Lifecycle,
    Move,
    NoLifecycle,
    NotFromHere,
    UnknownMove,
    UnknownState,
)
from dotmac_core.nullable import Nullable
from dotmac_core.record import values_of
from dotmac_core.schema import Record, schema_of
from dotmac_core.text_field import TextField


class State(Enum):
    NEW = "new"
    READY = "ready"
    DONE = "done"


class Other(Enum):
    NEW = "new"
    READY = "ready"
    DONE = "done"


class Node(Record):
    state: Declared[State] = field(ChoiceField(choices=State), default=State.NEW)
    second: Declared[State] = field(ChoiceField(choices=State), default=State.NEW)
    name: Declared[str] = field(TextField(max_length=9), default="secret")
    open: Declared[State] = field(ChoiceField(choices=State))
    maybe: Declared[State | None] = field(
        Nullable(ChoiceField(choices=State)), default=State.NEW
    )


class Tag(Record):
    state: Declared[State] = field(ChoiceField(choices=State), default=State.NEW)


NODE = define("sample.node", 1, Node).doctype
TAG = define("sample.tag", 1, Tag).doctype
READY = Move("ready", State.NEW, State.READY, needs=("has_items",))
CORRECT = Move("correct", State.READY, State.NEW)
LIFE = Lifecycle(NODE, Node.state, start=State.NEW, moves=(READY, CORRECT))
ITEMS = frozenset({"has_items"})


def of(*moves: Move[State, State]) -> Lifecycle[State]:
    return Lifecycle(NODE, Node.state, start=State.NEW, moves=moves)


def test_it_keeps_what_was_said() -> None:
    assert LIFE.doctype is NODE
    assert LIFE.state == "state"
    assert LIFE.start is State.NEW
    assert LIFE.moves == (READY, CORRECT)
    assert READY.needs == ("has_items",)
    assert CORRECT.needs == ()


def test_there_and_back() -> None:
    assert LIFE.after("ready", State.NEW) == Rejected((Blocked(("has_items",)),))
    assert LIFE.after("ready", State.NEW, ITEMS) == Accepted(State.READY)
    assert LIFE.after("correct", State.READY) == Accepted(State.NEW)


@pytest.mark.parametrize(
    ("met", "missing"),
    [
        ((), ("a", "b", "c")),
        (("b",), ("a", "c")),
        (("c", "a"), ("b",)),
        (("a", "b", "c"), ()),
        (("a", "b", "c", "more"), ()),
    ],
)
def test_all_that_is_missing(met: tuple[str, ...], missing: tuple[str, ...]) -> None:
    life = of(Move("go", State.NEW, State.DONE, needs=("a", "b", "c")))
    expected = Rejected((Blocked(missing),)) if missing else Accepted(State.DONE)
    assert life.after("go", State.NEW, frozenset(met)) == expected


class Loose(frozenset[str]):
    """A set of one's own."""


@pytest.mark.parametrize(
    "met",
    [
        None,
        "has_items_and_more",
        {"has_items"},
        ["has_items"],
        {"has_items": False},
        Loose({"has_items"}),
    ],
    ids=["none", "text", "set", "list", "mapping", "own"],
)
def test_what_is_no_frozen_set_says_nothing_is_met(met: object) -> None:
    life = of(Move("go", State.NEW, State.DONE, needs=("has",)), READY)
    assert life.after("ready", State.NEW, met) == Rejected((Blocked(("has_items",)),))
    assert life.after("go", State.NEW, met) == Rejected((Blocked(("has",)),))


def test_one_code_from_two_states_two_codes_and_a_move_to_itself() -> None:
    life = of(
        Move("end", State.NEW, State.DONE),
        Move("end", State.READY, State.NEW),
        Move("close", State.NEW, State.DONE),
        Move("keep", State.DONE, State.DONE),
    )
    assert life.after("end", State.NEW) == Accepted(State.DONE)
    assert life.after("end", State.READY) == Accepted(State.NEW)
    assert life.after("close", State.NEW) == Accepted(State.DONE)
    assert life.after("keep", State.DONE) == Accepted(State.DONE)
    assert life.after("end", State.DONE) == Rejected((NotFromHere(),))


def test_without_one_and_several_of_both() -> None:
    plain = NoLifecycle(TAG)
    assert plain.doctype is TAG
    several: tuple[Life, ...] = (LIFE, plain, NoLifecycle(NODE))
    assert [one.doctype.key for one in several] == [
        "sample.node",
        "sample.tag",
        "sample.node",
    ]
    assert plain == NoLifecycle(define("sample.tag", 1, Tag).doctype)
    assert hash(plain) == hash(NoLifecycle(TAG))
    assert plain != NoLifecycle(NODE)
    assert repr(plain) == "NoLifecycle(doctype=DocType(sample.tag, revision 1))"


def test_an_extended_schema_and_a_second_lifecycle() -> None:
    more = schema_of(Tag)
    full = define(
        "sample.node", 1, Node, schema=schema_of(Node).extended("hr", more)
    ).doctype
    one = Lifecycle(full, Node.state, start=State.NEW, moves=(READY,))
    two = Lifecycle(TAG, Tag.state, start=State.NEW, moves=(CORRECT,))
    second = Lifecycle(NODE, Node.second, start=State.NEW, moves=(READY,))
    assert one.after("ready", State.NEW, ITEMS) == Accepted(State.READY)
    assert two.after("ready", State.NEW) == Rejected((UnknownMove(),))
    assert second.state == "second"
    assert second != of(READY)


@final
@dataclass(frozen=True)
class Counting(FieldType[int, Absence]):
    """A kind that keeps count of what it is asked."""

    asked: ClassVar[list[object]] = []

    @property
    @override
    def value_type(self) -> type[int]:
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[Absence]:
        self.asked.append(value)
        return Accepted(value) if type(value) is int else absence(value)


def test_no_kind_is_asked_anything() -> None:
    class Count(Record):
        state: Declared[State] = field(ChoiceField(choices=State), default=State.NEW)
        count: Declared[int] = field(Counting(), default=2)

    kind = define("sample.count", 1, Count).doctype
    Counting.asked.clear()
    life = Lifecycle(kind, Count.state, start=State.NEW, moves=(CORRECT,))
    assert life.after("correct", State.READY)
    assert life == copy(life)
    assert hash(life)
    assert repr(life)
    assert Counting.asked == []


def test_repr_shows_key_state_and_moves_and_no_default() -> None:
    assert repr(LIFE) == (
        "Lifecycle(sample.node.state: (Move(ready: NEW -> READY, needs ('has_items',)),"
        " Move(correct: READY -> NEW, needs ())))"
    )


class Vast(Enum):
    ONE = 10**5000


def test_repr_never_fails() -> None:
    assert repr(Move("go", Vast.ONE, Vast.ONE)) == "Move(go: ONE -> ONE, needs ())"
    lost = Move("go", gone(), 10**5000)
    assert repr(lost) == "Move(go: ProxyType -> int, needs ())"


def test_equal_when_made_of_equal_doctypes() -> None:
    again = Lifecycle(
        define("sample.node", 1, Node).doctype,
        Node.state,
        start=State.NEW,
        moves=(Move("ready", State.NEW, State.READY, needs=("has_items",)), CORRECT),
    )
    assert again == LIFE
    assert hash(again) == hash(LIFE)
    later = define("sample.node", 2, Node).doctype
    assert Lifecycle(later, Node.state, start=State.NEW, moves=LIFE.moves) != LIFE
    assert of(READY) != LIFE
    assert of(CORRECT, READY) != LIFE
    assert NoLifecycle(NODE) != LIFE


@pytest.mark.parametrize(
    "other",
    [
        Move("go", State.NEW, State.READY, needs=("a",)),
        Move("came", State.READY, State.READY, needs=("a",)),
        Move("came", State.NEW, State.NEW, needs=("a",)),
        Move("came", State.NEW, State.READY),
        Move("came", Other.NEW, State.READY, needs=("a",)),
        "came",
    ],
)
def test_two_moves_are_one_only_in_all(other: object) -> None:
    one = Move("came", State.NEW, State.READY, needs=("a",))
    assert one != other
    same = Move("came", State.NEW, State.READY, needs=("a",))
    assert one == same
    assert hash(one) == hash(same)


class Alike(Enum):
    """States that say they are one another."""

    A = 1
    B = 2

    @override
    def __eq__(self, other: object) -> bool:
        return True

    __hash__ = None  # type: ignore[assignment]


class Odd(Record):
    state: Declared[Alike] = field(ChoiceField(choices=Alike), default=Alike.A)


def test_states_are_told_apart_by_which_they_are() -> None:
    kind = define("sample.odd", 1, Odd).doctype
    go = Move("go", Alike.B, Alike.A)
    life = Lifecycle(kind, Odd.state, start=Alike.A, moves=(go,))
    assert life.after("go", Alike.A) == Rejected((NotFromHere(),))
    assert go != Move("go", Alike.A, Alike.A)
    assert go != Move("go", Alike.B, Alike.B)
    assert hash(life)
    with pytest.raises(DefinitionError):
        Lifecycle(kind, Odd.state, start=Alike.B, moves=(go,))


class Bits(Flag):
    ONE = 1
    TWO = 2


class Set(Record):
    state: Declared[Bits] = field(ChoiceField(choices=Bits), default=Bits.ONE)


def test_what_is_of_the_class_and_no_choice_is_no_state() -> None:
    kind = define("sample.set", 1, Set).doctype
    both = Bits.ONE | Bits.TWO
    for move in (Move("go", both, Bits.ONE), Move("go", Bits.ONE, both)):
        with pytest.raises(DefinitionError):
            Lifecycle(kind, Set.state, start=Bits.ONE, moves=(move,))
    go = Move("go", Bits.ONE, Bits.TWO)
    life = Lifecycle(kind, Set.state, start=Bits.ONE, moves=(go,))
    assert life.after("go", both) == Rejected((UnknownState(),))


@pytest.mark.parametrize(
    "answer",
    [
        LIFE,
        READY,
        NoLifecycle(TAG),
        UnknownState(),
        UnknownMove(),
        NotFromHere(),
        Blocked(("a",)),
    ],
)
def test_nothing_of_it_changes(answer: object) -> None:
    assert_fixed(answer)


def test_a_copy_says_the_same() -> None:
    plain = NoLifecycle(TAG)
    for make in (copy, deepcopy):
        assert make(READY) == READY
        assert make(plain) == plain
        life = make(LIFE)
        assert life == LIFE
        assert life.after("ready", State.NEW) == LIFE.after("ready", State.NEW)
        assert life.after("correct", State.READY) == Accepted(State.NEW)
    with pytest.raises(DefinitionError):
        replace(READY, needs=("a", "a"))


def test_a_new_record_has_the_start_and_nobody_said_it() -> None:
    record = Node(open=State.READY)
    assert record.state is LIFE.start
    said = {one.name: one.given for one in values_of(record).items}
    assert not said["state"]


def refused(make: Callable[[], object]) -> str:
    caught = tried(make)
    assert isinstance(caught, DefinitionError)
    return str(caught)


class Thing:
    """Something that can be gone."""


class Unshown:
    """Fails when it is asked for its text."""

    @override
    def __str__(self) -> str:
        raise RuntimeError

    @override
    def __repr__(self) -> str:
        raise RuntimeError


class Text(str):
    """A class of text of one's own."""

    __slots__ = ()


class StandIn:
    """Says that it is what it isn't."""

    def __init__(self, claimed: type) -> None:
        self.claimed = claimed

    @property
    @override
    def __class__(self) -> type:
        return self.claimed


def gone() -> object:
    return weakref.proxy(Thing())


@dataclass(frozen=True)
class Posing:
    """Has the parts of a move, and is none."""

    code: str = "go"
    before: State = State.NEW
    after: State = State.DONE
    needs: tuple[str, ...] = data_field(default=())


#: A class beside ``Move`` that carries its dataclass metadata.
class Borrowed(Posing):
    __dataclass_fields__ = Move.__dataclass_fields__


def built_on_move() -> object:
    """Make a move of a class built on ``Move``: only type checkers forbid it."""
    return type("Built", (Move,), {})("go", State.NEW, State.DONE)


@pytest.mark.parametrize(
    "make",
    [
        lambda: Node,
        lambda: "sample.node",
        lambda: None,
        gone,
        Unshown,
        lambda: StandIn(DocType),
    ],
)
def test_the_first_is_a_doctype(make: Callable[[], object]) -> None:
    given = make()

    def life() -> object:
        return Lifecycle(given, Node.state, start=State.NEW, moves=(READY,))

    assert refused(life) == "doctype: must be a DocType"
    again = make()
    assert refused(lambda: NoLifecycle(again)) == "doctype: must be a DocType"


@pytest.mark.parametrize(
    "make",
    [
        lambda: Node.name,
        lambda: Node.maybe,
        lambda: Tag.state,
        lambda: "state",
        lambda: None,
        gone,
        Unshown,
        lambda: StandIn(Declaration),
        lambda: Declaration(ChoiceField(choices=State), State.NEW, None, "state"),
    ],
    ids=[
        "text",
        "nullable",
        "another",
        "name",
        "none",
        "gone",
        "unshown",
        "stand-in",
        "forged",
    ],
)
def test_the_state_is_a_choice_of_the_record_itself(
    make: Callable[[], object],
) -> None:
    state = make()

    def life() -> object:
        return Lifecycle(NODE, state, start=State.NEW, moves=(READY,))

    rule = "sample.node: must have a choice of its own as its state"
    assert refused(life) == rule


def test_a_field_of_an_extension_is_not_its_own() -> None:
    full = define(
        "sample.name",
        1,
        Plain,
        schema=schema_of(Plain).extended("hr", schema_of(Tag)),
    ).doctype

    def life() -> object:
        return Lifecycle(full, Tag.state, start=State.NEW, moves=(READY,))

    rule = "sample.name: must have a choice of its own as its state"
    assert refused(life) == rule


class Plain(Record):
    name: Declared[str] = field(TextField(max_length=9))


@pytest.mark.parametrize(
    ("state", "start"),
    [
        (Node.open, State.NEW),
        (Node.open, MISSING),
        (Node.state, State.READY),
        (Node.state, Other.NEW),
        (Node.state, "new"),
        (Node.state, MISSING),
        (Node.state, None),
    ],
)
def test_the_start_is_the_default(state: object, start: object) -> None:
    def life() -> object:
        return Lifecycle(NODE, state, start=start, moves=(READY,))

    name = "open" if state is Node.open else "state"
    assert refused(life) == f"sample.node: must have its start as the default of {name}"


@pytest.mark.parametrize(
    "make",
    [
        tuple,
        lambda: None,
        lambda: [READY],
        lambda: READY,
        lambda: (None,),
        lambda: (READY, "ready"),
        lambda: (Posing(),),
        lambda: (Borrowed(),),
        lambda: (built_on_move(),),
        lambda: (StandIn(Move),),
        lambda: (gone(),),
        gone,
        Unshown,
    ],
)
def test_there_is_a_tuple_of_moves(make: Callable[[], object]) -> None:
    moves = make()

    def life() -> object:
        return Lifecycle(NODE, Node.state, start=State.NEW, moves=moves)

    assert refused(life) == "sample.node: must have a tuple of moves"


@pytest.mark.parametrize(
    "make",
    [
        lambda: Other.READY,
        lambda: "ready",
        lambda: None,
        lambda: 10**5000,
        gone,
        Unshown,
        lambda: StandIn(State),
    ],
)
def test_a_move_goes_between_states_of_this_choice(
    make: Callable[[], object],
) -> None:
    rule = "ready: must go from a state to a state of State"
    for before, after in (
        (make(), State.READY),
        (State.NEW, make()),
        (make(), make()),
    ):
        move = Move("ready", before, after)
        assert refused(lambda move=move: of(CORRECT, move)) == rule


@pytest.mark.parametrize("after", [State.READY, State.DONE])
def test_a_code_leaves_a_state_once(after: State) -> None:
    moves = (Move("end", State.NEW, State.READY), Move("end", State.NEW, after))
    assert refused(lambda: of(CORRECT, *moves)) == "end: must leave NEW once"


NAME = "must be ASCII letters, digits and _, starting with a letter"
WRONG_NAMES: list[tuple[Callable[[], object], str]] = [
    (lambda: "", ""),
    (lambda: "a b", "a b"),
    (lambda: "_a", "_a"),
    (lambda: None, "None"),
    (lambda: Text("go"), "go"),
    (lambda: 10**5000, "int"),
    (gone, "ProxyType"),
    (Unshown, "Unshown"),
]


@pytest.mark.parametrize(("make", "shown"), WRONG_NAMES)
def test_a_code_and_a_need_are_names(make: Callable[[], object], shown: str) -> None:
    said = f"{shown}: {NAME}"
    move_part = make()
    assert refused(lambda: Move(move_part, State.NEW, State.READY)) == said
    needs = ("fine", make())
    assert refused(lambda: Move("go", State.NEW, State.READY, needs)) == said


def test_a_need_is_there_once() -> None:
    needs = ("has_items", "other", "has_items")
    said = refused(lambda: Move("go", State.NEW, State.READY, needs))
    assert said == "has_items: must be there once"


@pytest.mark.parametrize(
    "make",
    [list, lambda: ["a"], lambda: "a", lambda: {"a"}, lambda: None, gone, Unshown],
)
def test_needs_are_a_tuple(make: Callable[[], object]) -> None:
    move_part = make()
    said = refused(lambda: Move("go", State.NEW, State.READY, move_part))
    assert said == "go: must have a tuple of needs"


@pytest.mark.parametrize(
    "make",
    [
        lambda: "new",
        lambda: None,
        lambda: Other.NEW,
        lambda: 10**5000,
        gone,
        Unshown,
        lambda: StandIn(State),
    ],
)
def test_an_unknown_state(make: Callable[[], object]) -> None:
    assert LIFE.after("ready", make(), ITEMS) == Rejected((UnknownState(),))
    assert LIFE.after("unknown", make()) == Rejected((UnknownState(),))


@pytest.mark.parametrize(
    "make",
    [
        lambda: "unknown",
        lambda: None,
        lambda: Text("ready"),
        lambda: 10**5000,
        gone,
        Unshown,
        lambda: StandIn(str),
        lambda: READY,
    ],
)
def test_an_unknown_move(make: Callable[[], object]) -> None:
    assert LIFE.after(make(), State.NEW, ITEMS) == Rejected((UnknownMove(),))


def test_a_move_from_elsewhere() -> None:
    assert LIFE.after("ready", State.READY, ITEMS) == Rejected((NotFromHere(),))
    assert LIFE.after("correct", State.NEW) == Rejected((NotFromHere(),))
    assert LIFE.after("ready", State.DONE) == Rejected((NotFromHere(),))


class Fold(str):
    """A text that takes another spelling for itself."""

    __slots__ = ()

    @override
    def __eq__(self, other: object) -> bool:
        return isinstance(other, str) and self.casefold() == other.casefold()

    @override
    def __hash__(self) -> int:
        return hash(self.casefold())


class Refusing(str):
    """A text that refuses to be compared with a plain one."""

    __slots__ = ()

    @override
    def __eq__(self, other: object) -> bool:
        if type(other) is str:
            raise TypeError
        return self is other

    @override
    def __hash__(self) -> int:
        return str.__hash__(self)


@pytest.mark.parametrize(
    "element", [Fold("HAS_ITEMS"), Refusing("has_items"), Text("has_items")]
)
def test_only_a_plain_text_says_that_a_need_is_met(element: str) -> None:
    blocked = Rejected((Blocked(("has_items",)),))
    assert LIFE.after("ready", State.NEW, frozenset({element})) == blocked


def test_other_elements_do_not_hide_a_plain_one() -> None:
    met = frozenset({"has_items", Refusing("x"), 7})
    assert LIFE.after("ready", State.NEW, met) == Accepted(State.READY)


class Named:
    """Something beside."""

    __slots__ = ()


@dataclass(frozen=True)
class Labelled(Lifecycle[State]):
    """A data class built on it: its constructor judges nothing."""


class Plainly(Lifecycle[State]):
    """A plain class built on it."""


class Mixed(Named, Lifecycle[State]):
    """A class built on it and on another."""


@pytest.mark.parametrize(
    "make",
    [
        lambda: Plainly(NODE, Node.state, start=State.NEW, moves=(READY, CORRECT)),
        lambda: Mixed(NODE, Node.state, start=State.NEW, moves=(CORRECT,)),
        lambda: Labelled(
            NODE, start=State.NEW, moves=(Move("go", State.NEW, Other.DONE),)
        ),
    ],
    ids=["plain", "mixin", "data"],
)
def test_a_class_built_on_it_judges_no_move(
    make: Callable[[], Lifecycle[State]],
) -> None:
    built = make()
    said = refused(lambda: built.after("go", State.NEW))
    assert said == "lifecycle: must be a Lifecycle"


def through_a_pickle(move: object, part: object, value: object) -> Move[State, State]:
    """Read a move back with one part swapped: pickle asks no constructor."""

    class Out(pickle.Pickler):
        @override
        def persistent_id(self, obj: object) -> str | None:
            return "swapped" if obj is part else None

    class In(pickle.Unpickler):
        @override
        def persistent_load(self, pid: object) -> object:
            return value

    written = io.BytesIO()
    Out(written).dump(move)
    written.seek(0)
    return In(written).load()


@pytest.mark.parametrize(
    ("part", "value", "said"),
    [
        ("needs", ["has_items"], "begin: must have a tuple of needs"),
        ("needs", ("a b",), f"a b: {NAME}"),
        ("needs", ("has_items", "has_items"), "has_items: must be there once"),
        ("code", "a b", f"a b: {NAME}"),
    ],
)
def test_each_move_is_judged_again(part: str, value: object, said: str) -> None:
    # A code of its own: "ready" is also the value of a state.
    move = Move("begin", State.NEW, State.READY, needs=("has_items",))
    before = move.needs if part == "needs" else move.code
    swapped = through_a_pickle(move, before, value)
    assert getattr(swapped, part) is value
    assert refused(lambda: of(swapped)) == said


@pytest.mark.parametrize(
    "changes",
    [
        {},
        {"moves": (CORRECT,)},
        {"doctype": TAG},
    ],
)
def test_replace_is_refused(changes: dict[str, object]) -> None:
    with pytest.raises(TypeError):
        replace(LIFE, **changes)


def test_replace_of_the_state_is_refused_too() -> None:
    with pytest.raises((TypeError, ValueError)) as caught:
        replace(LIFE, doctype=TAG, state=Tag.state, start=State.NEW)
    assert caught.type is not DefinitionError


class Shy(Enum):
    """Choices whose public name is the program's own, and fails."""

    ONE = 10**5000
    TWO = 2

    @property
    @override
    def name(self) -> str:
        return str(self.value)


class Vague(Record):
    state: Declared[Shy] = field(ChoiceField(choices=Shy), default=Shy.ONE)


def test_the_name_of_a_state_is_not_asked_of_it() -> None:
    kind = define("sample.vague", 1, Vague).doctype
    go = Move("go", Shy.ONE, Shy.TWO)
    assert repr(go) == "Move(go: ONE -> TWO, needs ())"
    life = life_of(kind, (go,))
    assert "ONE -> TWO" in repr(life)
    again = Move("go", Shy.ONE, Shy.ONE)
    said = refused(lambda: life_of(kind, (go, again)))
    assert said == "go: must leave ONE once"


def life_of(kind: DocType[Vague], moves: tuple[Move[Shy, Shy], ...]) -> Lifecycle[Shy]:
    return Lifecycle(kind, Vague.state, start=Shy.ONE, moves=moves)


def test_what_is_no_member_is_shown_by_its_class() -> None:
    both = Bits.ONE | Bits.TWO
    assert repr(Move("go", Bits.ONE, both)) == "Move(go: ONE -> Bits, needs ())"


@pytest.mark.parametrize("duplicate", [copy, deepcopy])
def test_a_copy_of_a_declaration_is_still_that_of_its_record(
    duplicate: Callable[[object], object],
) -> None:
    class Stage(Enum):
        NEW = "new"
        DONE = "done"

    class Row(Record):
        stage: Declared[Stage] = field(ChoiceField(choices=Stage), default=Stage.NEW)

    doc = define("sample.row", 1, Row).doctype
    moves = (Move("go", Stage.NEW, Stage.DONE),)
    life = Lifecycle(doc, duplicate(Row.stage), start=Stage.NEW, moves=moves)
    assert life.state == "stage"


class MoreMove(Move[State, State]):
    """An honest subclass, which is not exactly a ``Move``."""


@dataclass(frozen=True)
class MoreChoice(ChoiceField[State]):
    pass


class Chosen(Record):
    state: Declared[State] = field(MoreChoice(choices=State), default=State.NEW)


def test_a_move_is_equal_only_to_its_own_class() -> None:
    assert not Move.__eq__(
        READY, MoreMove("ready", State.NEW, State.READY, needs=("has_items",))
    )


def test_a_lifecycle_is_equal_only_to_its_own_class() -> None:
    assert not Lifecycle.__eq__(LIFE, object.__new__(Plainly))


def test_the_state_is_exactly_a_choice() -> None:
    doctype = define("sample.chosen", 1, Chosen).doctype
    said = refused(
        lambda: Lifecycle(doctype, Chosen.state, start=State.NEW, moves=(READY,))
    )
    assert said == "sample.chosen: must have a choice of its own as its state"


def test_a_code_read_from_data_finds_its_move() -> None:
    assert LIFE.after(anew("ready"), State.NEW, ITEMS) == Accepted(State.READY)
