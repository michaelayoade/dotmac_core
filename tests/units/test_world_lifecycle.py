"""The small world of K15a: moves with needs met and unmet (DEC-023)."""

import operator
from dataclasses import dataclass
from enum import Enum, Flag, IntEnum, StrEnum
from functools import partial
from itertools import combinations, permutations, product
from operator import or_
from weakref import proxy

from fixed import again, anew, gives, said, told_apart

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


CHOICE = ChoiceField(choices=State)


class Multi(Record):
    first: Declared[State] = field(CHOICE, default=State.A)
    middle: Declared[State] = field(CHOICE, default=State.B)
    last: Declared[State] = field(CHOICE, default=State.C)
    open: Declared[State] = field(CHOICE)
    maybe: Declared[State | None] = field(Nullable(CHOICE), default=State.A)
    text: Declared[str] = field(TextField(max_length=9), default="a")
    # A name that begins like another one, with the same default.
    first2: Declared[State] = field(CHOICE, default=State.A)


class Seeking(Record):
    """Two states whose names begin alike, the longer one first."""

    seeker: Declared[State] = field(CHOICE, default=State.B)
    seek: Declared[State] = field(CHOICE, default=State.A)
    Seek: Declared[State] = field(CHOICE, default=State.C)


class Tag(Record):
    first: Declared[State] = field(CHOICE, default=State.A)


class Renamed(Record):
    other: Declared[State] = field(CHOICE, default=State.A)


class Odd(Enum):
    """States that can't be hashed."""

    A = "a"
    B = "b"

    def __eq__(self, other: object) -> bool:
        return self is other

    __hash__ = None


class Unhashed(Record):
    state: Declared[Odd] = field(ChoiceField(choices=Odd), default=Odd.A)


SEEKING = define("sample.seeking", 1, Seeking).doctype
ODD = define("sample.odd", 1, Unhashed).doctype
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


def move_of(code: str, before: State, after: State, needs: tuple = ()) -> Move:
    """Make a move and look at what it kept."""
    move = gives(Move, code, before, after, needs)
    assert type(move) is Move
    assert (type(move.code), move.code) == (str, code)
    assert move.before is before
    assert move.after is after
    assert (type(move.needs), move.needs) == (tuple, needs)
    return move


def life_of(
    moves: tuple,
    doctype: object = MULTI,
    state: object = Multi.first,
    start: State = State.A,
    name: str = "first",
) -> Lifecycle:
    """Make a lifecycle and look at what it kept."""
    life = gives(Lifecycle, doctype, state, start=start, moves=moves)
    assert type(life) is Lifecycle
    assert life.doctype is doctype
    assert (type(life.state), life.state) == (str, name)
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
        for life, table in (*lives, lives[0]):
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
    declared = (Multi.first, Multi.middle, Multi.last, Multi.open, Multi.maybe)
    names = ("first", "middle", "last", "open", "maybe", "text", "first2")
    fields["first2"] = State.A
    good = partial(Lifecycle, MULTI, Multi.first, start=State.A, moves=moves)
    for name, state, start in (
        (name, state, start)
        for name, state in zip(
            names, (*declared, Multi.text, Multi.first2), strict=True
        )
        for start in (*STATES, Other.A, None, [], {})
    ):
        if name in ("maybe", "text"):
            words = "must have a choice of its own as its state"
        elif name not in fields or fields[name] is not start:
            words = f"must have its start as the default of {name}"
        else:
            life_of(moves, MULTI, state, start, name)
            continue
        bad = partial(Lifecycle, MULTI, state, start=start, moves=moves)
        again(refusal("sample.multi", words), bad, good)
    extended()
    wrong = refusal("sample.multi", "must have a choice of its own as its state")
    for state in (Tag.first, "first", None, [], {}):
        bad = partial(Lifecycle, MULTI, state, start=State.A, moves=moves)
        again(wrong, bad, good)
    life_of(moves, TAG, Tag.first)
    # The same key for another record, after the first one's lifecycles.
    twin = gives(define, "sample.multi", 2, Tag).doctype
    life_of(moves, twin, Tag.first)
    renamed = gives(define, "sample.multi", 3, Renamed).doctype
    life_of(moves, renamed, Renamed.other, name="other")
    life_of(moves, MULTI, Multi.middle, State.B, "middle")
    for doctype in (MULTI, TAG, MULTI):
        plain = gives(NoLifecycle, doctype)
        assert type(plain) is NoLifecycle
        assert plain.doctype is doctype
    none = refusal("doctype", "must be a DocType")
    for bad in (None, Multi, "sample.multi", [], {}):
        again(none, partial(NoLifecycle, bad), partial(NoLifecycle, MULTI))
        wrong_one = partial(Lifecycle, bad, Multi.first, start=State.A, moves=moves)
        again(none, wrong_one, good)
    words = refusal("lifecycle", "must be a Lifecycle")
    life = gives(good)
    for bad in (gives(NoLifecycle, MULTI), None, []):
        wrong_one = partial(Lifecycle.after, bad, "go", State.A)
        again(words, wrong_one, partial(life.after, "go", State.A))


def extended() -> None:
    """A DocType with an extended schema keeps its own state."""
    part = gives(Schema, "Added", (gives(Member, "state", CHOICE, default=State.A),))
    wide = gives(schema_of(Multi).extended, "hr", part)
    doctype = gives(define, "sample.multi", 1, Multi, schema=wide).doctype
    life_of((move_of("go", State.A, State.B),), doctype)
    moves = (move_of("go", State.A, State.B),)

    def life(name: str) -> object:
        more = (
            gives(Member, "state", CHOICE, default=State.A),
            gives(Member, name, CHOICE, default=State.A),
        )
        schema = gives(schema_of(Multi).extended, "hr", gives(Schema, "Added", more))
        made = gives(define, "sample.multi", 1, Multi, schema=schema).doctype
        return gives(Lifecycle, made, Multi.first, start=State.A, moves=moves)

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
    fine = partial(Lifecycle, MULTI, Multi.first, start=State.A, moves=good)
    none = refusal("sample.multi", "must have a tuple of moves")
    bad += [(None, none), ("x", none), ([], none), ({}, none)]
    for (move, words), at in product(bad, range(3)):
        moves = (*good[:at], move, *good[at + 1 :])
        bad_one = partial(Lifecycle, MULTI, Multi.first, start=State.A, moves=moves)
        again(words, bad_one, fine)
    for moves in ((), list(good), None, good[0]):
        bad_one = partial(Lifecycle, MULTI, Multi.first, start=State.A, moves=moves)
        again(none, bad_one, fine)
    for (one, two), after in product(combinations(range(3), 2), STATES):
        moves = list(good)
        moves[one] = gives(Move, "go", State.A, State.B)
        moves[two] = gives(Move, "go", State.A, after)
        words = refusal("go", "must leave A once")
        bad_one = partial(
            Lifecycle, MULTI, Multi.first, start=State.A, moves=tuple(moves)
        )
        again(words, bad_one, fine)
    for before, after in product(STATES, STATES):
        twice = (move_of("go", before, State.A), move_of("go", before, after))
        words = refusal("go", f"must leave {before.name} once")
        for at in range(len(good)):
            moves = (*good[1:][:at], twice[0], *good[1:][at:], twice[1])
            bad_one = partial(Lifecycle, MULTI, Multi.first, start=State.A, moves=moves)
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
        (Seeking.seek, "seek", State.A),
        (Seeking.seeker, "seeker", State.B),
        (Seeking.Seek, "Seek", State.C),
    )
    for state, name, start in (*cases, *cases[::-1]):
        life_of(moves, SEEKING, state, start, name)


class Gone:
    pass


def odd_states() -> None:
    """States that can't be hashed, asked and refused like any other."""
    moves = (
        gives(Move, "go", Odd.A, Odd.B, ("z",)),
        gives(Move, "back", Odd.B, Odd.A),
    )
    good = partial(Lifecycle, ODD, Unhashed.state, start=Odd.A, moves=moves)
    life = gives(good)
    for _ in range(2):
        answer = gives(life.after, "back", Odd.A)
        assert [type(error) for error in answer.errors] == [NotFromHere]
        for one in moves:
            twin = gives(Move, one.code, one.before, one.after, one.needs)
            told_apart((one, twin))
        again_ = gives(good)
        assert gives(operator.eq, life, again_) is True
        assert gives(hash, life) == gives(hash, again_)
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
        return gives(Lifecycle, ODD, Unhashed.state, start=Odd.A, moves=(one,))

    told_apart(*((odd(after), odd(after)) for after in (Odd.B, Odd.A)))
    words = refusal("sample.odd", "must have its start as the default of state")
    bad = partial(Lifecycle, ODD, Unhashed.state, start=Odd.B, moves=moves)
    again(words, bad, good)
    twice = (*moves, gives(Move, "go", Odd.A, Odd.A))
    bad = partial(Lifecycle, ODD, Unhashed.state, start=Odd.A, moves=twice)
    again(refusal("go", "must leave A once"), bad, good)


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
            made = partial(Lifecycle, MULTI, Multi.first, start=State.A)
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


class Flagged(Record):
    state: Declared[Bits] = field(ChoiceField(choices=Bits), default=Bits.OFF)


FLAGGED = define("sample.flagged", 1, Flagged).doctype


def flags() -> None:
    """What ``__members__`` holds is a state, and nothing else."""
    moves = (
        gives(Move, "go", Bits.OFF, Bits.BOTH),
        gives(Move, "go", Bits.BOTH, Bits.AGAIN),
        gives(Move, "go", Bits.AGAIN, Bits.OFF),
    )
    good = partial(Lifecycle, FLAGGED, Flagged.state, start=Bits.OFF, moves=moves)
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
        call = partial(Lifecycle, FLAGGED, Flagged.state, start=Bits.OFF, moves=bad)
        again(words, call, good)
    twice = (*moves, gives(Move, "go", Bits.ONE, Bits.TWO))
    call = partial(Lifecycle, FLAGGED, Flagged.state, start=Bits.OFF, moves=twice)
    again(refusal("go", "must leave ONE once"), call, good)


def two_wrong() -> None:
    """Two parts wrong at once end in the words of one of them, and nothing else."""
    good = (gives(Move, "go", State.A, State.B),)
    moves_of = (None, (), [], (None,), (gives(Move, "go", Other.A, State.B),))
    states = (None, [], Tag.first, Multi.text)
    starts = (State.B, Other.A, None, [])
    none = refusal("doctype", "must be a DocType")
    for bad in (None, "sample.multi", [], Multi):
        for state, start, moves in product(
            (Multi.first, *states), (State.A, *starts), (good, *moves_of)
        ):
            call = partial(Lifecycle, bad, state, start=start, moves=moves)
            assert said(call) == none, (bad, start, moves)
    wrong_state = refusal("sample.multi", "must have a choice of its own as its state")
    wrong_start = refusal("sample.multi", "must have its start as the default of first")
    wrong_moves = refusal("sample.multi", "must have a tuple of moves")
    wrong_ends = refusal("go", "must go from a state to a state of State")
    for state, start, moves in product(
        (Multi.first, *states), (State.A, *starts), (good, *moves_of)
    ):
        allowed = []
        if state is not Multi.first:
            allowed.append(wrong_state)
        if start is not State.A:
            allowed.append(wrong_start)
        if moves is not good:
            foreign = type(moves) is tuple and moves and type(moves[0]) is Move
            allowed.append(wrong_ends if foreign else wrong_moves)
        call = partial(Lifecycle, MULTI, state, start=start, moves=moves)
        assert said(call) in (allowed or ["made"]), (state, start, moves)
    for code, shown in (("", ""), (None, "None"), ([], "list"), ("a b", "a b")):
        for needs in (None, [], ("_a",), ("z", "z"), ([],)):
            allowed = (
                refusal(shown, NAME_RULE),
                refusal(shown, "must have a tuple of needs"),
                refusal("_a", NAME_RULE),
                refusal("list", NAME_RULE),
                refusal("z", "must be there once"),
            )
            call = partial(Move, code, State.A, State.B, needs)
            assert said(call) in allowed, (code, needs)
    words = refusal("lifecycle", "must be a Lifecycle")
    for code, now in (("", None), ([], []), (None, Other.A)):
        assert said(partial(Lifecycle.after, None, code, now)) == words, (code, now)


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


class Loosened(Record):
    state: Declared[Loose] = field(ChoiceField(choices=Loose), default=Loose.ONE)


class Numbered(Record):
    state: Declared[Number] = field(ChoiceField(choices=Number), default=Number.ONE)


class Worded(Record):
    state: Declared[Word] = field(ChoiceField(choices=Word), default=Word.ONE)


NUMBERED = define("sample.numbered", 1, Numbered).doctype
WORDED = define("sample.worded", 1, Worded).doctype


def equal_values() -> None:
    """A state is one of the choices, not what is only equal to one."""
    cases = (
        (NUMBERED, Numbered.state, Number, Stranger, "Number"),
        (WORDED, Worded.state, Word, Foreigner, "Word"),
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
            words = refusal(doctype.key, "must have its start as the default of state")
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
                    mixed = (*moves[:at], move, *moves[at:])
                    bad = partial(Lifecycle, doctype, state, start=one, moves=mixed)
                    again(words, bad, good)


def equal_members() -> None:
    """Each state has its own move, also where the choice calls them equal."""
    doctype = gives(define, "sample.loose", 1, Loosened).doctype
    one, two = Loose.ONE, Loose.TWO
    moves = (gives(Move, "go", one, two), gives(Move, "go", two, one))
    for order in (moves, moves[::-1]):
        life = gives(Lifecycle, doctype, Loosened.state, start=one, moves=order)
        for now, after in ((one, two), (two, one)):
            answer = gives(life.after, "go", now)
            assert type(answer) is Accepted, now.name
            assert answer.value is after, now.name


def namesakes() -> None:
    """A class that only has the name of the needed one is another class."""
    move = gives(Move, "go", State.A, State.B)
    life = gives(Lifecycle, MULTI, Multi.first, start=State.A, moves=(move,))
    held = {"code": "go", "before": State.A, "after": State.B, "needs": ()}
    other_move = type("Move", (), held)()
    held = {"doctype": MULTI, "state": "first", "start": State.A, "moves": (move,)}
    other_life = type("Lifecycle", (), held)()
    for one, other in ((move, other_move), (life, other_life)):
        assert gives(operator.eq, one, other) is False
        assert gives(operator.ne, one, other) is True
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
    good = partial(Lifecycle, MULTI, Multi.first, start=State.A, moves=(move,))
    words = refusal("sample.multi", "must have a tuple of moves")
    for moves in (tuples((move,)), (other_move,), (move, other_move)):
        bad = partial(Lifecycle, MULTI, Multi.first, start=State.A, moves=moves)
        again(words, bad, good)

    frozen = dataclass(frozen=True, slots=True, kw_only=True)
    look_alike = frozen(type("ChoiceField", (TextField,), {}))(max_length=3)

    class Looks(Record):
        state: Declared[str] = field(look_alike)

    looks = gives(define, "sample.looks", 1, Looks).doctype
    words = refusal("sample.looks", "must have a choice of its own as its state")
    bad = partial(Lifecycle, looks, Looks.state, start=State.A, moves=(move,))
    again(words, bad, good)
    needing = gives(Move, "go", State.A, State.B, ("z",))
    life = gives(Lifecycle, MULTI, Multi.first, start=State.A, moves=(needing,))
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
            assert answer.errors[0].needs == ("z",)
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
    good = partial(Lifecycle, MULTI, Multi.first, start=State.A, moves=good_moves)
    words = refusal("sample.multi", "must have a choice of its own as its state")
    bad = partial(Lifecycle, MULTI, Claims(), start=State.A, moves=good_moves)
    again(words, bad, good)
    life = gives(good)
    met = frozenset((anew("points"),))
    answer = gives(life.after, anew("advance"), State.A, met)
    assert type(answer) is Accepted, answer
    assert answer.value is State.B


class Counted(Record):
    n: Declared[int] = field(IntegerField(), default=1)


class Both(Record):
    state: Declared[State] = field(CHOICE, default=State.B)
    bare: Declared[State] = field(CHOICE)


def own_and_added() -> None:
    """Only a choice of the record's own is its state, whatever is added beside it."""
    moves = (gives(Move, "go", State.A, State.B),)
    added = gives(
        Schema,
        "Added",
        tuple(gives(Member, one, CHOICE, default=State.A) for one in ("n", "state")),
    )

    def kind(record: type) -> object:
        wide = gives(schema_of(record).extended, "extra", added)
        return gives(define, "sample.added", 1, record, schema=wide).doctype

    words = refusal("sample.added", "must have a choice of its own as its state")
    counted, both = kind(Counted), kind(Both)
    good = partial(Lifecycle, both, Both.state, start=State.B, moves=moves)
    life = gives(good)
    assert (type(life.state), life.state) == (str, "state")
    bad = partial(Lifecycle, counted, Counted.n, start=State.A, moves=moves)
    again(words, bad, good)
    words = refusal("sample.added", "must have its start as the default of state")
    again(words, partial(Lifecycle, both, Both.state, start=State.A, moves=moves), good)
    # A choice without a default has no start, whatever stands for none.
    words = refusal("sample.added", "must have its start as the default of bare")
    for start in (State.A, MISSING, None):
        bad = partial(Lifecycle, both, Both.bare, start=start, moves=moves)
        again(words, bad, good)


def made_apart() -> None:
    """Equal DocTypes made apart give equal lifecycles, with equal hashes."""
    moves = (gives(Move, "go", State.A, State.B),)

    def pair() -> tuple[object, object]:
        own = schema_of(Multi)
        fresh = gives(Schema, own.name, own.members)
        doctype = gives(define, "sample.multi", 1, Multi, schema=fresh).doctype
        life = gives(Lifecycle, doctype, Multi.first, start=State.A, moves=moves)
        return life, gives(NoLifecycle, doctype)

    for one, two in zip(pair(), pair(), strict=True):
        assert gives(operator.eq, one, two) is True
        assert gives(hash, one) == gives(hash, two)
        held = {one: 7}
        assert gives(held.get, two) == 7


def needs_apart() -> None:
    """Equal needs that were made apart give the same hash."""
    needs = [(anew("points"), anew("point")) for _ in range(2)]
    one, two = (gives(Move, "go", State.A, State.B, mine) for mine in needs)
    assert needs[0] is not needs[1]
    assert gives(operator.eq, one, two) is True
    assert gives(hash, one) == gives(hash, two)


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
        assert gives(repr, move) == f"Move(go: {text} -> B, needs ())", text
        move = gives(Move, "go", State.B, value)
        assert gives(repr, move) == f"Move(go: B -> {text}, needs ())", text


def move_order() -> None:
    """The order in which the author declares the moves is part of a lifecycle."""
    first = gives(Move, "go", State.A, State.B)
    middle = gives(Move, "on", State.B, State.C)
    last = gives(Move, "back", State.C, State.A)

    def life(*moves: Move) -> Lifecycle:
        return gives(Lifecycle, MULTI, Multi.first, start=State.A, moves=moves)

    orders = tuple(permutations((first, middle, last)))
    told_apart(*((life(*order), life(*order)) for order in orders))


def short_name() -> None:
    """An enumeration inside a class is called by its own name."""

    class Outer:
        class Inner(Enum):
            A = "a"
            B = "b"

    class Nested(Record):
        state: Declared[Outer.Inner] = field(
            ChoiceField(choices=Outer.Inner), default=Outer.Inner.A
        )

    doctype = gives(define, "sample.nested", 1, Nested).doctype
    good = (gives(Move, "go", Outer.Inner.A, Outer.Inner.B),)
    bad = (*good, gives(Move, "on", Outer.Inner.A, State.B))
    words = refusal("on", "must go from a state to a state of Inner")
    make = partial(Lifecycle, doctype, Nested.state, start=Outer.Inner.A)
    again(words, partial(make, moves=bad), partial(make, moves=good))


def parts() -> None:
    """Exactly one part different, for every part of each class, made apart."""
    later = gives(define, "sample.multi", 2, Multi).doctype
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
        (MULTI, Multi.first, "seek"),
        (later, Multi.first, "seek"),
        (MULTI, Multi.first2, "seek"),
        (MULTI, Multi.first, "seeker"),
    )
    told_apart(*((life(*one), life(*one)) for one in lives))
    kinds = (MULTI, later, TAG)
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
        assert gives(repr, move) == text, text
    whole = f"Lifecycle(sample.multi.first: ({texts[0]}, {texts[1]}, {texts[2]}))"
    assert gives(repr, life_of(moves)) == whole


def test_the_world_of_lifecycles() -> None:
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
    parts()
