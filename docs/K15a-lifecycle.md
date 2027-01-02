# K15a Lifecycle

Which states a record may have, and which moves there are between them. It says what
may follow; it changes nothing itself.

    class State(Enum):
        NEW = "new"
        READY = "ready"

    class Node(Record):
        state: Declared[State] = field(ChoiceField(choices=State), default=State.NEW)

    LIFE = Lifecycle(NODE, Node.state, start=State.NEW, moves=(
        Move("ready", State.NEW, State.READY, needs=("has_items",)),
        Move("correct", State.READY, State.NEW),
    ))

    LIFE.after("ready", State.NEW)                              # Rejected((Blocked(("has_items",)),))
    LIFE.after("ready", State.NEW, frozenset({"has_items"}))    # Accepted(State.READY)

    PLAIN = NoLifecycle(TAG)                                    # said by its author

## Signatures

`src/dotmac_core/lifecycle.py`

    class Move[B: Enum, A: Enum]:        # final, frozen, slots
        code: str
        before: B
        after: A
        needs: tuple[str, ...] = ()      # what must be so before it may happen

    class Lifecycle[E: Enum]:            # final, frozen, slots
        doctype: AnyDocType
        state: str                       # the name of the field
        start: E
        moves: tuple[Move[E, E], ...]
        def __init__(self, doctype: AnyDocType, state: Declared[E], *,
                     start: E, moves: tuple[Move[E, E], ...]) -> None: ...
        def after(self, code: object, now: object, met: frozenset[str] = frozenset(),
                  ) -> Accepted[E] | Rejected[MoveFault]: ...

    class NoLifecycle:                   # final, frozen, slots
        doctype: AnyDocType

    type Life = Lifecycle[Enum] | NoLifecycle
    type MoveFault = UnknownState | UnknownMove | NotFromHere | Blocked
    # Blocked has needs: tuple[str, ...]; the other three hold nothing

| Rule | Otherwise `DefinitionError` |
|---|---|
| the first is a `DocType` | `doctype: must be a DocType` |
| the state is a field of the record itself: a `ChoiceField`, not null | `sample.node: must have a choice of its own as its state` |
| the start is the default of that field | `sample.node: must have its start as the default of state` |
| there is a move; without any, say `NoLifecycle` | `sample.node: must have a tuple of moves` |
| a move goes between two states of this choice | `ready: must go from a state to a state of State` |
| from one state, a code leads to one state | `ready: must leave NEW once in sample.node, not both to READY and to NEW`, or `not again to READY` |
| a code, and each need, is a name (K04); a need is there once | `a b: must be ASCII letters, digits and _, starting with a letter`; `has_items: must be there once` |

- A move's code is judged as a name, then every need, and only then are needs counted: a
  wrong name is told before a need that is there twice.
- A state's enumeration is called by its own short name, also one declared inside a class.
- **A code that leaves one state twice:** the `setting` is the move's code. The text names
  the DocType, the state that is left, and the state that each of the first two such moves
  leads to, in the order of the moves. A third isn't named. A state is named by its
  member's name (`NEW`), not its value. The order is promised; the wording isn't.

`after` looks in this order, and gives the first fault:

| | |
|---|---|
| `now` isn't one of the states | `UnknownState()` |
| no move has this code | `UnknownMove()` |
| it has, but not from this state | `NotFromHere()` |
| something it needs isn't in `met` | `Blocked(needs)`, all that is missing, in the order in which the move says its needs |

- **What isn't said to be met, isn't met.** The lifecycle knows only names of needs. Who
  makes the move finds out whether they are so, and forgetting one blocks the move.
  A name in `met` that no move knows does nothing.
- Nothing is asked of a kind, and nothing is read. The state is known by
  `type(member.field) is ChoiceField`, its start by `member.default is start`.
- Two lifecycles are equal when DocType, field and moves are, the moves in the order in
  which they're declared: the order is something the author says.
- Nothing compares a lifecycle with a registry or with another one: two for one DocType,
  one about an older revision and a forgotten one aren't noticed here. With the same state
  field, start and moves, lifecycles on plain and extended DocTypes give the same answers
  but compare unequal.
- `repr` shows key, state and moves, no schema: that would show the defaults.
- One code may start from several states, and a move may end where it began.
- A state that nothing reaches, or without a way out, isn't reported: it may be meant.
- The state is an ordinary field with a type. The default makes every new record begin
  at the start, and `Value.given` (K04) shows when somebody said a state himself.

## For the type checkers

Tried with both, strict, on K06b as built (`c295b2e`), also with the DocType and the moves made
inside the call: `Node.state` fixes the enumeration, so a start or a move of another
one is refused. **A move names the type of both ends apart.** With one
`Move[E]`, Pyright took `Move("ready", State.NEW, Other.READY)` in a lifecycle; as
`Move[State, Other]` both refuse it there, in either direction, made before or in the call.
Alone such a move is right, since it knows no lifecycle yet. `now` is an `object`: it is judged, like a value of a field. With `E` there, a
`Lifecycle[State]` would not fit in `Life`, and an application couldn't hold several.

## Depends on

K06c, K06b (`check_doctype`), K06a (`AnyDocType`), K01.8, `shown` of `fields.py`. Shares no file with K07a or K08a.

## Outside

- Making the move, with a version, a reason and a reference to an earlier one (K15b).
- Refusing a state in what somebody sends: K14b and K14c, by `given`.
- **Rights:** `Move.code` is what a right is asked for and granted on (K13a).
- Time, waiting and messages. Nothing here starts by itself.

## Tests

`tests/units/test_lifecycle.py`, `tests/units/test_lifecycle_first_use.py`,
`tests/typing_lifecycle.py`, `tests/refused/lifecycle_wrong.py`

| Must succeed | |
|---|---|
| C1 | both moves of the example, there and back |
| C2 | two needs: none, one and both met; one name too many |
| C3 | one code from two states; two codes between the same states; a move to itself |
| C4 | `NoLifecycle`; several of both in one `tuple[Life, ...]` |
| C5 | a DocType with an extended schema; two lifecycles in one program |
| C5a | a kind that counts its calls: none by a lifecycle or by `after` |
| C5b | `repr` with another field whose default is `"secret"`: it isn't in it |
| C5c | two of equal DocTypes made apart are equal; of another revision they aren't |
| C6 | `assert_fixed` for all; a new record has the start, with `given` false |

| Must refuse | |
|---|---|
| R1 | state: text, `Nullable`, a field of another record or of an extension |
| R2 | no default, or another default than the start |
| R3 | no moves, a list of moves, something else among them |
| R4 | a code twice from one state, with another end, with the same end, and three times: the text names the DocType, the state that is left, and the state that each of the first two such moves leads to, in the order of the moves, and no third; the `setting` is the code |
| R5 | a start, and a move with one end or both, of another enumeration with equal values |
| R6 | a wrong code or need: `""`, `a b`, `_a`, `None`; a need twice; needs as a list |
| R7 | `after`: text `"new"`, `None`, a state of another enumeration; an unknown code, `None`; a move from elsewhere |
| R7a | a DocType, a state, a code and a need that can't be shown, or are a reference to something gone: `DefinitionError`; as `code` or `now` of `after`: `UnknownMove`, `UnknownState` |
| R8 | both type checkers: a start of another enumeration; a move with both ends, only its start, or only its end in another one, each made before and in the same call, first and last in the tuple, and where a `Life` is asked for; an optional state, the answer used without asking |

## Small world

`tests/units/test_world_lifecycle.py` (DEC-023, D-094). No expected answer is made with a class or function of the program.

- **Items:** three states; the needs none, `z`, `z a` and `z a m`, said in every
  combination, with and without a name that no move knows, and `met` left out.
- **Cases:** every pair of states, also the same one, with every number of needs: 36
  lifecycles and 7,344 questions. Two lifecycles with the same codes are asked in turn,
  4,536 questions. Three moves of one code in all 6 orders, 306 questions. Three choice
  fields with three defaults, and each other field, as the state; the same key for
  other records. A wrong move first, in the middle and last; a code twice from the start at
  each pair of places, and twice from each state to each end. ``repr`` of moves and a
  lifecycle with all needs, written out in the test.
- **Order:** `Blocked` is compared as it is, in the order in which the move says its needs.
- **Since the third review:** every refusal twice running and again after a good call,
  every answer of `after` twice running; codes, needs and names of state fields that
  begin alike; states that can't be hashed; equality, hash and a set with exactly one
  part different.
- **In case and at the end:** keys, names and needs that differ only in case, or end alike,
  stand beside the others (DEC-024).
- **Outside:** a class built on `Lifecycle`.

## Accepted when

The row K15a of [the queue](kernel-plan/WORK.md) holds, the tests failed first, Gate B of
[DELIVERY.md](kernel-plan/DELIVERY.md) passes, and an independent review agrees.
