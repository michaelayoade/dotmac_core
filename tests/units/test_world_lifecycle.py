"""The small world of K15a: moves with needs met and unmet (DEC-023)."""

import operator
from enum import Enum
from itertools import combinations, product

from fixed import gives, said

from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.lifecycle import (
    Blocked,
    Lifecycle,
    Move,
    NoLifecycle,
    NotFromHere,
    UnknownMove,
    UnknownState,
)
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Member, Record, Schema, schema_of
from dotmac_core.text_field import TextField


class State(Enum):
    A = "a"
    B = "b"
    C = "c"


class Other(Enum):
    A = "a"
    B = "b"
    C = "c"


CHOICE = ChoiceField(choices=State)


class Multi(Record):
    first: Declared[State] = field(CHOICE, default=State.A)
    middle: Declared[State] = field(CHOICE, default=State.B)
    last: Declared[State] = field(CHOICE, default=State.C)
    open: Declared[State] = field(CHOICE)
    maybe: Declared[State | None] = field(Nullable(CHOICE), default=State.A)
    text: Declared[str] = field(TextField(max_length=9), default="a")


class Tag(Record):
    first: Declared[State] = field(CHOICE, default=State.A)


MULTI = define("sample.multi", 1, Multi).doctype
TAG = define("other.multi", 1, Tag).doctype
STATES = (State.A, State.B, State.C)
NEEDS = ((), ("z",), ("z", "a"), ("z", "a", "m"))
#: Each need said or not, with and without a name that no move knows.
SAID = tuple(
    frozenset(
        name for name, kept in zip(("z", "a", "m", "x"), taken, strict=True) if kept
    )
    for taken in product((False, True), repeat=4)
)
NAME_RULE = "must be ASCII letters, digits and _, starting with a letter"
#: (code, before) to (after, needs): the second differs from the first everywhere.
FIRST = {
    ("go", State.A): (State.B, ("z", "a")),
    ("go", State.B): (State.C, ()),
    ("stay", State.A): (State.A, ("m",)),
    ("stay", State.C): (State.C, ()),
    ("back", State.C): (State.A, ("x", "z", "a")),
}
SECOND = {
    ("go", State.A): (State.C, ("m",)),
    ("go", State.C): (State.B, ("z",)),
    ("stay", State.B): (State.B, ("z", "a")),
    ("back", State.B): (State.A, ()),
}


def refusal(subject: str, rule: str) -> str:
    return f"DefinitionError: {subject}: {rule}"


def lifecycle(table: dict) -> Lifecycle:
    moves = tuple(
        gives(Move, code, before, after, needs)
        for (code, before), (after, needs) in table.items()
    )
    return gives(Lifecycle, MULTI, Multi.first, start=State.A, moves=moves)


def check(
    life: Lifecycle, table: dict, code: object, now: object, met: frozenset
) -> None:
    """One question, with the answer worked out from the table of the paper."""
    case = (code, now, sorted(met))
    answer = gives(life.after, code, now, met)
    fault = None
    if not any(now is state for state in STATES):
        fault = UnknownState()
    elif code not in [known for known, _before in table]:
        fault = UnknownMove()
    elif (code, now) not in table:
        fault = NotFromHere()
    if fault is not None:
        assert answer == Rejected((fault,)), case
        return
    after, needs = table[code, now]
    missing = sorted(set(needs) - met)
    if not missing:
        assert type(answer) is Accepted, case
        assert answer.value is after, case
        return
    assert type(answer) is Rejected, case
    assert [type(error) for error in answer.errors] == [Blocked], case
    # All that is missing, each once; the paper names no order.
    assert type(answer.errors[0].needs) is tuple, case
    assert sorted(answer.errors[0].needs) == missing, case


def one_move() -> None:
    """Every pair of states and every number of needs, met and unmet, both ways."""
    for before, after, needs in product(STATES, STATES, NEEDS):
        table = {("go", before): (after, needs)}
        life = lifecycle(table)
        for now, code in product(STATES, ("go", "other")):
            for met in (*SAID, *SAID[::-1]):
                check(life, table, code, now, met)


def side_by_side() -> None:
    """Two lifecycles with the same codes, asked in turn."""
    lives = [(lifecycle(FIRST), FIRST), (lifecycle(SECOND), SECOND)]
    codes = ("go", "stay", "back", "other", "", None, 5)
    states = (*STATES, "a", None, Other.A, 5)
    met_sets = (
        frozenset(),
        frozenset(("z", "a", "m", "x")),
        frozenset(("z",)),
        frozenset(("a",)),
        frozenset(("x", "z")),
        frozenset(("stranger",)),
    )
    for code, now, met in product(codes, states, met_sets):
        for life, table in (*lives, lives[0]):
            check(life, table, code, now, met)
            check(life, table, code, now, frozenset(("z", "a", "m", "x")))
            check(life, table, code, now, met)
    life = lives[0][0]
    assert gives(life.after, "go", State.B) == Accepted(State.C)
    assert gives(life.after, "back", State.C) != Accepted(State.A)


def keeping() -> None:
    """What is made says what was given, and each state field has its own start."""
    moves = (gives(Move, "go", State.A, State.B),)
    fields = {"first": State.A, "middle": State.B, "last": State.C}
    declared = (Multi.first, Multi.middle, Multi.last, Multi.open, Multi.maybe)
    names = ("first", "middle", "last", "open", "maybe", "text")
    for name, state, start in (
        (name, state, start)
        for name, state in zip(names, (*declared, Multi.text), strict=True)
        for start in STATES
    ):
        if name in ("maybe", "text"):
            words = "must have a choice of its own as its state"
        elif fields.get(name) is not start:
            words = f"must have its start as the default of {name}"
        else:
            life = gives(Lifecycle, MULTI, state, start=start, moves=moves)
            assert life.doctype is MULTI, name
            assert (life.state, life.start, life.moves) == (name, start, moves), name
            continue
        answer = said(Lifecycle, MULTI, state, start=start, moves=moves)
        assert answer == refusal("sample.multi", words), (name, start)
    extended()
    wrong = refusal("sample.multi", "must have a choice of its own as its state")
    for state in (Tag.first, "first", None):
        answer = said(Lifecycle, MULTI, state, start=State.A, moves=moves)
        assert answer == wrong, state
    life = gives(Lifecycle, TAG, Tag.first, start=State.A, moves=moves)
    assert (life.doctype, life.state) == (TAG, "first")
    for doctype in (MULTI, TAG, MULTI):
        assert gives(NoLifecycle, doctype).doctype is doctype
    none = refusal("doctype", "must be a DocType")
    for bad in (None, Multi, "sample.multi"):
        assert said(NoLifecycle, bad) == none, bad
        answer = said(Lifecycle, bad, Multi.first, start=State.A, moves=moves)
        assert answer == none, bad


def extended() -> None:
    """A DocType with an extended schema keeps its own state."""
    part = gives(Schema, "Added", (gives(Member, "state", CHOICE, default=State.A),))
    wide = gives(schema_of(Multi).extended, "hr", part)
    doctype = gives(define, "sample.multi", 1, Multi, schema=wide).doctype
    moves = (gives(Move, "go", State.A, State.B),)
    life = gives(Lifecycle, doctype, Multi.first, start=State.A, moves=moves)
    assert (life.doctype, life.state) == (doctype, "first")


def broken(code: object, needs: object) -> Move:
    """A copy that was given other parts than it was made with."""
    move = gives(Move, "on", State.B, State.C)
    object.__setattr__(move, "code", code)
    object.__setattr__(move, "needs", needs)
    return move


def moves_refused() -> None:
    """A wrong move first, in the middle and last, and a code that leaves twice."""
    good = (
        gives(Move, "go", State.A, State.B),
        gives(Move, "on", State.B, State.C),
        gives(Move, "back", State.C, State.A),
    )
    states = "must go from a state to a state of State"
    bad = [
        (gives(Move, "bad", Other.B, State.C), refusal("bad", states)),
        (gives(Move, "bad", State.B, Other.C), refusal("bad", states)),
        (gives(Move, "bad", Other.B, Other.C), refusal("bad", states)),
        (broken("a b", ()), refusal("a b", NAME_RULE)),
        (broken("on", ["z"]), refusal("on", "must have a tuple of needs")),
        (broken("on", ("z", "_a")), refusal("_a", NAME_RULE)),
        (broken("on", ("z", "a", "z")), refusal("z", "must be there once")),
    ]
    none = refusal("sample.multi", "must have a tuple of moves")
    bad += [(None, none), ("x", none)]
    for (move, words), at in product(bad, range(3)):
        moves = (*good[:at], move, *good[at + 1 :])
        answer = said(Lifecycle, MULTI, Multi.first, start=State.A, moves=moves)
        assert answer == words, (at, words)
    for moves in ((), list(good), None, good[0]):
        answer = said(Lifecycle, MULTI, Multi.first, start=State.A, moves=moves)
        assert answer == none, moves
    for (one, two), after in product(combinations(range(3), 2), STATES):
        moves = list(good)
        moves[one] = gives(Move, "go", State.A, State.B)
        moves[two] = gives(Move, "go", State.A, after)
        words = refusal("go", "must leave A once")
        answer = said(Lifecycle, MULTI, Multi.first, start=State.A, moves=tuple(moves))
        assert answer == words, (one, two, after)
    for before in (State.B, State.C):
        twice = (*good, gives(Move, "go", before, State.B))
        answer = said(Lifecycle, MULTI, Multi.first, start=State.A, moves=twice)
        assert answer == "made", before


def making_moves() -> None:
    """A move by itself: its code and each need, in every position."""
    for bad in ("", "a b", "_a", None, 3):
        words = refusal(str(bad), NAME_RULE)
        assert said(Move, bad, State.A, State.B) == words, bad
        for at in range(3):
            needs = ["z", "a"]
            needs.insert(at, bad)
            answer = said(Move, "go", State.A, State.B, tuple(needs))
            assert answer == words, (bad, at)
    for bad in (["z"], None, "z", frozenset()):
        words = refusal("go", "must have a tuple of needs")
        assert said(Move, "go", State.A, State.B, bad) == words, bad
    for one, two in combinations(range(3), 2):
        needs = ["z", "a", "m"]
        needs[two] = needs[one]
        words = refusal(needs[one], "must be there once")
        answer = said(Move, "go", State.A, State.B, tuple(needs))
        assert answer == words, (one, two)


def comparing() -> None:
    """Moves and lifecycles alike but in one thing, the first or the last move."""
    parts = [
        ("go", State.A, State.B, ("z",)),
        ("on", State.A, State.B, ("z",)),
        ("go", State.C, State.B, ("z",)),
        ("go", State.A, State.C, ("z",)),
        ("go", State.A, State.B, ("a",)),
    ]
    moves = [gives(Move, *one) for one in parts]
    for (one, move), (two, other) in product(enumerate(moves), repeat=2):
        twin = gives(Move, *parts[two])
        assert gives(operator.eq, move, twin) is (one == two), (one, two)
        assert gives(operator.eq, move, other) is (one == two), (one, two)
    other = gives(Move, "last", State.C, State.C)
    lives = [
        (moves[0], other),
        (moves[1], other),
        (moves[3], other),
        (moves[0], gives(Move, "last", State.C, State.A)),
    ]
    made = [
        gives(Lifecycle, MULTI, Multi.first, start=State.A, moves=both)
        for both in lives
    ]
    for (one, life), (two, both) in product(enumerate(made), enumerate(lives)):
        twin = gives(Lifecycle, MULTI, Multi.first, start=State.A, moves=both)
        assert gives(operator.eq, life, twin) is (one == two), (one, two)
        if one == two:
            assert gives(hash, life) == gives(hash, twin), one


def showing() -> None:
    """``repr`` names the key, the state and each move, and shows no default."""
    moves = (
        gives(Move, "go", State.A, State.B, ("z", "a")),
        gives(Move, "on", State.B, State.C),
        gives(Move, "back", State.C, State.C),
    )
    life = gives(Lifecycle, MULTI, Multi.first, start=State.A, moves=moves)
    shown = gives(repr, life)
    for part in ("sample.multi", "first", "go", "on", "back", "z", "a"):
        assert part in shown, part
    for move, ends in zip(moves, ("A -> B", "B -> C", "C -> C"), strict=True):
        assert ends in gives(repr, move), ends
        assert gives(repr, move) in shown, ends


def test_the_world_of_lifecycles() -> None:
    one_move()
    side_by_side()
    keeping()
    moves_refused()
    making_moves()
    comparing()
    showing()
