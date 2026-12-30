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

    PLAIN = NoLifecycle(TAG)                                    # said, not forgotten

## Signatures

`src/dotmac_core/lifecycle.py`

    class Move[E: Enum]:                 # final, frozen, slots
        code: str
        before: E
        after: E
        needs: tuple[str, ...] = ()      # what must be so before it may happen

    class Lifecycle[E: Enum]:            # final, frozen, slots
        doctype: DocType[Record]
        state: str                       # the name of the field
        start: E
        moves: tuple[Move[E], ...]
        def __init__(self, doctype: DocType[Record], state: Declared[E], *,
                     start: E, moves: tuple[Move[E], ...]) -> None: ...
        def after(self, code: object, now: object, met: frozenset[str] = frozenset(),
                  ) -> Accepted[E] | Rejected[MoveFault]: ...

    class NoLifecycle:                   # final, frozen, slots
        doctype: DocType[Record]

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
| from one state, a code leads to one state | `ready: must leave NEW once` |
| a code, and each need, is a name (K04); a need is there once | K04's message; `has_items: must be there once` |

`after` looks in this order, and gives the first fault:

| | |
|---|---|
| `now` isn't one of the states | `UnknownState()` |
| no move has this code | `UnknownMove()` |
| it has, but not from this state | `NotFromHere()` |
| something it needs isn't in `met` | `Blocked(needs)`, all that is missing |

- **What isn't said to be met, isn't met.** The lifecycle knows only names of needs. Who
  makes the move finds out whether they are so, and forgetting one blocks the move.
  A name in `met` that no move knows does nothing.
- One code may start from several states, and a move may end where it began.
- The state is an ordinary field with a type. The default makes every new record begin
  at the start, and `Value.given` (K04) shows when somebody said a state himself.

## For the type checkers

Tried with both, strict: `Node.state` fixes the enumeration, so a start or a move of another
one is refused. A move alone between two enumerations passes, and is refused in the
lifecycle. `now` is an `object`: it is judged, like a value of a field. With `E` there, a
`Lifecycle[State]` would not fit in `Life`, and an application couldn't hold several.

## Depends on

K06c, K06b (`check_doctype`), K01.8. Shares no file with K07a or K08a.

## Outside

- Making the move, with a version, a reason and a reference to an earlier one (K15b).
- Refusing a state in what somebody sends: K14b and K14c, by `given`.
- **Rights:** `Move.code` is what a right is asked for and granted on (K13a).
- Time, waiting and messages. Nothing here starts by itself.

## Tests

`tests/units/test_lifecycle.py`, `tests/typing_lifecycle.py`,
`tests/refused/lifecycle_wrong.py`

| Must succeed | |
|---|---|
| C1 | both moves of the example, there and back |
| C2 | two needs: none, one and both met; one name too many |
| C3 | one code from two states; two codes between the same states; a move to itself |
| C4 | `NoLifecycle`; several of both in one `tuple[Life, ...]` |
| C5 | a DocType with an extended schema; two lifecycles in one program |
| C6 | `assert_fixed` for all; a new record has the start, with `given` false |

| Must refuse | |
|---|---|
| R1 | state: text, `Nullable`, a field of another record or of an extension |
| R2 | no default, or another default than the start |
| R3 | no moves, a list of moves, something else among them |
| R4 | a code twice from one state, also with the same end |
| R5 | a move or a start of another enumeration with equal values |
| R6 | a wrong code or need: `""`, `a b`, `_a`, `None`; a need twice; needs as a list |
| R7 | `after`: text `"new"`, `None`, a state of another enumeration; an unknown code, `None`; a move from elsewhere |
| R8 | both type checkers: a start or move of another enumeration, an optional state, the answer used without asking |

## Accepted when

The row K15a of [the queue](kernel-plan/WORK.md) holds, the tests failed first, Gate B of
[DELIVERY.md](kernel-plan/DELIVERY.md) passes, and an independent review agrees.
