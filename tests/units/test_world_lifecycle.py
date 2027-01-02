"""The small world of K15a: moves with needs met and unmet (DEC-023)."""

import operator
from dataclasses import dataclass
from enum import Enum, Flag, IntEnum, StrEnum
from functools import cache, partial
from itertools import combinations, permutations, product
from operator import eq, getitem, or_
from types import SimpleNamespace
from weakref import proxy

import lets_in
from fixed import again, anew, gives, namesake, read, said, told_apart

from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.fields import MISSING, Accepted, Rejected
from dotmac_core.integer_field import IntegerField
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


class Odd(Enum):
    """States that can't be hashed."""

    A = "a"
    B = "b"

    def __eq__(self, other: object) -> bool:
        return self is other

    __hash__ = None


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


def move_of(code: str, before: State, after: State, needs: tuple = ()) -> Move:
    """Make a move and look at what it kept."""
    move = gives(Move, code, before, after, needs)
    assert type(move) is Move
    same = gives(eq, (type(read(move, "code")), read(move, "code")), (str, code))
    assert same
    assert move.before is before
    assert move.after is after
    same_2 = gives(eq, (type(move.needs), move.needs), (tuple, needs))
    assert same_2
    return move


class Label(str):
    """A name of a class of its own, which can't be compared with another."""

    __slots__ = ()
    __hash__ = str.__hash__

    def __eq__(self, other: object) -> bool:
        if isinstance(other, Label) and other is not self:
            words = "names are not compared"
            raise TypeError(words)
        return str.__eq__(self, other)


def own_names() -> None:
    """A state is known by which it is, never by comparing its name (K15a)."""
    labelled = Enum("Labelled", [(Label("A"), 1), (Label("B"), 2)])
    first, second = labelled.__members__.values()

    def declare_named() -> type[Record]:
        class Named(Record):
            state: Declared[labelled] = field(
                ChoiceField(choices=labelled), default=first
            )

        return Named

    Named = gives(declare_named)  # noqa: N806 - a class

    doctype = gives(define, "sample.named", 1, Named).doctype
    moves = (
        gives(Move, "go", first, second),
        gives(Move, "go", second, first),
    )
    life = gives(Lifecycle, doctype, Named.state, start=first, moves=moves)
    for now, then in ((first, second), (second, first)):
        answer = gives(life.after, "go", now)
        assert type(answer) is Accepted
        assert answer.value is then


def life_of(
    moves: tuple,
    doctype: object = None,
    state: object = None,
    start: State = State.A,
    name: str = "first",
) -> Lifecycle:
    """Make a lifecycle and look at what it kept."""
    doctype = the().MULTI if doctype is None else doctype
    state = the().Multi.first if state is None else state
    life = gives(Lifecycle, doctype, state, start=start, moves=moves)
    assert type(life) is Lifecycle
    assert life.doctype is doctype
    same = gives(eq, (type(life.state), life.state), (str, name))
    assert same
    assert life.start is start
    assert type(life.moves) is tuple
    assert len(life.moves) == len(moves)
    assert all(map(operator.is_, life.moves, moves))
    return life


def lifecycle(table: dict) -> Lifecycle:
    return life_of(
        tuple(
            move_of(code, before, after, needs)
            for (code, before), (after, needs) in table.items()
        )
    )


def check(life: Lifecycle, table: dict, code: object, now: object, met: object) -> None:
    """One question, with the answer worked out from the table of the paper.

    ``None`` for ``met`` leaves it out. The answer is taken apart into plain things.
    """
    case = (code, now, met)
    given = (code, now) if met is None else (code, now, met)
    ask = partial(life.after, *given)
    met = () if met is None else met
    fault = None
    if not any(now is state for state in STATES):
        fault = UnknownState
    elif not any(type(code) is str and code == known for known, _before in table):
        fault = UnknownMove
    elif (code, now) not in table:
        fault = NotFromHere
    missing: list[str] = []
    if fault is None:
        after, needs = table[code, now]
        missing = [name for name in needs if name not in met]
        if missing:
            fault = Blocked

    def judged(answer: object) -> None:
        if fault is None:
            assert type(answer) is Accepted, case
            assert answer.value is after, case
            return
        assert type(answer) is Rejected, case
        assert type(answer.errors) is tuple, case
        assert [type(error) for error in answer.errors] == [fault], case
        if fault is Blocked:
            # All that is missing, each once, in the order the move says them.
            told = answer.errors[0].needs
            assert type(told) is tuple, case
            assert [(type(name), name) for name in told] == [
                (str, name) for name in missing
            ], case

    # Twice running, and again after a move that is allowed.
    first, second = gives(ask), gives(ask)
    judged(first)
    judged(second)
    if fault is not None:
        code_of, before = next(iter(table))
        gives(life.after, code_of, before, frozenset(table[code_of, before][1]))
        judged(gives(ask))


def one_move() -> None:
    """Every pair of states and every number of needs, met and unmet, both ways."""
    for before, after, needs in product(STATES, STATES, NEEDS):
        table = {("go", before): (after, needs)}
        life = lifecycle(table)
        for now, code in product(STATES, ("go", "other")):
            for met in (*SAID, None, *SAID[::-1], None):
                check(life, table, code, now, met)


def side_by_side() -> None:
    """Two lifecycles with the same codes, asked in turn."""
    lives = [(lifecycle(FIRST), FIRST), (lifecycle(SECOND), SECOND)]
    codes = ("go", "stay", "back", "other", "", None, 5, [])
    states = (*STATES, "a", None, Other.A, 5, [], {})
    met_sets = (
        frozenset(),
        frozenset(("z", "a", "m", "x")),
        frozenset(("z",)),
        frozenset(("a",)),
        frozenset(("x", "z")),
        frozenset(("stranger",)),
        None,
    )
    for code, now, met in product(codes, states, met_sets):
        for life, table in (*lives, gives(getitem, lives, 0)):
            check(life, table, code, now, met)
            check(life, table, code, now, frozenset(("z", "a", "m", "x")))
            check(life, table, code, now, met)


def three_of_one_code() -> None:
    """Three moves share a code: the right one is first, in the middle and last."""
    table = {
        ("go", State.A): (State.B, ("z",)),
        ("go", State.B): (State.C, ("a",)),
        ("go", State.C): (State.A, ("m",)),
    }
    moves = [move_of("go", before, *table["go", before]) for before in STATES]
    for order in permutations(moves):
        life = life_of(order)
        for now, met in product(STATES, (*SAID, None)):
            check(life, table, "go", now, met)


def keeping() -> None:
    """What is made says what was given, and each state field has its own start."""
    moves = (move_of("go", State.A, State.B),)
    fields = {"first": State.A, "middle": State.B, "last": State.C}
    declared = (
        the().Multi.first,
        the().Multi.middle,
        the().Multi.last,
        the().Multi.open,
        the().Multi.maybe,
    )
    names = ("first", "middle", "last", "open", "maybe", "text", "first2")
    fields["first2"] = State.A
    good = partial(
        Lifecycle, the().MULTI, the().Multi.first, start=State.A, moves=moves
    )
    for name, state, start in (
        (name, state, start)
        for name, state in zip(
            names, (*declared, the().Multi.text, the().Multi.first2), strict=True
        )
        for start in (*STATES, Other.A, None, [], {})
    ):
        if name in ("maybe", "text"):
            words = "must have a choice of its own as its state"
        elif name not in fields or fields[name] is not start:
            words = f"must have its start as the default of {name}"
        else:
            life_of(moves, the().MULTI, state, start, name)
            continue
        bad = partial(Lifecycle, the().MULTI, state, start=start, moves=moves)
        again(refusal("sample.multi", words), bad, good)
    extended()
    wrong = refusal("sample.multi", "must have a choice of its own as its state")
    for state in (the().Tag.first, "first", None, [], {}):
        bad = partial(Lifecycle, the().MULTI, state, start=State.A, moves=moves)
        again(wrong, bad, good)
    life_of(moves, the().TAG, the().Tag.first)
    # The same key for another record, after the first one's lifecycles.
    twin = gives(define, "sample.multi", 2, the().Tag).doctype
    life_of(moves, twin, the().Tag.first)
    renamed = gives(define, "sample.multi", 3, the().Renamed).doctype
    life_of(moves, renamed, the().Renamed.other, name="other")
    life_of(moves, the().MULTI, the().Multi.middle, State.B, "middle")
    for doctype in (the().MULTI, the().TAG, the().MULTI):
        plain = gives(NoLifecycle, doctype)
        assert type(plain) is NoLifecycle
        assert plain.doctype is doctype
    none = refusal("doctype", "must be a DocType")
    for bad in (None, the().Multi, "sample.multi", [], {}):
        again(none, partial(NoLifecycle, bad), partial(NoLifecycle, the().MULTI))
        wrong_one = partial(
            Lifecycle, bad, the().Multi.first, start=State.A, moves=moves
        )
        again(none, wrong_one, good)
    words = refusal("lifecycle", "must be a Lifecycle")
    life = gives(good)
    for bad in (gives(NoLifecycle, the().MULTI), None, []):
        wrong_one = partial(Lifecycle.after, bad, "go", State.A)
        again(words, wrong_one, partial(life.after, "go", State.A))


def extended() -> None:
    """A DocType with an extended schema keeps its own state."""
    part = gives(
        Schema, "Added", (gives(Member, "state", the().CHOICE, default=State.A),)
    )
    wide = gives(gives(schema_of, the().Multi).extended, "hr", part)
    doctype = gives(define, "sample.multi", 1, the().Multi, schema=wide).doctype
    life_of((move_of("go", State.A, State.B),), doctype)
    moves = (move_of("go", State.A, State.B),)

    def life(name: str) -> object:
        more = (
            gives(Member, "state", the().CHOICE, default=State.A),
            gives(Member, name, the().CHOICE, default=State.A),
        )
        schema = gives(
            gives(schema_of, the().Multi).extended, "hr", gives(Schema, "Added", more)
        )
        made = gives(define, "sample.multi", 1, the().Multi, schema=schema).doctype
        return gives(Lifecycle, made, the().Multi.first, start=State.A, moves=moves)

    told_apart(*((life(name), life(name)) for name in ("a", "b", "c")))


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
    fine = partial(Lifecycle, the().MULTI, the().Multi.first, start=State.A, moves=good)
    none = refusal("sample.multi", "must have a tuple of moves")
    bad += [(None, none), ("x", none), ([], none), ({}, none)]
    for (move, words), at in product(bad, range(3)):
        moves = (
            *gives(getitem, good, slice(None, at, None)),
            move,
            *gives(getitem, good, slice(at + 1, None, None)),
        )
        bad_one = partial(
            Lifecycle, the().MULTI, the().Multi.first, start=State.A, moves=moves
        )
        again(words, bad_one, fine)
    for moves in ((), list(good), None, gives(getitem, good, 0)):
        bad_one = partial(
            Lifecycle, the().MULTI, the().Multi.first, start=State.A, moves=moves
        )
        again(none, bad_one, fine)
    for (one, two), after in product(combinations(range(3), 2), STATES):
        moves = list(good)
        moves[one] = gives(Move, "go", State.A, State.B)
        moves[two] = gives(Move, "go", State.A, after)
        # The second of the three moves as they stand goes from A to B.
        ends = "both to B and to " + after.name
        if one == 1 or after is State.B:
            ends = "again to B"
        words = refusal("go", f"must leave A once in sample.multi, not {ends}")
        bad_one = partial(
            Lifecycle, the().MULTI, the().Multi.first, start=State.A, moves=tuple(moves)
        )
        again(words, bad_one, fine)
    for before, after in product(STATES, STATES):
        twice = (move_of("go", before, State.A), move_of("go", before, after))
        ends = "again to A" if after is State.A else f"both to A and to {after.name}"
        rule = f"must leave {before.name} once in sample.multi, not {ends}"
        words = refusal("go", rule)
        for at in range(len(good)):
            moves = (
                *gives(
                    getitem,
                    gives(getitem, good, slice(1, None, None)),
                    slice(None, at, None),
                ),
                gives(getitem, twice, 0),
                *gives(
                    getitem,
                    gives(getitem, good, slice(1, None, None)),
                    slice(at, None, None),
                ),
                gives(getitem, twice, 1),
            )
            bad_one = partial(
                Lifecycle, the().MULTI, the().Multi.first, start=State.A, moves=moves
            )
            again(words, bad_one, fine)
    for before in (State.B, State.C):
        life_of((*good, move_of("go", before, State.B)))


def making_moves() -> None:
    """A move by itself: its code and each need, in every position."""
    good = partial(Move, "go", State.A, State.B, ("z", "a"))
    for bad, shown in (
        ("", ""),
        ("a b", "a b"),
        ("_a", "_a"),
        (None, "None"),
        (3, "3"),
        ([], "list"),
        ({}, "dict"),
    ):
        words = refusal(shown, NAME_RULE)
        again(words, partial(Move, bad, State.A, State.B), good)
        for at in range(3):
            needs = ["z", "a"]
            needs.insert(at, bad)
            again(words, partial(Move, "go", State.A, State.B, tuple(needs)), good)
    for bad in (["z"], None, "z", frozenset(), {}):
        words = refusal("go", "must have a tuple of needs")
        again(words, partial(Move, "go", State.A, State.B, bad), good)
    for one, two in combinations(range(3), 2):
        needs = ["z", "a", "m"]
        needs[two] = needs[one]
        words = refusal(needs[one], "must be there once")
        again(words, partial(Move, "go", State.A, State.B, tuple(needs)), good)


def alike() -> None:
    """Codes, needs and names of the state that begin alike, each way."""
    table = {
        ("seek", State.A): (State.B, ("points",)),
        ("seeker", State.A): (State.C, ("point",)),
        ("seeker", State.B): (State.A, ("crm", "crmplus")),
        ("see", State.C): (State.A, ("crmplus",)),
        # In case only, and alike at the end or before the underscore.
        ("SEEK", State.A): (State.A, ("has_items",)),
        ("reseek", State.A): (State.B, ("HAS_ITEMS",)),
    }
    # The moves as they stand and backwards: the longer code first, and last.
    lifecycle(dict(reversed(table.items())))
    life = lifecycle(table)
    names = ("point", "points", "crm", "crmplus")
    names += ("has_items", "has_access", "HAS_ITEMS", "items")
    met_sets = [frozenset(), frozenset(names)]
    met_sets += [frozenset((name,)) for name in names]
    met_sets += [frozenset(names) - {name} for name in names]
    codes = ("se", "see", "seek", "seeke", "seeker", "seekers", "SEEK", "reseek", "eek")
    for code, now, met in product(codes, STATES, met_sets):
        check(life, table, code, now, met)
    for one in (
        ("point", "points"),
        ("points", "point"),
        ("crmplus", "crm"),
        ("has_items", "HAS_ITEMS"),
    ):
        move_of("go", State.A, State.B, one)
    moves = (move_of("go", State.A, State.B),)
    cases = (
        (the().Seeking.seek, "seek", State.A),
        (the().Seeking.seeker, "seeker", State.B),
        (the().Seeking.Seek, "Seek", State.C),
    )
    for state, name, start in (*cases, *cases[::-1]):
        life_of(moves, the().SEEKING, state, start, name)


class Gone:
    pass


def odd_states() -> None:
    """States that can't be hashed, asked and refused like any other."""
    moves = (
        gives(Move, "go", Odd.A, Odd.B, ("z",)),
        gives(Move, "back", Odd.B, Odd.A),
    )
    good = partial(Lifecycle, the().ODD, the().Unhashed.state, start=Odd.A, moves=moves)
    life = gives(good)
    for _ in range(2):
        answer = gives(life.after, "back", Odd.A)
        assert [type(error) for error in answer.errors] == [NotFromHere]
        for one in moves:
            twin = gives(Move, read(one, "code"), one.before, one.after, one.needs)
            told_apart((one, twin))
        again_ = gives(good)
        same = gives(operator.eq, life, again_)
        assert same is True
        got = gives(hash, life)
        got_2 = gives(hash, again_)
        assert got == got_2
        answer = gives(life.after, "go", Odd.A, frozenset(("z",)))
        assert type(answer) is Accepted
        assert answer.value is Odd.B
        for now in ("a", [], State.A):
            answer = gives(life.after, "go", now)
            assert [type(error) for error in answer.errors] == [UnknownState]
    ends = ((Odd.A, Odd.B), (Odd.B, Odd.B), (Odd.A, Odd.A))
    told_apart(*((gives(Move, "go", *e), gives(Move, "go", *e)) for e in ends))

    def odd(after: Odd) -> Lifecycle:
        one = gives(Move, "go", Odd.A, after)
        return gives(
            Lifecycle, the().ODD, the().Unhashed.state, start=Odd.A, moves=(one,)
        )

    told_apart(*((odd(after), odd(after)) for after in (Odd.B, Odd.A)))
    words = refusal("sample.odd", "must have its start as the default of state")
    bad = partial(Lifecycle, the().ODD, the().Unhashed.state, start=Odd.B, moves=moves)
    again(words, bad, good)
    twice = (*moves, gives(Move, "go", Odd.A, Odd.A))
    bad = partial(Lifecycle, the().ODD, the().Unhashed.state, start=Odd.A, moves=twice)
    rule = "must leave A once in sample.odd, not both to B and to A"
    again(refusal("go", rule), bad, good)


def names_first() -> None:
    """Every need is judged as a name before any is counted."""
    gone = proxy(Gone())
    good = gives(Move, "go", State.A, State.B)
    for bad, shown in (("bad-name", "bad-name"), (gone, "ProxyType"), ([], "list")):
        words = refusal(shown, NAME_RULE)
        for needs in (("ok", "ok", bad), ("ok", bad, "ok"), (bad, "ok", "ok")):
            call = partial(Move, "on", State.B, State.C, needs)
            again(words, call, partial(Move, "on", State.B, State.C, ("ok",)))
            copy = broken("on", needs)
            made = partial(Lifecycle, the().MULTI, the().Multi.first, start=State.A)
            again(
                words, partial(made, moves=(good, copy)), partial(made, moves=(good,))
            )


class Bits(Flag):
    """A zero, a combination with a name and a second name are choices too."""

    OFF = 0
    ONE = 1
    TWO = 2
    FOUR = 4
    BOTH = 3
    AGAIN = 1


def flags() -> None:
    """What ``__members__`` holds is a state, and nothing else."""
    moves = (
        gives(Move, "go", Bits.OFF, Bits.BOTH),
        gives(Move, "go", Bits.BOTH, Bits.AGAIN),
        gives(Move, "go", Bits.AGAIN, Bits.OFF),
    )
    good = partial(
        Lifecycle, the().FLAGGED, the().Flagged.state, start=Bits.OFF, moves=moves
    )
    life = gives(good)
    for now, after in (
        (Bits.OFF, Bits.BOTH),
        (Bits.BOTH, Bits.ONE),
        (Bits.ONE, Bits.OFF),
        (Bits.AGAIN, Bits.OFF),
    ):
        answer = gives(life.after, "go", now)
        assert type(answer) is Accepted, now
        assert answer.value is after, now
    for now in (Bits.TWO, Bits.FOUR):
        answer = gives(life.after, "go", now)
        assert [type(error) for error in answer.errors] == [NotFromHere], now
    unnamed = gives(or_, Bits.TWO, Bits.FOUR)
    answer = gives(life.after, "go", unnamed)
    assert [type(error) for error in answer.errors] == [UnknownState]
    words = refusal("on", "must go from a state to a state of Bits")
    for ends in ((unnamed, Bits.OFF), (Bits.OFF, unnamed)):
        bad = (*moves, gives(Move, "on", *ends))
        call = partial(
            Lifecycle, the().FLAGGED, the().Flagged.state, start=Bits.OFF, moves=bad
        )
        again(words, call, good)
    twice = (*moves, gives(Move, "go", Bits.ONE, Bits.TWO))
    call = partial(
        Lifecycle, the().FLAGGED, the().Flagged.state, start=Bits.OFF, moves=twice
    )
    rule = "must leave ONE once in sample.flagged, not both to OFF and to TWO"
    again(refusal("go", rule), call, good)


def two_wrong() -> None:
    """Two parts wrong at once end in the words of one of them, and nothing else."""
    good = (gives(Move, "go", State.A, State.B),)
    moves_of = (None, (), [], (None,), (gives(Move, "go", Other.A, State.B),))
    states = (None, [], the().Tag.first, the().Multi.text)
    starts = (State.B, Other.A, None, [])
    none = refusal("doctype", "must be a DocType")
    for bad in (None, "sample.multi", [], the().Multi):
        for state, start, moves in product(
            (the().Multi.first, *states), (State.A, *starts), (good, *moves_of)
        ):
            call = partial(Lifecycle, bad, state, start=start, moves=moves)
            heard = said(call)
            assert heard == none, (bad, start, moves)
    wrong_state = refusal("sample.multi", "must have a choice of its own as its state")
    wrong_start = refusal("sample.multi", "must have its start as the default of first")
    wrong_moves = refusal("sample.multi", "must have a tuple of moves")
    wrong_ends = refusal("go", "must go from a state to a state of State")
    for state, start, moves in product(
        (the().Multi.first, *states), (State.A, *starts), (good, *moves_of)
    ):
        allowed = []
        if state is not the().Multi.first:
            allowed.append(wrong_state)
        if start is not State.A:
            allowed.append(wrong_start)
        if moves is not good:
            foreign = type(moves) is tuple and moves and type(moves[0]) is Move
            allowed.append(wrong_ends if foreign else wrong_moves)
        call = partial(Lifecycle, the().MULTI, state, start=start, moves=moves)
        heard_2 = said(call)
        assert heard_2 in (allowed or ["made"]), (state, start, moves)
    # The code is judged before the needs, whatever is wrong with those.
    for code, shown in (("", ""), (None, "None"), ([], "list"), ("a b", "a b")):
        for needs in (None, [], ("_a",), ("z", "z"), ([],)):
            call = partial(Move, code, State.A, State.B, needs)
            heard_3 = said(call)
            assert heard_3 == refusal(shown, NAME_RULE), (code, needs)
    words = refusal("lifecycle", "must be a Lifecycle")
    for code, now in (("", None), ([], []), (None, Other.A)):
        heard_4 = said(partial(Lifecycle.after, None, code, now))
        assert heard_4 == words, (code, now)


class Number(IntEnum):
    ONE = 1
    TWO = 2


class Stranger(IntEnum):
    ONE = 1
    TWO = 2


class Word(StrEnum):
    ONE = "one"
    TWO = "two"


class Foreigner(StrEnum):
    ONE = "one"
    TWO = "two"


class Loose(Enum):
    """Choices that all say they are equal."""

    ONE = 1
    TWO = 2

    def __eq__(self, other: object) -> bool:
        return type(other) is Loose

    def __hash__(self) -> int:
        return 0


def equal_values() -> None:
    """A state is one of the choices, not what is only equal to one."""
    cases = (
        (the().NUMBERED, the().Numbered.state, Number, Stranger, "Number"),
        (the().WORDED, the().Worded.state, Word, Foreigner, "Word"),
    )
    for doctype, state, own, foreign, kind in cases:
        one, two = own.ONE, own.TWO
        moves = (gives(Move, "go", one, two), gives(Move, "back", two, one))
        good = partial(Lifecycle, doctype, state, start=one, moves=moves)
        life = gives(good)
        answer = gives(life.after, "go", one)
        assert type(answer) is Accepted
        assert answer.value is two
        for alike_one in (foreign.ONE, one.value):
            words = refusal(
                read(doctype, "key"), "must have its start as the default of state"
            )
            bad = partial(Lifecycle, doctype, state, start=alike_one, moves=moves)
            again(words, bad, good)
            answer = gives(life.after, "go", alike_one)
            assert type(answer) is Rejected, alike_one
            assert [type(error) for error in answer.errors] == [UnknownState]
        for alike_one, alike_two in (
            (foreign.ONE, foreign.TWO),
            (one.value, two.value),
        ):
            words = refusal("on", f"must go from a state to a state of {kind}")
            for move in (
                gives(Move, "on", alike_one, two),
                gives(Move, "on", one, alike_two),
                gives(Move, "on", alike_two, two),
                gives(Move, "on", two, alike_one),
            ):
                for at in range(3):
                    mixed = (
                        *gives(getitem, moves, slice(None, at, None)),
                        move,
                        *gives(getitem, moves, slice(at, None, None)),
                    )
                    bad = partial(Lifecycle, doctype, state, start=one, moves=mixed)
                    again(words, bad, good)


def equal_members() -> None:
    """Each state has its own move, also where the choice calls them equal."""
    doctype = gives(define, "sample.loose", 1, the().Loosened).doctype
    one, two = Loose.ONE, Loose.TWO
    moves = (gives(Move, "go", one, two), gives(Move, "go", two, one))
    for order in (moves, tuple(reversed(moves))):
        life = gives(Lifecycle, doctype, the().Loosened.state, start=one, moves=order)
        for now, after in ((one, two), (two, one)):
            answer = gives(life.after, "go", now)
            assert type(answer) is Accepted, now.name
            assert answer.value is after, now.name


def namesakes() -> None:
    """A class that only has the name of the needed one is another class."""
    move = gives(Move, "go", State.A, State.B)
    life = gives(
        Lifecycle, the().MULTI, the().Multi.first, start=State.A, moves=(move,)
    )
    held = {"code": "go", "before": State.A, "after": State.B, "needs": ()}
    other_move = type("Move", (), held)()
    held = {
        "doctype": the().MULTI,
        "state": "first",
        "start": State.A,
        "moves": (move,),
    }
    other_life = type("Lifecycle", (), held)()
    for one, other in ((move, other_move), (life, other_life)):
        same = gives(operator.eq, one, other)
        assert same is False
        same_2 = gives(operator.ne, one, other)
        assert same_2 is True
    words = refusal("lifecycle", "must be a Lifecycle")
    again(
        words,
        partial(Lifecycle.after, other_life, "go", State.A),
        partial(Lifecycle.after, life, "go", State.A),
    )
    tuples = type("tuple", (tuple,), {})
    words = refusal("go", "must have a tuple of needs")
    bad = partial(Move, "go", State.A, State.B, tuples(("z",)))
    again(words, bad, partial(Move, "go", State.A, State.B, ("z",)))
    good = partial(
        Lifecycle, the().MULTI, the().Multi.first, start=State.A, moves=(move,)
    )
    words = refusal("sample.multi", "must have a tuple of moves")
    for moves in (tuples((move,)), (other_move,), (move, other_move)):
        bad = partial(
            Lifecycle, the().MULTI, the().Multi.first, start=State.A, moves=moves
        )
        again(words, bad, good)

    frozen = dataclass(frozen=True, slots=True, kw_only=True)
    look_alike = frozen(type("ChoiceField", (TextField,), {}))(max_length=3)

    def declare_looks() -> type[Record]:
        class Looks(Record):
            state: Declared[str] = field(look_alike)

        return Looks

    Looks = gives(declare_looks)  # noqa: N806 - a class

    looks = gives(define, "sample.looks", 1, Looks).doctype
    words = refusal("sample.looks", "must have a choice of its own as its state")
    bad = partial(Lifecycle, looks, Looks.state, start=State.A, moves=(move,))
    again(words, bad, good)
    needing = gives(Move, "go", State.A, State.B, ("z",))
    life = gives(
        Lifecycle, the().MULTI, the().Multi.first, start=State.A, moves=(needing,)
    )
    text = type("str", (str,), {})
    sets = type("frozenset", (frozenset,), {})
    for _ in range(2):
        answer = gives(life.after, text("go"), State.A, frozenset(("z",)))
        assert type(answer) is Rejected, answer
        assert [type(error) for error in answer.errors] == [UnknownMove]
        for met in (sets(("z",)), frozenset((text("z"),))):
            answer = gives(life.after, "go", State.A, met)
            assert type(answer) is Rejected, met
            assert [type(error) for error in answer.errors] == [Blocked], met
            same_3 = gives(eq, gives(getitem, answer.errors, 0).needs, ("z",))
            assert same_3
        answer = gives(life.after, "go", State.A, frozenset(("z",)))
        assert type(answer) is Accepted


def only_equal() -> None:
    """What is only equal, or the same text made anew, where identity or text counts."""
    one, two = Loose.ONE, Loose.TWO
    moves = ((one, two), (two, two), (one, one))
    told_apart(*((gives(Move, "go", *m), gives(Move, "go", *m)) for m in moves))
    shown = gives(repr, gives(Move, "go", two, one))
    assert shown == "Move(go: TWO -> ONE, needs ())", shown

    class Claims:
        def __eq__(self, other: object) -> bool:
            return True

        __hash__ = object.__hash__

    good_moves = (gives(Move, "advance", State.A, State.B, ("points",)),)
    good = partial(
        Lifecycle, the().MULTI, the().Multi.first, start=State.A, moves=good_moves
    )
    words = refusal("sample.multi", "must have a choice of its own as its state")
    bad = partial(Lifecycle, the().MULTI, Claims(), start=State.A, moves=good_moves)
    again(words, bad, good)
    life = gives(good)
    met = frozenset((anew("points"),))
    answer = gives(life.after, anew("advance"), State.A, met)
    assert type(answer) is Accepted, answer
    assert answer.value is State.B


def own_and_added() -> None:
    """Only a choice of the record's own is its state, whatever is added beside it."""
    moves = (gives(Move, "go", State.A, State.B),)
    added = gives(
        Schema,
        "Added",
        tuple(
            gives(Member, one, the().CHOICE, default=State.A) for one in ("n", "state")
        ),
    )

    def kind(record: type) -> object:
        wide = gives(gives(schema_of, record).extended, "extra", added)
        return gives(define, "sample.added", 1, record, schema=wide).doctype

    words = refusal("sample.added", "must have a choice of its own as its state")
    counted, both = kind(the().Counted), kind(the().Both)
    good = partial(Lifecycle, both, the().Both.state, start=State.B, moves=moves)
    life = gives(good)
    assert (type(life.state), life.state) == (str, "state")
    bad = partial(Lifecycle, counted, the().Counted.n, start=State.A, moves=moves)
    again(words, bad, good)
    words = refusal("sample.added", "must have its start as the default of state")
    again(
        words,
        partial(Lifecycle, both, the().Both.state, start=State.A, moves=moves),
        good,
    )
    # A choice without a default has no start, whatever stands for none.
    words = refusal("sample.added", "must have its start as the default of bare")
    for start in (State.A, MISSING, None):
        bad = partial(Lifecycle, both, the().Both.bare, start=start, moves=moves)
        again(words, bad, good)


def made_apart() -> None:
    """Equal DocTypes made apart give equal lifecycles, with equal hashes."""
    moves = (gives(Move, "go", State.A, State.B),)

    def pair() -> tuple[object, object]:
        own = gives(schema_of, the().Multi)
        fresh = gives(Schema, own.name, own.members)
        doctype = gives(define, "sample.multi", 1, the().Multi, schema=fresh).doctype
        life = gives(Lifecycle, doctype, the().Multi.first, start=State.A, moves=moves)
        return life, gives(NoLifecycle, doctype)

    for one, two in zip(pair(), pair(), strict=True):
        same = gives(operator.eq, one, two)
        assert same is True
        got = gives(hash, one)
        got_2 = gives(hash, two)
        assert got == got_2
        held = {one: 7}
        got_3 = gives(held.get, two)
        assert got_3 == 7


def needs_apart() -> None:
    """Equal needs that were made apart give the same hash."""
    needs = [(anew("points"), anew("point")) for _ in range(2)]
    one, two = (gives(Move, "go", State.A, State.B, mine) for mine in needs)
    assert needs[0] is not needs[1]
    same = gives(operator.eq, one, two)
    assert same is True
    got = gives(hash, one)
    got_2 = gives(hash, two)
    assert got == got_2


def claiming() -> None:
    """What only claims a class, or is gone, is shown by its own class."""

    class Claims:
        @property
        def __class__(self) -> type:
            return State

    unnamed = gives(or_, Bits.TWO, Bits.FOUR)
    for value, text in (
        (Claims(), "Claims"),
        (proxy(Gone()), "ProxyType"),
        (None, "None"),
        (2, "2"),
        ("A", "A"),
        (unnamed, "Bits"),
    ):
        move = gives(Move, "go", value, State.B)
        got = gives(repr, move)
        assert got == f"Move(go: {text} -> B, needs ())", text
        move = gives(Move, "go", State.B, value)
        got_2 = gives(repr, move)
        assert got_2 == f"Move(go: B -> {text}, needs ())", text


def move_order() -> None:
    """The order in which the author declares the moves is part of a lifecycle."""
    first = gives(Move, "go", State.A, State.B)
    middle = gives(Move, "on", State.B, State.C)
    last = gives(Move, "back", State.C, State.A)

    def life(*moves: Move) -> Lifecycle:
        return gives(
            Lifecycle, the().MULTI, the().Multi.first, start=State.A, moves=moves
        )

    orders = tuple(permutations((first, middle, last)))
    told_apart(*((life(*order), life(*order)) for order in orders))


def short_name() -> None:
    """An enumeration inside a class is called by its own name."""

    class Outer:
        class Inner(Enum):
            A = "a"
            B = "b"

    def declare_nested() -> type[Record]:
        class Nested(Record):
            state: Declared[Outer.Inner] = field(
                ChoiceField(choices=Outer.Inner), default=Outer.Inner.A
            )

        return Nested

    Nested = gives(declare_nested)  # noqa: N806 - a class

    doctype = gives(define, "sample.nested", 1, Nested).doctype
    good = (gives(Move, "go", Outer.Inner.A, Outer.Inner.B),)
    bad = (*good, gives(Move, "on", Outer.Inner.A, State.B))
    words = refusal("on", "must go from a state to a state of Inner")
    make = partial(Lifecycle, doctype, Nested.state, start=Outer.Inner.A)
    again(words, partial(make, moves=bad), partial(make, moves=good))


def of_state(start: Enum, key: str = "sample.state") -> tuple[object, object]:
    """A kind whose state is a choice of the enumeration of this start."""
    choices = type(start)

    def declare_stated() -> type[Record]:
        class Stated(Record):
            state: Declared[choices] = field(
                ChoiceField(choices=choices), default=start
            )

        return Stated

    Stated = gives(declare_stated)  # noqa: N806 - a class

    return gives(define, key, 1, Stated).doctype, Stated.state


def name_of(choice: Enum) -> str:
    """The first name that the enumeration has for this very choice."""
    members = type(choice).__members__.items()
    return next(name for name, one in members if one is choice)


def is_state(value: object, start: Enum) -> bool:
    """Whether this is a choice of the enumeration of the start, the very object."""
    return any(value is one for one in type(start).__members__.values())


def moves_for(choices: tuple) -> dict:
    """The list's moves over these choices: (code, place before) to place after."""
    table = {}
    for code, before, after in lets_in.MOVES:
        table.setdefault((code, before % len(choices)), after % len(choices))
    return table


def moves_of(choices: tuple, table: dict) -> tuple:
    return tuple(
        gives(Move, code, choices[before], choices[after])
        for (code, before), after in table.items()
    )


def asked_after(life: Lifecycle, choices: tuple, table: dict, code: object) -> int:
    """Ask one code of every choice and value: own choices move, others are unknown."""
    codes = {one for one, _before in table}
    others = [one for group in gives(lets_in.states).values() for one in group]
    nows = [*choices, *others, *lets_in.VALUES.values()]
    for now in nows:
        answer = gives(life.after, code, now)
        place = next((at for at, one in enumerate(choices) if one is now), None)
        if not is_state(now, choices[0]):
            fault = UnknownState
        elif type(code) is not str or code not in codes:
            fault = UnknownMove
        elif (code, place) not in table:
            fault = NotFromHere
        else:
            assert type(answer) is Accepted, (code, now)
            assert answer.value is choices[table[code, place]], (code, now)
            continue
        assert type(answer) is Rejected, (code, now)
        assert [type(error) for error in answer.errors] == [fault], (code, now)
    return len(nows)


def crossed_states() -> None:
    """Every group of states of the list, each of its choices as the start."""
    groups = gives(lets_in.states)
    lives = []
    for group, choices in groups.items():
        table = moves_for(choices)
        for start in choices:
            doctype, state = of_state(start)
            moves = moves_of(choices, table)
            life = life_of(moves, doctype, state, start, "state")
            codes = [*{one for one, _before in table}, "none", "GO", None, ""]
            asked = sum(asked_after(life, choices, table, code) for code in codes)
            assert asked > len(codes) * len(lets_in.VALUES), group
            texts = [
                f"Move({code}: {name_of(choices[before])} -> "
                f"{name_of(choices[after])}, needs ())"
                for (code, before), after in table.items()
            ]
            whole = ", ".join(texts) + ("," if len(texts) == 1 else "")
            got = gives(repr, life)
            assert got == f"Lifecycle(sample.state.state: ({whole}))"
            twin = gives(
                Lifecycle, doctype, state, start=start, moves=moves_of(choices, table)
            )
            same = gives(operator.eq, life, twin)
            assert same is True, group
            got_2 = gives(hash, life)
            got_3 = gives(hash, twin)
            assert got_2 == got_3, group
            lives.append(life)
    assert len(lives) == sum(map(len, groups.values()))
    told_apart(*((one, one) for one in lives))


def crossed_wrong_states() -> None:
    """What is not a choice of the field: as start, as either end, and twice left."""
    groups = gives(lets_in.states)
    every = [one for group in groups.values() for one in group]
    values = [*every, *lets_in.VALUES.values()]
    asked = 0
    for choices in groups.values():
        start, table = choices[0], moves_for(choices)
        doctype, state = of_state(start)
        make = partial(Lifecycle, doctype, state, start=start)
        moves = moves_of(choices, table)
        good = partial(make, moves=moves)
        kind = type(start).__name__
        no_start = refusal(
            "sample.state", "must have its start as the default of state"
        )
        no_end = refusal("on", f"must go from a state to a state of {kind}")
        for other in values:
            if other is start:
                continue
            bad = partial(Lifecycle, doctype, state, start=other, moves=moves)
            heard = said(bad)
            assert heard == no_start, (kind, other)
            if not is_state(other, start):
                for ends in ((other, start), (start, other)):
                    move = gives(Move, "on", *ends)
                    heard_2 = said(make, moves=(*moves, move))
                    assert heard_2 == no_end, (kind, other)
            asked += 1
        for one in choices:
            twice = (gives(Move, "on", one, start), gives(Move, "on", one, one))
            ends = f"both to {name_of(start)} and to {name_of(one)}"
            if one is start:
                ends = f"again to {name_of(start)}"
            rule = f"must leave {name_of(one)} once in sample.state, not {ends}"
            for count in (2, 3):
                bad = partial(
                    make,
                    moves=(*moves, *gives(getitem, (*twice, *twice), slice(count))),
                )
                again(refusal("on", rule), bad, good)
    assert asked > len(groups) * len(lets_in.VALUES)


def crossed_values() -> None:
    """Every value of the list as a code, as the needs, as one need and as met."""
    states = tuple(State)
    good = gives(Move, "go", State.A, State.B, ("None",))
    life = gives(
        Lifecycle, the().MULTI, the().Multi.first, start=State.A, moves=(good,)
    )
    asked = 0
    for value in lets_in.VALUES.values():
        # "None" is the one text of the list that is a name.
        named = type(value) is str and value == "None"
        # What the rule names is K04's to show; which rule it is, is fixed here.
        heard = said(Move, value, *states[:2])
        assert heard == "made" if named else heard.endswith(f": {NAME_RULE}"), value
        heard_2 = said(Move, "go", *states[:2], (value,))
        assert heard_2 == "made" if named else heard_2.endswith(f": {NAME_RULE}"), value
        heard_3 = said(Move, "go", *states[:2], value)
        if type(value) is not tuple:
            assert heard_3 == refusal("go", "must have a tuple of needs"), value
        elif not value:
            assert heard_3 == "made", value
        else:
            assert heard_3.endswith(f": {NAME_RULE}"), value
        answer = gives(life.after, "go", State.A, value)
        assert type(answer) is Rejected, value
        assert [type(error) for error in answer.errors] == [Blocked]
        same = gives(eq, gives(getitem, answer.errors, 0).needs, ("None",))
        assert same
        no_state = refusal("sample.multi", "must have a choice of its own as its state")
        no_moves = refusal("sample.multi", "must have a tuple of moves")
        no_doctype = refusal("doctype", "must be a DocType")
        make = partial(Lifecycle, the().MULTI, the().Multi.first, start=State.A)
        for words, call in (
            (
                no_state,
                partial(Lifecycle, the().MULTI, value, start=State.A, moves=(good,)),
            ),
            (
                no_doctype,
                partial(
                    Lifecycle, value, the().Multi.first, start=State.A, moves=(good,)
                ),
            ),
            (no_moves, partial(make, moves=value)),
            (no_moves, partial(make, moves=(value,))),
            (no_doctype, partial(NoLifecycle, value)),
            (
                refusal("lifecycle", "must be a Lifecycle"),
                partial(Lifecycle.after, value, "go", State.A),
            ),
        ):
            heard_4 = said(call)
            assert heard_4 == words, value
        asked += 1
    assert asked == len(lets_in.VALUES)


def crossed_names() -> None:
    """Every name as a code, a need and a met need, none to three of each."""
    names = (*lets_in.FIELD_NAMES, *lets_in.ADDED_ONLY, *lets_in.LIKE_NAMES)
    asked = 0
    for name, other in product(names, names):
        # A code may be the name of its own need.
        needs = (name,) if name == other else (name, other)
        move = gives(Move, name, State.A, State.B, needs)
        life = gives(
            Lifecycle, the().MULTI, the().Multi.first, start=State.A, moves=(move,)
        )
        for count in range(len(needs) + 1):
            answer = gives(life.after, name, State.A, frozenset(needs[:count]))
            if count == len(needs):
                assert answer.value is State.B, needs
            else:
                same = gives(eq, gives(getitem, answer.errors, 0).needs, needs[count:])
                assert same, needs
        got = gives(life.after, other, State.A, frozenset(needs))
        assert got.__class__ is (Accepted if other == name else Rejected)
        asked += 1
    assert asked == len(names) ** 2
    three = names[:3]
    for count in lets_in.HOW_MANY:
        needs = three[:count]
        move = gives(Move, "go", State.A, State.B, needs)
        got_2 = gives(repr, move)
        assert got_2 == f"Move(go: A -> B, needs {needs!r})"
        moves = tuple(gives(Move, code, State.A, State.B) for code in needs)
        if count:
            life_of(moves)
        else:
            words = refusal("sample.multi", "must have a tuple of moves")
            heard = said(
                Lifecycle, the().MULTI, the().Multi.first, start=State.A, moves=()
            )
            assert heard == words
    for count in (2, 3, 4):
        words = refusal("a", "must be there once")
        heard_2 = said(Move, "go", State.A, State.B, ("a",) * count)
        assert heard_2 == words
    # More moves of one code than the list has states for.
    four = Enum("Four", ["P", "Q", "R", "S"])
    doctype, state = of_state(four.P)
    choices = tuple(four)
    table = {("go", at): (at + 1) % 4 for at in range(4)}
    life = gives(
        Lifecycle, doctype, state, start=four.P, moves=moves_of(choices, table)
    )
    asked_after(life, choices, table, "go")


@cache
def declared() -> SimpleNamespace:
    """What the tests of this file share: ask by ``the``."""

    choice_ = ChoiceField(choices=State)

    class Multi(Record):
        first: Declared[State] = field(choice_, default=State.A)
        middle: Declared[State] = field(choice_, default=State.B)
        last: Declared[State] = field(choice_, default=State.C)
        open: Declared[State] = field(choice_)
        maybe: Declared[State | None] = field(Nullable(choice_), default=State.A)
        text: Declared[str] = field(TextField(max_length=9), default="a")
        # A name that begins like another one, with the same default.
        first2: Declared[State] = field(choice_, default=State.A)

    class Seeking(Record):
        """Two states whose names begin alike, the longer one first."""

        seeker: Declared[State] = field(choice_, default=State.B)
        seek: Declared[State] = field(choice_, default=State.A)
        Seek: Declared[State] = field(choice_, default=State.C)

    class Tag(Record):
        first: Declared[State] = field(choice_, default=State.A)

    class Renamed(Record):
        other: Declared[State] = field(choice_, default=State.A)

    class Unhashed(Record):
        state: Declared[Odd] = field(ChoiceField(choices=Odd), default=Odd.A)

    seeking_ = define("sample.seeking", 1, Seeking).doctype

    odd_ = define("sample.odd", 1, Unhashed).doctype

    multi_ = define("sample.multi", 1, Multi).doctype

    tag_ = define("other.multi", 1, Tag).doctype

    class Flagged(Record):
        state: Declared[Bits] = field(ChoiceField(choices=Bits), default=Bits.OFF)

    flagged_ = define("sample.flagged", 1, Flagged).doctype

    class Loosened(Record):
        state: Declared[Loose] = field(ChoiceField(choices=Loose), default=Loose.ONE)

    class Numbered(Record):
        state: Declared[Number] = field(ChoiceField(choices=Number), default=Number.ONE)

    class Worded(Record):
        state: Declared[Word] = field(ChoiceField(choices=Word), default=Word.ONE)

    numbered_ = define("sample.numbered", 1, Numbered).doctype

    worded_ = define("sample.worded", 1, Worded).doctype

    class Counted(Record):
        n: Declared[int] = field(IntegerField(), default=1)

    class Both(Record):
        state: Declared[State] = field(choice_, default=State.B)
        bare: Declared[State] = field(choice_)

    class Stated(Record):
        """A state under each name that a record's own field may have."""

        name: Declared[State] = field(choice_, default=State.A)
        id: Declared[State] = field(choice_, default=State.A)
        a_b: Declared[State] = field(choice_, default=State.A)
        a1: Declared[State] = field(choice_, default=State.A)

    return SimpleNamespace(
        CHOICE=choice_,
        Multi=Multi,
        Seeking=Seeking,
        Tag=Tag,
        Renamed=Renamed,
        Unhashed=Unhashed,
        SEEKING=seeking_,
        ODD=odd_,
        MULTI=multi_,
        TAG=tag_,
        Flagged=Flagged,
        FLAGGED=flagged_,
        Loosened=Loosened,
        Numbered=Numbered,
        Worded=Worded,
        NUMBERED=numbered_,
        WORDED=worded_,
        Counted=Counted,
        Both=Both,
        Stated=Stated,
    )


def the() -> SimpleNamespace:
    return gives(declared)


def crossed_forms() -> None:
    """Every DocType beside another of its key, field names, keys and kinds."""
    move = (gives(Move, "go", State.A, State.B),)
    record = the().Stated

    def forms() -> dict:
        schemas = {
            name: gives(lets_in.extended, record, source, added, default=default)
            for name, source, added, default in (
                ("extended", "hr", "notes", 1),
                ("extended otherwise", "hr", "x", 1),
                ("other source", "custom", "notes", 1),
                ("other default", "hr", "notes", 2),
            )
        }
        found = {
            name: gives(define, "sample.stated", 1, record, schema=one).doctype
            for name, one in schemas.items()
        }
        for revision in (1, 2, 9, 10):
            found[revision] = gives(define, "sample.stated", revision, record).doctype
        return found

    first, second = forms(), forms()
    owned = [name for name in lets_in.FIELD_NAMES if name != "class"]
    assert len(owned) == 4
    for name in owned:
        pairs = [
            tuple(
                life_of(move, kinds[form], getattr(record, name), State.A, name)
                for kinds in (first, second)
            )
            for form in first
        ]
        told_apart(*pairs)
    listed = gives(lets_in.doctypes)
    assert len(listed) > 9
    told_apart(
        *(
            (gives(NoLifecycle, one), gives(NoLifecycle, two))
            for one, two in zip(
                listed.values(), gives(lets_in.doctypes).values(), strict=True
            )
        )
    )
    words = refusal("sample.node", "must have a choice of its own as its state")
    for doctype in listed.values():
        bad = partial(
            Lifecycle, doctype, lets_in.node().name, start=State.A, moves=move
        )
        heard = said(bad)
        assert heard == words
    keys = (*lets_in.KEYS, *lets_in.LIKE_KEYS)
    pairs = []
    for key in keys:
        doctype, state = of_state(State.A, key)
        lives = [
            gives(Lifecycle, doctype, state, start=State.A, moves=move)
            for _ in range(2)
        ]
        shown = "Move(go: A -> B, needs ())"
        got = gives(repr, lives[0])
        assert got == f"Lifecycle({key}.state: ({shown},))"
        pairs.append(tuple(lives))
    assert len(pairs) == len(keys)
    told_apart(*pairs)


def crossed_kinds() -> None:
    """A field of every other kind of the list is no state."""
    move = (gives(Move, "go", State.A, State.B),)
    kinds = [make() for make, _taken, _no in lets_in.KINDS.values()]
    allowed = gives(lets_in.allowed_kinds)
    kinds += [gives(one.build, {}, null=False).value for one in allowed]
    kinds += list(gives(lets_in.links).values())
    words = refusal("sample.node", "must have a choice of its own as its state")
    for kind in kinds:
        own = gives(Schema, "Added", (gives(Member, "v", kind),))
        wide = gives(gives(schema_of, lets_in.node()).extended, "hr", own)
        doctype = gives(define, "sample.node", 1, lets_in.node(), schema=wide).doctype
        bad = partial(Lifecycle, doctype, kind, start=State.A, moves=move)
        heard = said(bad)
        assert heard == words, kind
    assert len(kinds) == len(lets_in.KINDS) + len(allowed) + 3


def other_classes() -> None:
    """Where the exact class is asked for, a class of the same name is another."""
    move = gives(Move, "go", State.A, State.B, ("z",))
    make = partial(Lifecycle, the().MULTI, the().Multi.first, start=State.A)
    life = gives(make, moves=(move,))
    got = gives(repr, gives(Move, "go", namesake(State), State.B))
    assert got.startswith("Move(go: State -> B")
    for one, other in ((move, Move), (life, Lifecycle)):
        same = gives(operator.eq, one, namesake(other))
        assert same is False
        same_2 = gives(operator.ne, one, namesake(other))
        assert same_2 is True
    words = refusal("str", NAME_RULE)
    heard = said(Move, namesake(str), State.A, State.B)
    assert heard == words
    heard_2 = said(Move, "go", State.A, State.B, (namesake(str),))
    assert heard_2 == words
    words = refusal("go", "must have a tuple of needs")
    heard_3 = said(Move, "go", State.A, State.B, namesake(tuple))
    assert heard_3 == words
    words = refusal("sample.multi", "must have a tuple of moves")
    for moves in (namesake(tuple), (namesake(Move),), (move, namesake(Move))):
        heard_4 = said(make, moves=moves)
        assert heard_4 == words
    none = refusal("doctype", "must be a DocType")
    doctype = namesake(type(the().MULTI))
    call = partial(Lifecycle, doctype, the().Multi.first, start=State.A, moves=(move,))
    heard_5 = said(call)
    assert heard_5 == none
    heard_6 = said(NoLifecycle, doctype)
    assert heard_6 == none
    words = refusal("sample.multi", "must have a choice of its own as its state")
    call = partial(
        Lifecycle, the().MULTI, namesake(type(the().Multi.first)), start=State.A
    )
    heard_7 = said(call, moves=(move,))
    assert heard_7 == words
    words = refusal("sample.multi", "must have its start as the default of first")
    call = partial(Lifecycle, the().MULTI, the().Multi.first, start=namesake(State))
    heard_8 = said(call, moves=(move,))
    assert heard_8 == words
    words = refusal("go", "must go from a state to a state of State")
    for ends in ((namesake(State), State.B), (State.A, namesake(State))):
        heard_9 = said(make, moves=(gives(Move, "go", *ends),))
        assert heard_9 == words
    words = refusal("lifecycle", "must be a Lifecycle")
    heard_10 = said(Lifecycle.after, namesake(Lifecycle), "go", State.A)
    assert heard_10 == words
    met = frozenset(("z",))
    for code, now, said_met, fault in (
        ("go", namesake(State), met, UnknownState),
        (namesake(str), State.A, met, UnknownMove),
        ("go", State.A, namesake(frozenset), Blocked),
        ("go", State.A, frozenset((namesake(str),)), Blocked),
    ):
        answer = gives(life.after, code, now, said_met)
        assert type(answer) is Rejected, fault
        assert [type(error) for error in answer.errors] == [fault]


def parts() -> None:
    """Exactly one part different, for every part of each class, made apart."""
    later = gives(define, "sample.multi", 2, the().Multi).doctype
    faults = (UnknownState, UnknownMove, NotFromHere)
    told_apart(*((gives(fault), gives(fault)) for fault in faults))
    needs = ((), ("point",), ("points",), ("point", "points"), ("points", "point"))
    told_apart(*((gives(Blocked, one), gives(Blocked, one)) for one in needs))
    moves = (
        ("seek", State.A, State.B, ("point",)),
        ("seeker", State.A, State.B, ("point",)),
        ("seek", State.C, State.B, ("point",)),
        ("seek", State.A, State.C, ("point",)),
        ("seek", State.A, State.B, ("points",)),
        ("SEEK", State.A, State.B, ("point",)),
        ("seek", State.A, State.B, ("POINT",)),
        # The same needs in another order are another move.
        ("seek", State.A, State.B, ("has_items", "has_access")),
        ("seek", State.A, State.B, ("has_access", "has_items")),
    )
    told_apart(*((gives(Move, *one), gives(Move, *one)) for one in moves))

    def life(doctype: object, state: object, code: str) -> Lifecycle:
        move = gives(Move, code, State.A, State.B)
        return gives(Lifecycle, doctype, state, start=State.A, moves=(move,))

    lives = (
        (the().MULTI, the().Multi.first, "seek"),
        (later, the().Multi.first, "seek"),
        (the().MULTI, the().Multi.first2, "seek"),
        (the().MULTI, the().Multi.first, "seeker"),
    )
    told_apart(*((life(*one), life(*one)) for one in lives))
    kinds = (the().MULTI, later, the().TAG)
    told_apart(*((gives(NoLifecycle, one), gives(NoLifecycle, one)) for one in kinds))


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
        same = gives(operator.eq, move, twin)
        assert same is (one == two), (one, two)
        same_2 = gives(operator.eq, move, other)
        assert same_2 is (one == two), (one, two)
    other = gives(Move, "last", State.C, State.C)
    lives = [
        (moves[0], other),
        (moves[1], other),
        (moves[3], other),
        (moves[0], gives(Move, "last", State.C, State.A)),
    ]
    made = [
        gives(Lifecycle, the().MULTI, the().Multi.first, start=State.A, moves=both)
        for both in lives
    ]
    for (one, life), (two, both) in product(enumerate(made), enumerate(lives)):
        twin = gives(
            Lifecycle, the().MULTI, the().Multi.first, start=State.A, moves=both
        )
        same_3 = gives(operator.eq, life, twin)
        assert same_3 is (one == two), (one, two)
        if one == two:
            got = gives(hash, life)
            got_2 = gives(hash, twin)
            assert got == got_2, one


def showing() -> None:
    """``repr`` of a move and of a lifecycle, with all needs, written out by hand."""
    moves = (
        move_of("go", State.A, State.B, ("z", "a", "m")),
        move_of("on", State.B, State.C),
        move_of("back", State.C, State.C, ("m", "z")),
    )
    texts = (
        "Move(go: A -> B, needs ('z', 'a', 'm'))",
        "Move(on: B -> C, needs ())",
        "Move(back: C -> C, needs ('m', 'z'))",
    )
    for move, text in zip(moves, texts, strict=True):
        got = gives(repr, move)
        assert got == text, text
    whole = f"Lifecycle(sample.multi.first: ({texts[0]}, {texts[1]}, {texts[2]}))"
    got_2 = gives(repr, life_of(moves))
    assert got_2 == whole


def test_the_world_of_lifecycles() -> None:
    own_names()
    one_move()
    side_by_side()
    three_of_one_code()
    keeping()
    moves_refused()
    making_moves()
    comparing()
    showing()
    alike()
    odd_states()
    two_wrong()
    equal_values()
    equal_members()
    names_first()
    flags()
    namesakes()
    only_equal()
    own_and_added()
    made_apart()
    claiming()
    needs_apart()
    move_order()
    short_name()
    other_classes()
    crossed_states()
    crossed_wrong_states()
    crossed_values()
    crossed_names()
    crossed_forms()
    crossed_kinds()
    parts()
