"""Which states a record may have, and which moves there are between them."""

import io
import pickle
import weakref
from collections.abc import Callable
from copy import copy, deepcopy
from dataclasses import dataclass, replace
from dataclasses import field as data_field
from enum import Enum, Flag
from functools import cache
from operator import eq, ne
from types import SimpleNamespace
from typing import ClassVar, cast, final, override

import pytest
from fixed import (
    anew,
    assert_fixed,
    gives,
    is_name,
    neighbours,
    read,
    refuses,
    said,
)

from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declaration, Declared, field
from dotmac_core.doctype import DocType, define
from dotmac_core.fields import (
    MISSING,
    Absence,
    Accepted,
    DefinitionError,
    Field,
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


ITEMS = frozenset({"has_items"})


def of(*moves: Move[State, State]) -> Lifecycle[State]:
    return gives(Lifecycle, the().NODE, the().Node.state, start=State.NEW, moves=moves)


def unjudged(*moves: Move[State, State]) -> Lifecycle[State]:
    """As ``of``, for a refusal: asked by ``refuses``, never by a claim."""
    return Lifecycle(the().NODE, the().Node.state, start=State.NEW, moves=moves)


def test_it_keeps_what_was_said() -> None:
    assert the().LIFE.doctype is the().NODE
    assert the().LIFE.state == "state"
    assert the().LIFE.start is State.NEW
    assert the().LIFE.moves == (the().READY, the().CORRECT)
    assert the().READY.needs == ("has_items",)
    assert the().CORRECT.needs == ()


def test_there_and_back() -> None:
    same = gives(
        eq,
        gives(the().LIFE.after, "ready", State.NEW),
        gives(Rejected, (gives(Blocked, ("has_items",)),)),
    )
    assert same
    same_2 = gives(
        eq,
        gives(the().LIFE.after, "ready", State.NEW, ITEMS),
        gives(Accepted, State.READY),
    )
    assert same_2
    same_3 = gives(
        eq, gives(the().LIFE.after, "correct", State.READY), gives(Accepted, State.NEW)
    )
    assert same_3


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
    life = of(gives(Move, "go", State.NEW, State.DONE, needs=("a", "b", "c")))
    expected = (
        gives(Rejected, (gives(Blocked, missing),))
        if missing
        else gives(Accepted, State.DONE)
    )
    same = gives(eq, gives(life.after, "go", State.NEW, frozenset(met)), expected)
    assert same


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
    life = of(gives(Move, "go", State.NEW, State.DONE, needs=("has",)), the().READY)
    same = gives(
        eq,
        gives(life.after, "ready", State.NEW, met),
        gives(Rejected, (gives(Blocked, ("has_items",)),)),
    )
    assert same
    same_2 = gives(
        eq,
        gives(life.after, "go", State.NEW, met),
        gives(Rejected, (gives(Blocked, ("has",)),)),
    )
    assert same_2


def test_one_code_from_two_states_two_codes_and_a_move_to_itself() -> None:
    life = of(
        gives(Move, "end", State.NEW, State.DONE),
        gives(Move, "end", State.READY, State.NEW),
        gives(Move, "close", State.NEW, State.DONE),
        gives(Move, "keep", State.DONE, State.DONE),
    )
    same = gives(eq, gives(life.after, "end", State.NEW), gives(Accepted, State.DONE))
    assert same
    same_2 = gives(
        eq, gives(life.after, "end", State.READY), gives(Accepted, State.NEW)
    )
    assert same_2
    same_3 = gives(
        eq, gives(life.after, "close", State.NEW), gives(Accepted, State.DONE)
    )
    assert same_3
    same_4 = gives(
        eq, gives(life.after, "keep", State.DONE), gives(Accepted, State.DONE)
    )
    assert same_4
    same_5 = gives(
        eq, gives(life.after, "end", State.DONE), gives(Rejected, (gives(NotFromHere),))
    )
    assert same_5


def test_without_one_and_several_of_both() -> None:
    plain = gives(NoLifecycle, the().TAG)
    assert plain.doctype is the().TAG
    several: tuple[Life, ...] = (the().LIFE, plain, gives(NoLifecycle, the().NODE))
    found = [read(one.doctype, "key") for one in several]
    assert found == ["sample.node", "sample.tag", "sample.node"]
    same = gives(
        eq, plain, gives(NoLifecycle, gives(define, "sample.tag", 1, the().Tag).doctype)
    )
    assert same
    got = gives(hash, plain)
    got_2 = gives(hash, gives(NoLifecycle, the().TAG))
    assert got == got_2
    same_2 = gives(ne, plain, gives(NoLifecycle, the().NODE))
    assert same_2
    got_3 = gives(repr, plain)
    assert got_3 == "NoLifecycle(doctype=DocType(sample.tag, revision 1))"


def test_an_extended_schema_and_a_second_lifecycle() -> None:
    more = gives(schema_of, the().Tag)
    full = gives(
        define,
        "sample.node",
        1,
        the().Node,
        schema=gives(gives(schema_of, the().Node).extended, "hr", more),
    ).doctype
    one = gives(
        Lifecycle, full, the().Node.state, start=State.NEW, moves=(the().READY,)
    )
    two = gives(
        Lifecycle, the().TAG, the().Tag.state, start=State.NEW, moves=(the().CORRECT,)
    )
    second = gives(
        Lifecycle, the().NODE, the().Node.second, start=State.NEW, moves=(the().READY,)
    )
    same = gives(
        eq, gives(one.after, "ready", State.NEW, ITEMS), gives(Accepted, State.READY)
    )
    assert same
    same_2 = gives(
        eq, gives(two.after, "ready", State.NEW), gives(Rejected, (gives(UnknownMove),))
    )
    assert same_2
    same_3 = gives(eq, second.state, "second")
    assert same_3
    same_4 = gives(ne, second, of(the().READY))
    assert same_4


@final
@dataclass(frozen=True)
class Counting(FieldType[int, Absence]):
    """A kind that notes every question it is asked."""

    asked: ClassVar[list[object]] = []

    @property
    @override
    def value_type(self) -> type[int]:
        self.asked.append("value_type")
        return int

    @property
    @override
    def written_type(self) -> type[int]:
        self.asked.append("written_type")
        return int

    @property
    @override
    def basic(self) -> Field[object, object]:
        self.asked.append("basic")
        return super().basic

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[Absence]:
        self.asked.append(value)
        return Accepted(value) if type(value) is int else absence(value)


def test_no_kind_is_asked_anything() -> None:
    def declare_count() -> tuple[type[Record], Declared[State], Declared[int]]:
        class Count(Record):
            before: Declared[int] = field(Counting(), default=1)
            state: Declared[State] = field(
                ChoiceField(choices=State), default=State.NEW
            )
            count: Declared[int] = field(Counting(), default=2)

        # Taken here, where the type checkers still know their types.
        return Count, Count.state, Count.count

    record, own_state, count = gives(declare_count)

    kind = gives(define, "sample.count", 1, record).doctype
    assert Counting.asked
    Counting.asked.clear()

    go = gives(Move, "go", State.NEW, State.READY, needs=("x",))
    wrong_state = cast("Declared[State]", count)
    no_tuple = cast("tuple[Move[State, State], ...]", [go])
    elsewhere = cast("Move[State, State]", gives(Move, "go", State.NEW, Other.READY))
    refusal = "DefinitionError: sample.count: must have"
    not_a_state = f"{refusal} a choice of its own as its state"
    not_the_start = f"{refusal} its start as the default of state"
    not_moves = f"{refusal} a tuple of moves"
    twice = (
        "DefinitionError: go: must leave NEW once in sample.count, not again to READY"
    )
    not_of_state = "DefinitionError: go: must go from a state to a state of State"
    heard = [
        said(Lifecycle, kind, state, start=start, moves=moves)
        for state, start, moves in (
            (wrong_state, State.NEW, (go,)),
            (own_state, State.DONE, (go,)),
            (own_state, State.NEW, ()),
            (own_state, State.NEW, no_tuple),
            (own_state, State.NEW, (go, go)),
            (own_state, State.NEW, (elsewhere,)),
        )
    ]
    words = [not_a_state, not_the_start, not_moves, not_moves, twice, not_of_state]
    assert heard == words

    life = gives(Lifecycle, kind, own_state, start=State.NEW, moves=(go,))
    met = frozenset({"x"})
    answers = [
        gives(life.after, "go", State.NEW, met),
        gives(life.after, "go", State.NEW),
        gives(life.after, "go", State.DONE),
        gives(life.after, "on", State.NEW),
        gives(life.after, "go", "new"),
    ]
    expected = [
        gives(Accepted, State.READY),
        gives(Rejected, (gives(Blocked, ("x",)),)),
        gives(Rejected, (gives(NotFromHere),)),
        gives(Rejected, (gives(UnknownMove),)),
        gives(Rejected, (gives(UnknownState),)),
    ]
    each = gives(eq, answers, expected)
    assert each

    none = gives(NoLifecycle, kind)
    same = gives(eq, life, copy(life))
    assert same
    same_2 = gives(eq, none, copy(none))
    assert same_2
    unlike = gives(eq, life, none)
    assert not unlike
    gives(hash, life)
    gives(hash, none)
    shown = gives(repr, life)
    assert shown
    shown_2 = gives(repr, none)
    assert shown_2
    assert Counting.asked == []


def test_repr_shows_key_state_and_moves_and_no_default() -> None:
    got = gives(repr, the().LIFE)
    assert (
        got == "Lifecycle(sample.node.state: (Move(ready: NEW -> READY, needs "
        "('has_items',)), Move(correct: READY -> NEW, needs ())))"
    )


class Vast(Enum):
    ONE = 10**5000


def test_repr_never_fails() -> None:
    got = gives(repr, gives(Move, "go", Vast.ONE, Vast.ONE))
    assert got == "Move(go: ONE -> ONE, needs ())"
    lost = gives(Move, "go", gone(), 10**5000)
    got_2 = gives(repr, lost)
    assert got_2 == "Move(go: ProxyType -> int, needs ())"


def test_equal_when_made_of_equal_doctypes() -> None:
    again = gives(
        Lifecycle,
        gives(define, "sample.node", 1, the().Node).doctype,
        the().Node.state,
        start=State.NEW,
        moves=(
            gives(Move, "ready", State.NEW, State.READY, needs=("has_items",)),
            the().CORRECT,
        ),
    )
    same = gives(eq, again, the().LIFE)
    assert same
    got = gives(hash, again)
    got_2 = gives(hash, the().LIFE)
    assert got == got_2
    later = gives(define, "sample.node", 2, the().Node).doctype
    same_2 = gives(
        ne,
        gives(
            Lifecycle, later, the().Node.state, start=State.NEW, moves=the().LIFE.moves
        ),
        the().LIFE,
    )
    assert same_2
    same_3 = gives(ne, of(the().READY), the().LIFE)
    assert same_3
    same_4 = gives(ne, of(the().CORRECT, the().READY), the().LIFE)
    assert same_4
    same_5 = gives(ne, gives(NoLifecycle, the().NODE), the().LIFE)
    assert same_5


@pytest.mark.parametrize(
    "other",
    [
        lambda: gives(Move, "go", State.NEW, State.READY, needs=("a",)),
        lambda: gives(Move, "came", State.READY, State.READY, needs=("a",)),
        lambda: gives(Move, "came", State.NEW, State.NEW, needs=("a",)),
        lambda: gives(Move, "came", State.NEW, State.READY),
        lambda: gives(Move, "came", Other.NEW, State.READY, needs=("a",)),
        lambda: "came",
    ],
)
def test_two_moves_are_one_only_in_all(other: object) -> None:
    other = other()
    one = gives(Move, "came", State.NEW, State.READY, needs=("a",))
    same_2 = gives(ne, one, other)
    assert same_2
    same = gives(Move, "came", State.NEW, State.READY, needs=("a",))
    same_3 = gives(eq, one, same)
    assert same_3
    got = gives(hash, one)
    got_2 = gives(hash, same)
    assert got == got_2


class Alike(Enum):
    """States that say they are one another."""

    A = 1
    B = 2

    @override
    def __eq__(self, other: object) -> bool:
        return True

    __hash__ = None  # type: ignore[assignment]


def test_states_are_told_apart_by_which_they_are() -> None:
    kind = gives(define, "sample.odd", 1, the().Odd).doctype
    go = gives(Move, "go", Alike.B, Alike.A)
    life = gives(Lifecycle, kind, the().Odd.state, start=Alike.A, moves=(go,))
    same = gives(
        eq, gives(life.after, "go", Alike.A), gives(Rejected, (gives(NotFromHere),))
    )
    assert same
    same_2 = gives(ne, go, gives(Move, "go", Alike.A, Alike.A))
    assert same_2
    same_3 = gives(ne, go, gives(Move, "go", Alike.B, Alike.B))
    assert same_3
    got = gives(hash, life)
    assert got
    heard = refuses(
        DefinitionError, Lifecycle, kind, the().Odd.state, start=Alike.B, moves=(go,)
    )
    assert str(heard) == "sample.odd: must have its start as the default of state"


def test_the_earlier_end_is_named_by_which_it_is() -> None:
    kind = gives(define, "sample.odd", 1, the().Odd).doctype
    # The first leaves another state, which says that it is this one.
    moves = (
        gives(Move, "go", Alike.B, Alike.A),
        gives(Move, "go", Alike.A, Alike.B),
        gives(Move, "go", Alike.A, Alike.A),
    )
    heard = refuses(
        DefinitionError, Lifecycle, kind, the().Odd.state, start=Alike.A, moves=moves
    )
    assert str(heard) == "go: must leave A once in sample.odd, not both to B and to A"


class Bits(Flag):
    ONE = 1
    TWO = 2


def test_what_is_of_the_class_and_no_choice_is_no_state() -> None:
    kind = gives(define, "sample.set", 1, the().Set).doctype
    both = Bits.ONE | Bits.TWO
    for ends in ((both, Bits.ONE), (Bits.ONE, both)):
        move = gives(Move, "go", *ends)
        heard = refuses(
            DefinitionError,
            Lifecycle,
            kind,
            the().Set.state,
            start=Bits.ONE,
            moves=(move,),
        )
        assert str(heard) == "go: must go from a state to a state of Bits"
    go = gives(Move, "go", Bits.ONE, Bits.TWO)
    life = gives(Lifecycle, kind, the().Set.state, start=Bits.ONE, moves=(go,))
    same = gives(
        eq, gives(life.after, "go", both), gives(Rejected, (gives(UnknownState),))
    )
    assert same


@pytest.mark.parametrize(
    "answer",
    [
        lambda: the().LIFE,
        lambda: the().READY,
        lambda: gives(NoLifecycle, the().TAG),
        lambda: gives(UnknownState),
        lambda: gives(UnknownMove),
        lambda: gives(NotFromHere),
        lambda: gives(Blocked, ("a",)),
    ],
)
def test_nothing_of_it_changes(answer: object) -> None:
    answer = answer()
    assert_fixed(answer)


def test_a_copy_says_the_same() -> None:
    plain = gives(NoLifecycle, the().TAG)
    for make in (copy, deepcopy):
        assert make(the().READY) == the().READY
        same = gives(eq, make(plain), plain)
        assert same
        life = make(the().LIFE)
        assert life == the().LIFE
        same_2 = gives(
            eq,
            gives(life.after, "ready", State.NEW),
            gives(the().LIFE.after, "ready", State.NEW),
        )
        assert same_2
        same_3 = gives(
            eq, gives(life.after, "correct", State.READY), gives(Accepted, State.NEW)
        )
        assert same_3
    heard = refuses(DefinitionError, replace, the().READY, needs=("a", "a"))
    assert str(heard) == "a: must be there once"


def test_a_new_record_has_the_start_and_nobody_said_it() -> None:
    record = the().Node(open=State.READY)
    assert record.state is the().LIFE.start
    said = {one.name: one.given for one in gives(values_of, record).items}
    assert not said["state"]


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
        lambda: the().Node,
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
        return Lifecycle(given, the().Node.state, start=State.NEW, moves=(the().READY,))

    heard = refuses(DefinitionError, life)
    assert str(heard) == "doctype: must be a DocType"
    again = make()
    heard_2 = refuses(DefinitionError, NoLifecycle, again)
    assert str(heard_2) == "doctype: must be a DocType"


@pytest.mark.parametrize(
    "make",
    [
        lambda: the().Node.name,
        lambda: the().Node.maybe,
        lambda: the().Tag.state,
        lambda: "state",
        lambda: None,
        gone,
        Unshown,
        lambda: StandIn(Declaration),
        lambda: gives(
            Declaration, gives(ChoiceField, choices=State), State.NEW, None, "state"
        ),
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
        return Lifecycle(the().NODE, state, start=State.NEW, moves=(the().READY,))

    rule = "sample.node: must have a choice of its own as its state"
    heard = refuses(DefinitionError, life)
    assert str(heard) == rule


def test_a_field_of_an_extension_is_not_its_own() -> None:
    full = gives(
        define,
        "sample.name",
        1,
        the().Plain,
        schema=gives(
            gives(schema_of, the().Plain).extended, "hr", gives(schema_of, the().Tag)
        ),
    ).doctype

    def life() -> object:
        return Lifecycle(full, the().Tag.state, start=State.NEW, moves=(the().READY,))

    rule = "sample.name: must have a choice of its own as its state"
    heard = refuses(DefinitionError, life)
    assert str(heard) == rule


@pytest.mark.parametrize(
    ("state", "start"),
    [
        (lambda: the().Node.open, State.NEW),
        (lambda: the().Node.open, MISSING),
        (lambda: the().Node.state, State.READY),
        (lambda: the().Node.state, Other.NEW),
        (lambda: the().Node.state, "new"),
        (lambda: the().Node.state, MISSING),
        (lambda: the().Node.state, None),
    ],
)
def test_the_start_is_the_default(state: object, start: object) -> None:
    state = state()

    def life() -> object:
        return Lifecycle(the().NODE, state, start=start, moves=(the().READY,))

    name = "open" if state is the().Node.open else "state"
    heard = refuses(DefinitionError, life)
    assert str(heard) == f"sample.node: must have its start as the default of {name}"


@pytest.mark.parametrize(
    "make",
    [
        tuple,
        lambda: None,
        lambda: [the().READY],
        lambda: the().READY,
        lambda: (None,),
        lambda: (the().READY, "ready"),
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
        return Lifecycle(the().NODE, the().Node.state, start=State.NEW, moves=moves)

    heard = refuses(DefinitionError, life)
    assert str(heard) == "sample.node: must have a tuple of moves"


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
        move = gives(Move, "ready", before, after)
        heard = refuses(DefinitionError, unjudged, the().CORRECT, move)
        assert str(heard) == rule


@pytest.mark.parametrize(
    ("after", "ends"),
    [
        (State.READY, "not again to READY"),
        (State.DONE, "not both to READY and to DONE"),
    ],
)
def test_a_code_leaves_a_state_once(after: State, ends: str) -> None:
    moves = (
        gives(Move, "end", State.NEW, State.READY),
        gives(Move, "end", State.NEW, after),
    )
    heard = refuses(DefinitionError, unjudged, the().CORRECT, *moves)
    assert str(heard) == f"end: must leave NEW once in sample.node, {ends}"
    assert isinstance(heard, DefinitionError)
    assert heard.setting == "end"


def test_one_move_given_twice_leaves_its_state_twice() -> None:
    move = gives(Move, "end", State.NEW, State.READY)
    heard = refuses(DefinitionError, unjudged, move, move)
    rule = "must leave NEW once in sample.node, not again to READY"
    assert str(heard) == f"end: {rule}"


def test_the_same_end_with_other_needs_is_the_same_end() -> None:
    one = gives(Move, "end", State.NEW, State.READY)
    other = gives(Move, "end", State.NEW, State.READY, needs=("has_items",))
    heard = refuses(DefinitionError, unjudged, one, other)
    assert str(heard) == "end: must leave NEW once in sample.node, not again to READY"


#: The first fault in the order of the moves, each move judged whole before the next.
FIRST_FAULTS: list[tuple[Callable[[], tuple[Move[State, State], ...]], str]] = [
    (
        lambda: (
            gives(Move, "go", State.NEW, State.READY),
            gives(Move, "on", State.READY, State.DONE),
            gives(Move, "on", State.READY, State.NEW),
            gives(Move, "go", State.NEW, State.DONE),
        ),
        "on: must leave READY once in sample.node, not both to DONE and to NEW",
    ),
    (
        lambda: (
            gives(Move, "go", State.NEW, State.READY),
            gives(Move, "go", State.NEW, State.DONE),
            gives(Move, "on", State.READY, cast("State", Other.NEW)),
        ),
        "go: must leave NEW once in sample.node, not both to READY and to DONE",
    ),
    (
        lambda: (
            gives(Move, "go", State.NEW, State.READY),
            gives(Move, "on", State.READY, cast("State", Other.NEW)),
            gives(Move, "go", State.NEW, State.DONE),
        ),
        "on: must go from a state to a state of State",
    ),
    (
        lambda: (
            gives(Move, "go", State.NEW, State.READY),
            gives(Move, "go", State.NEW, cast("State", Other.NEW)),
        ),
        "go: must go from a state to a state of State",
    ),
]


@pytest.mark.parametrize(("make", "words"), FIRST_FAULTS)
def test_the_first_fault_of_the_moves_is_told(
    make: Callable[[], tuple[Move[State, State], ...]], words: str
) -> None:
    moves = gives(make)
    heard = refuses(DefinitionError, unjudged, *moves)
    assert str(heard) == words


NAME = "must be ASCII letters, digits and _, starting with a letter"
WRONG_NAMES: list[tuple[Callable[[], object], str]] = [
    (lambda: "", ""),
    (lambda: "a b", "a b"),
    (lambda: " go", " go"),
    (lambda: "go ", "go "),
    (lambda: "\u212a", "\u212a"),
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
    heard = refuses(DefinitionError, Move, move_part, State.NEW, State.READY)
    assert str(heard) == said
    needs = ("fine", make())
    heard_2 = refuses(DefinitionError, Move, "go", State.NEW, State.READY, needs)
    assert str(heard_2) == said


def test_a_need_is_there_once() -> None:
    needs = ("has_items", "other", "has_items")
    said = str(refuses(DefinitionError, Move, "go", State.NEW, State.READY, needs))
    assert said == "has_items: must be there once"


@pytest.mark.parametrize(
    "make",
    [list, lambda: ["a"], lambda: "a", lambda: {"a"}, lambda: None, gone, Unshown],
)
def test_needs_are_a_tuple(make: Callable[[], object]) -> None:
    move_part = make()
    said = str(refuses(DefinitionError, Move, "go", State.NEW, State.READY, move_part))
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
    same = gives(
        eq,
        gives(the().LIFE.after, "ready", make(), ITEMS),
        gives(Rejected, (gives(UnknownState),)),
    )
    assert same
    same_2 = gives(
        eq,
        gives(the().LIFE.after, "unknown", make()),
        gives(Rejected, (gives(UnknownState),)),
    )
    assert same_2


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
        lambda: the().READY,
    ],
)
def test_an_unknown_move(make: Callable[[], object]) -> None:
    same = gives(
        eq,
        gives(the().LIFE.after, make(), State.NEW, ITEMS),
        gives(Rejected, (gives(UnknownMove),)),
    )
    assert same


def test_a_move_from_elsewhere() -> None:
    same = gives(
        eq,
        gives(the().LIFE.after, "ready", State.READY, ITEMS),
        gives(Rejected, (gives(NotFromHere),)),
    )
    assert same
    same_2 = gives(
        eq,
        gives(the().LIFE.after, "correct", State.NEW),
        gives(Rejected, (gives(NotFromHere),)),
    )
    assert same_2
    same_3 = gives(
        eq,
        gives(the().LIFE.after, "ready", State.DONE),
        gives(Rejected, (gives(NotFromHere),)),
    )
    assert same_3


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
    blocked = gives(Rejected, (gives(Blocked, ("has_items",)),))
    same = gives(
        eq, gives(the().LIFE.after, "ready", State.NEW, frozenset({element})), blocked
    )
    assert same


def test_other_elements_do_not_hide_a_plain_one() -> None:
    met = frozenset({"has_items", Refusing("x"), 7})
    same = gives(
        eq,
        gives(the().LIFE.after, "ready", State.NEW, met),
        gives(Accepted, State.READY),
    )
    assert same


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
        lambda: Plainly(
            the().NODE,
            the().Node.state,
            start=State.NEW,
            moves=(the().READY, the().CORRECT),
        ),
        lambda: Mixed(
            the().NODE, the().Node.state, start=State.NEW, moves=(the().CORRECT,)
        ),
        lambda: Labelled(
            the().NODE,
            start=State.NEW,
            moves=(gives(Move, "go", State.NEW, Other.DONE),),
        ),
    ],
    ids=["plain", "mixin", "data"],
)
def test_a_class_built_on_it_judges_no_move(
    make: Callable[[], Lifecycle[State]],
) -> None:
    built = make()
    said = str(refuses(DefinitionError, built.after, "go", State.NEW))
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
    move = gives(Move, "begin", State.NEW, State.READY, needs=("has_items",))
    before = move.needs if part == "needs" else read(move, "code")
    swapped = through_a_pickle(move, before, value)
    assert getattr(swapped, part) is value
    heard = refuses(DefinitionError, unjudged, swapped)
    assert str(heard) == said


@pytest.mark.parametrize(
    "changes",
    [
        dict,
        lambda: {"moves": (the().CORRECT,)},
        lambda: {"doctype": the().TAG},
    ],
)
def test_replace_is_refused(changes: dict[str, object]) -> None:
    changes = changes()
    refuses(TypeError, replace, the().LIFE, **changes)


def test_replace_of_the_state_is_refused_too() -> None:
    caught = refuses(
        (TypeError, ValueError),
        replace,
        the().LIFE,
        doctype=the().TAG,
        state=the().Tag.state,
        start=State.NEW,
    )
    assert type(caught) is not DefinitionError


class Shy(Enum):
    """Choices whose public name is the program's own, and fails."""

    ONE = 10**5000
    TWO = 2

    @property
    @override
    def name(self) -> str:
        return str(self.value)


def test_the_name_of_a_state_is_not_asked_of_it() -> None:
    kind = gives(define, "sample.vague", 1, the().Vague).doctype
    go = gives(Move, "go", Shy.ONE, Shy.TWO)
    got = gives(repr, go)
    assert got == "Move(go: ONE -> TWO, needs ())"
    life = life_of(kind, (go,))
    got_2 = gives(repr, life)
    assert "ONE -> TWO" in got_2
    again = gives(Move, "go", Shy.ONE, Shy.ONE)
    said = str(refuses(DefinitionError, unjudged_shy, kind, (go, again)))
    rule = "must leave ONE once in sample.vague, not both to TWO and to ONE"
    assert said == f"go: {rule}"


def life_of(kind: DocType[Record], moves: tuple[Move[Shy, Shy], ...]) -> Lifecycle[Shy]:
    return gives(Lifecycle, kind, the().Vague.state, start=Shy.ONE, moves=moves)


def unjudged_shy(kind: DocType[Record], moves: tuple[Move[Shy, Shy], ...]) -> object:
    """As ``life_of``, for a refusal."""
    return Lifecycle(kind, the().Vague.state, start=Shy.ONE, moves=moves)


def test_what_is_no_member_is_shown_by_its_class() -> None:
    both = Bits.ONE | Bits.TWO
    got = gives(repr, gives(Move, "go", Bits.ONE, both))
    assert got == "Move(go: ONE -> Bits, needs ())"


@pytest.mark.parametrize("duplicate", [copy, deepcopy])
def test_a_copy_of_a_declaration_is_still_that_of_its_record(
    duplicate: Callable[[object], object],
) -> None:
    class Stage(Enum):
        NEW = "new"
        DONE = "done"

    def declare_row() -> type[Record]:
        class Row(Record):
            stage: Declared[Stage] = field(
                ChoiceField(choices=Stage), default=Stage.NEW
            )

        return Row

    Row = gives(declare_row)  # noqa: N806 - a class

    doc = gives(define, "sample.row", 1, Row).doctype
    moves = (gives(Move, "go", Stage.NEW, Stage.DONE),)
    life = gives(Lifecycle, doc, duplicate(Row.stage), start=Stage.NEW, moves=moves)
    same = gives(eq, life.state, "stage")
    assert same


class MoreMove(Move[State, State]):
    """An honest subclass, which is not exactly a ``Move``."""


@dataclass(frozen=True)
class MoreChoice(ChoiceField[State]):
    pass


@cache
def declared() -> SimpleNamespace:
    """What the tests of this file share: ask by ``the``."""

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

    node_ = define("sample.node", 1, Node).doctype

    tag_ = define("sample.tag", 1, Tag).doctype

    ready_ = Move("ready", State.NEW, State.READY, needs=("has_items",))

    correct_ = Move("correct", State.READY, State.NEW)

    life_ = Lifecycle(node_, Node.state, start=State.NEW, moves=(ready_, correct_))

    class Odd(Record):
        state: Declared[Alike] = field(ChoiceField(choices=Alike), default=Alike.A)

    class Set(Record):
        state: Declared[Bits] = field(ChoiceField(choices=Bits), default=Bits.ONE)

    class Plain(Record):
        name: Declared[str] = field(TextField(max_length=9))

    class Vague(Record):
        state: Declared[Shy] = field(ChoiceField(choices=Shy), default=Shy.ONE)

    class Chosen(Record):
        state: Declared[State] = field(MoreChoice(choices=State), default=State.NEW)

    return SimpleNamespace(
        Node=Node,
        Tag=Tag,
        NODE=node_,
        TAG=tag_,
        READY=ready_,
        CORRECT=correct_,
        LIFE=life_,
        Odd=Odd,
        Set=Set,
        Plain=Plain,
        Vague=Vague,
        Chosen=Chosen,
    )


def the() -> SimpleNamespace:
    return gives(declared)


def test_a_move_is_equal_only_to_its_own_class() -> None:
    got = gives(
        Move.__eq__,
        the().READY,
        MoreMove("ready", State.NEW, State.READY, needs=("has_items",)),
    )
    assert not got


def test_a_lifecycle_is_equal_only_to_its_own_class() -> None:
    got = gives(Lifecycle.__eq__, the().LIFE, object.__new__(Plainly))
    assert not got


def test_the_state_is_exactly_a_choice() -> None:
    doctype = gives(define, "sample.chosen", 1, the().Chosen).doctype
    said = str(
        refuses(
            DefinitionError,
            Lifecycle,
            doctype,
            the().Chosen.state,
            start=State.NEW,
            moves=(the().READY,),
        )
    )
    assert said == "sample.chosen: must have a choice of its own as its state"


def test_a_code_read_from_data_finds_its_move() -> None:
    same = gives(
        eq,
        gives(the().LIFE.after, anew("ready"), State.NEW, ITEMS),
        gives(Accepted, State.READY),
    )
    assert same


@final
@dataclass(frozen=True)
class Unasked(FieldType[State, Absence]):
    """A kind from outside that is no choice and fails once it is told to.

    It notes what it is asked first: the core takes its failure as an answer.
    """

    armed: ClassVar[list[bool]] = []
    noted: ClassVar[list[object]] = []

    @property
    @override
    def value_type(self) -> type[State]:
        return State

    @override
    def validate(self, value: object) -> Accepted[State] | Rejected[Absence]:
        if self.armed:
            self.noted.append(value)
            raise RuntimeError
        return Accepted(value) if type(value) is State else absence(value)


def test_nothing_is_asked_of_a_kind_to_find_the_state() -> None:
    def declare_custom() -> type[Record]:
        class Custom(Record):
            before: Declared[State] = field(Unasked(), default=State.DONE)
            state: Declared[State] = field(Unasked(), default=State.NEW)

        return Custom

    record = gives(declare_custom)
    kind = gives(define, "sample.custom", 1, record).doctype
    Unasked.noted.clear()
    Unasked.armed.append(True)
    heard = said(Lifecycle, kind, record.state, start=State.NEW, moves=(the().READY,))
    Unasked.armed.clear()
    assert Unasked.noted == []
    words = "sample.custom: must have a choice of its own as its state"
    assert heard == f"DefinitionError: {words}"


def test_an_unhashable_record_class_has_a_lifecycle_with_a_hash() -> None:
    def declare_unhashed() -> type[Record]:
        class Meta(type(Record)):
            __hash__ = None

        class Unhashed(Record, metaclass=Meta):
            state: Declared[State] = field(
                ChoiceField(choices=State), default=State.NEW
            )

        return Unhashed

    record = gives(declare_unhashed)
    kind = gives(define, "sample.unhashed", 1, record).doctype
    life = gives(Lifecycle, kind, record.state, start=State.NEW, moves=(the().READY,))
    number = gives(hash, life)
    assert type(number) is int


@pytest.mark.parametrize("near", [" K", "K ", "\u212a"])
def test_a_text_near_a_code_or_a_need_is_another(near: str) -> None:
    life = of(gives(Move, "K", State.NEW, State.DONE, needs=("K",)))
    unknown = gives(Rejected, (gives(UnknownMove),))
    same = gives(eq, gives(life.after, near, State.NEW, frozenset({"K"})), unknown)
    assert same
    blocked = gives(Rejected, (gives(Blocked, ("K",)),))
    same_2 = gives(eq, gives(life.after, "K", State.NEW, frozenset({near})), blocked)
    assert same_2


def test_a_code_one_character_away_is_another_move_or_none() -> None:
    mine = gives(Move, "approve_01", State.NEW, State.READY)
    life = of(mine)
    none = gives(Rejected, (gives(UnknownMove),))
    wrong = []
    for near in neighbours("approve_01"):
        if gives(ne, gives(life.after, near, State.NEW), none):
            wrong.append((near, "taken for it"))
        if not is_name(near):
            answer = said(Move, near, State.NEW, State.DONE)
            if not answer.startswith("DefinitionError: "):
                wrong.append((near, answer))
            continue
        other = gives(Move, near, State.NEW, State.DONE)
        both = of(mine, other)
        first = gives(both.after, "approve_01", State.NEW)
        second = gives(both.after, near, State.NEW)
        if gives(ne, first, gives(Accepted, State.READY)) or gives(
            ne, second, gives(Accepted, State.DONE)
        ):
            wrong.append((near, "mixed up"))
        if gives(eq, of(other), of(gives(Move, "approve_01", State.NEW, State.DONE))):
            wrong.append((near, "equal"))
    assert wrong == []


def test_a_need_one_character_away_does_not_meet_it() -> None:
    mine = gives(Move, "go", State.NEW, State.READY, ("paid_01",))
    life = of(mine)
    blocked = gives(Rejected, (gives(Blocked, ("paid_01",)),))
    wrong = []
    for near in neighbours("paid_01"):
        if gives(ne, gives(life.after, "go", State.NEW, frozenset({near})), blocked):
            wrong.append((near, "met"))
        needs = ("paid_01", near)
        if not is_name(near):
            answer = said(Move, "go", State.NEW, State.READY, needs)
            if not answer.startswith("DefinitionError: "):
                wrong.append((near, answer))
            continue
        both = of(gives(Move, "go", State.NEW, State.READY, needs))
        judged = gives(both.after, "go", State.NEW)
        if gives(ne, judged, gives(Rejected, (gives(Blocked, needs),))):
            wrong.append((near, "one of the two"))
        if gives(eq, of(gives(Move, "go", State.NEW, State.READY, (near,))), life):
            wrong.append((near, "equal"))
    assert wrong == []
