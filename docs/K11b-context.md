# K11b Execution context

Under whom something is done: the actor, the delegation he acts on if there is one, and one ID for all
that belongs together. It is made once at the way in, and every nested call gets that same object.
Contract: [K11.0](K11.0-access.md), cases C32 to C34, their form. Whether an action is allowed comes later.

    gate = Gate((desk, machines), delegations, clock)     # made once by the host
    answer = gate.own(actor, correlation_id)              # Accepted[Context] | Rejected[NotSignedIn]
    answer = gate.delegated(robot, correlation_id, id)    # ... | Rejected[NotDelegated]

    def close(context: Context, order: UUID) -> None:     # an operation takes it as an argument
        notify(context, order)                            # and hands on the same one

## Signatures

`src/dotmac_core/context.py`. `Actor`, `Subject`, `Entry`, `Clock`, `NotSignedIn` and `EntryError` are K11a's.

    class Reach(Enum):           # OWN = "own", ALL = "all"

    class Line:                  # final, frozen, slots, by name only: one action on one kind
        doctype: str             # the key of a DocType, "sample.node"
        action: str
        reach: Reach
        fields: frozenset[str]   # each by its name; empty for an action that needs none

    class Delegation:            # final, frozen, slots, by name only: as it is stored now
        id: UUID
        giver_id: UUID
        service_id: UUID
        tenant_id: UUID
        lines: tuple[Line, ...]  # not in its repr
        valid_until: datetime
        withdrawn: bool

    type Given = tuple[Delegation, Subject]      # with the subject of its giver

    class Delegations(ABC):      # what the installation knows, as it is stored now
        def find(self, delegation_id: UUID) -> Given | None: ...

    class DelegationReason(Enum):  # UNKNOWN, OTHER_SERVICE, WITHDRAWN, EXPIRED, GIVER
    class NotDelegated:          # final, frozen, slots
        reason: DelegationReason

    class Context:               # final, frozen, slots, equal only to itself
        actor: Actor
        correlation_id: UUID
        delegation: Delegation | None
        origin: object           # which gate made it; says nothing else, isn't shown
        def __init__(self, seal: Never, /) -> None: ...

    class Gate:                  # final, frozen, slots, equal only to itself; its repr shows no part
        def __init__(self, entries: tuple[Entry[Never], ...], delegations: Delegations,
                     clock: Clock) -> None: ...
        def own(self, actor: Actor, correlation_id: UUID) -> Accepted[Context] | Rejected[NotSignedIn]: ...
        def delegated(self, actor: Actor, correlation_id: UUID, delegation_id: UUID
                      ) -> Accepted[Context] | Rejected[NotSignedIn] | Rejected[NotDelegated]: ...
        def made(self, context: object) -> bool: ...

`Context` and `Gate` give themselves for `copy` and `deepcopy`, as K11a's `Actor` and `Entry` do.

## How a context is made

Both ways first ask that the actor was `made` by one of the gate's entries, then the form of the IDs, then
read the clock once. The first that fails is the one reason given.

| | Asked | Otherwise |
|---|---|---|
| 1 | `now < actor.valid_until` | `NotSignedIn(Reason.EXPIRED)` |
| 2 | `find` gives an answer that fits together: `delegation.id` is the ID asked for, `giver.id` is its `giver_id`, and that isn't its `service_id` | `UNKNOWN` |
| 3 | the actor is a service, and the one that it names | `OTHER_SERVICE` |
| 4 | it isn't withdrawn | `WITHDRAWN` |
| 5 | `now < valid_until` | `EXPIRED` |
| 6 | the giver is active, and a person | `GIVER` |

Step 2 is one rule for every answer that contradicts itself, asked before anything in it is used: one
delegation, and two different subjects. So nobody is giver and service at once, whatever is stored of him.

- 2 to 6 are for `delegated` only, as `Rejected((NotDelegated(reason),))`. The reason is for the refusal
  record, as in K11a.
- **There is no third way.** Without an actor there is no context. There is no default, no system actor and
  no "all rights": every line names one kind, one action and its fields.
- **A service says which it does:** `own` for itself, `delegated` for the giver. A refused delegation is a
  refusal, never a context for itself. Whose rights count then, K13a derives from `actor` and `delegation`.
- **A caller hands over the ID of a delegation, not a delegation.** Its lines are those stored, so a
  wider copy made with `replace` gets into no context.
- `correlation_id` is a UUID from the host, and no evidence: nothing may be decided by it. Later work that
  belongs to this gets a context of its own from the gate, with the same ID.

- **Calls at one gate don't disturb each other**, also when one is made while the host answers another.
  The gate changes nothing after it is made, and nor do its entries. The host's own parts, verifier,
  directory, clock and storage, must bear simultaneous calls.
- **Equality.** `Line`, `Delegation` and `NotDelegated` are equal, with equal hashes, exactly when every
  part is. A `Context` and a `Gate` are equal only to themselves.
- The context holds the very delegation that storage gave.

## The nested call

**It is handed on as an argument. Nothing in the core keeps or looks up a current one.** So a missing
context is a missing argument, not somebody else's or an administrator's. That has three reasons:
K11.0 decided it; both type checkers see a call without one; and a context variable isn't the same
everywhere: a new thread on 3.12 and 3.13 starts without it.

- **Nested calls keep the very same context.** It never changes, so actor, delegation and correlation stay.
- `gate.own(c.actor, c.correlation_id)` makes a real context, without the delegation of `c`. That is right
  at a way in and wrong in a nested call. Here nothing can tell the two apart: the dispatcher keeps the
  outer context and refuses every other, also a real one of the same gate (K16a).
- Threads and tasks get it as an argument too, and need nothing else: no lock and no copy. Two
  running at once each have their own.
- To another process a context doesn't go: it can't be pickled, and the gate there makes one.

**Who gets a context from outside asks `made`,** as with an actor: a module can make a gate of its own. It
is true only for an object whose class is exactly `Context` with the mark of this very gate, compared by
identity. `own`, `delegated` and `made` work only for an object whose class is exactly `Gate`. Classes
built on either are refused when they are made, as far as Python asks them; the protection is the exact class.

**Neither a context nor a gate is pickled** (D-060), as an actor and an entry: every protocol, and every
state set on one, ends in `TypeError`, `context: must not be pickled` or `gate: must not be pickled`. With
the public hooks of `pickle`, the mark in `origin` could be put on another object.

**Limits.**
- Code inside the process can find a live, genuine context in memory and use it. That is for the review of
  installed modules ([K11.0](K11.0-access.md), section 1).
- Code that holds two contexts can hand on the wrong one, until K16a.
- A context says what held when it was made, not that it still does. `delegation.withdrawn` is always
  `False` in one: **never ask it there.** K16b asks storage again, by the IDs in `actor` and `delegation`.
- The gate judges both ends by its own clock, and each entry by its own. If those differ, nobody gets a
  context whose evidence has ended by the gate's clock, or an actor by the entry's. But an actor made before the
  end can still get one for as long as the gate's clock is behind. The host gives all of them the same clock.
- "Not wider than the original" means here: than what is stored. That it is cut by what the giver has now
  is for K13a, and until then no line gives a right.

## A wrong program

| Rule | Otherwise `DefinitionError` |
|---|---|
| an actor of one of these entries | `actor: must be made by an entry of this gate` |
| `ID.validate` accepts the IDs | `correlation_id: must be a UUID`; `delegation_id`, `delegation.id`, `delegation.giver_id`, `delegation.service_id`, `delegation.tenant_id` alike |
| a gate gets at least one entry, each exactly an `Entry`, in a tuple | `entries: must be a tuple of Entry, not empty` |
| it gets a `Delegations` and a clock | `delegations: must be a Delegations`, `clock: must be a function` |
| what the clock gives is accepted by `DateTimeField()` | `clock: must give a datetime in UTC` |
| `find` answers `None` or a pair, exactly a `tuple` | `delegations: must answer with a Delegation and the Subject of its giver` |
| a line names a kind, an action, a reach and its fields | `line.doctype: must be the key of a DocType`, `line.action: must be a name`, `line.reach: must be a Reach`, `line.fields: must be a frozenset of names` |
| a delegation has lines, each exactly a `Line` | `delegation.lines: must be a tuple of Line, not empty` |
| its end and its withdrawal | `delegation.valid_until: must be a datetime in UTC`, `delegation.withdrawn: must be a bool` |
| a context is made by a gate, not by its class | `context: must be made by a Gate` |
| no class is built on either, and the methods are asked of a `Gate` itself | `context: must not be built on`, `gate: must not be built on`, `gate: must be a Gate` |

- Texts, tuples and sets count only if their class is exactly `str`, `tuple` or `frozenset`, and so do the
  elements. A key and a name are what `check_key` and `check_name` take.
- `Context()`, `replace(context, ...)` and `copy.replace` of 3.13 end in Python's own `TypeError`.
- If the clock raises an `Exception`, `EntryError` says `clock: gave no answer`; if `find` does,
  `delegations: gave no answer`. There is no context, and nothing of what was raised is kept, as in K11a.

## For the type checkers

Both refuse: a call without a context, with `None`, an actor or the unasked answer; every call of
`Context`; an assignment to one of its parts; `own` with a delegation, `delegated` without one or with a
`Delegation` for its ID; `.value` before asking which answer it is. Neither looks at
`replace(context, delegation=None)`: that is refused when it runs.

`Entry[Never]` is any entry: evidence is only taken. The gate gives it none, it only asks `made`. Nothing here
is generic, so no answer is widened by the code around it (D-041).

## Depends on

K11a, and its helper for asking the host; `ID` of K06b; `check_key` of K06a; K01.6, K01.8. Standard library only.

## Outside

- Tenant, membership, and that a delegation works only in its `tenant_id`: K12a.
- Whose rights count and what a right gives; the cut by what the giver has now; that a delegation never opens
  access data: K13a. `Line` and `Reach` are the form of a delegation, no more: a role's line can also say
  "all that aren't restricted", which a delegation can't.
- Making and withdrawing a delegation, only by its giver: K13c. Storage, and reading it: K12c.
- Handing the context to nested operations, `uses`, the refusal record and the answer to the caller:
  K16a. That the giver authorised the work: K11.0, section 4. Asking again after the lock: K16b. Audit:
  K17a. Events: K18a. Which gate an application has: K19.
- Names with underscores, and bytes of a pickle written by hand, which can run any code (TRUST 4).

## Tests

`tests/units/test_context.py`, `tests/typing_context.py`, `tests/refused/context_wrong.py`. Verifier,
directory and delegations are made up, the clock is fixed.

| Must succeed | |
|---|---|
| S1 | a person and a service by `own`: actor, correlation, no delegation; `made` is true |
| S2 | a service by `delegated`: the actor stays the service; delegation and lines as stored |
| S3 | three calls deep: the very same object, for S1 and S2 |
| S4 | the same in a thread, in `asyncio.to_thread`, and in two tasks that take turns: each keeps its own |
| S5 | two contexts with one correlation ID; actors of two entries of one gate |
| S6 | one microsecond before the end of the evidence, and of the delegation |
| S7 | `assert_fixed` for `Line`, `Delegation`, `NotDelegated`, `Context` |
| S8 | each call reads the clock once and asks `find` once, `own` never; a delegation withdrawn between two calls: the second is refused |

| Must refuse | |
|---|---|
| R1 | no actor, a bare ID, a `Subject`, an equal actor of a foreign entry |
| R2 | every reason, exactly at each end too; a person with a delegation; a giver who is a service |
| R2a | **answers that contradict themselves**, `UNKNOWN`: another delegation than asked for; one whose giver is its service, with a subject of that ID who is a person; the subject of the service, or a third one, as the giver's; every combination of these IDs |
| R3 | the order: several things wrong give the first; `find` isn't asked before 2 |
| R4 | **changed subject, wider right:** no part can be assigned; `replace` with another actor, delegation or `origin`; a wider `replace` of the delegation, with the same ID, changes neither the context nor the next one |
| R5 | `made`: false for a context of another gate with the same parts, an actor, `None`; context and gate take no road of `pickle` (as K11a R9e) |
| R6 | `copy` and `deepcopy` of context and gate give the same object, also with a `memo` that names a trusted mark |
| R7 | a class built on `Context` or `Gate`, also where one beside it keeps the refusal away: with the trusted mark it is not `made`, and its methods say `gate: must be a Gate` |
| R8 | every row of "A wrong program" with its exact text; subclasses of `str`, `tuple`, `frozenset`, `UUID`, `Line`, `Delegation`, `Entry`; "all" as fields, `*` as action |
| R9 | clock and `find` raise, each with its own message and a secret made in the test: it is in no message, traceback or `__context__` |
| R10 | both type checkers: what "For the type checkers" lists |

## The small world

`tests/units/test_world_context.py` works out each answer, and what the gate asks its host in which
order, from this page and compares all of them: **25636 cases** (D-094, DEC-023). The expected answer is
plain things; the program's answer is taken apart, its class exactly, each field by value and type, and
the actor, correlation ID and delegation are the very objects.

| Part | Items and how many | Cases |
|---|---|---|
| Entries | one to three of three entries in every order, and four in two; the actor of each of five entries, three subjects, `own` and `delegated` | 510 |
| No entry, no tuple | eight things that are no entry, first, in the middle and last, and last of four; four that are no tuple of entries | 60 |
| Answers that contradict themselves | every delegation ID, giver, service and giver's subject in every place, withdrawn or not, ended or not, four kinds of giver, two IDs asked for, three actors | 5184 |
| Time and order | four moments around the end of each actor's evidence (ends differ between people and sessions), five ends of the delegation, withdrawn or not, four kinds of giver, five actors, `own` and `delegated`; storage that holds nothing | 1640 |
| No pair from storage | eight answers | 8 |
| Order of the first faults | actor, correlation ID, delegation ID, clock, together | 45 |
| Lines | what is no line first, in the middle and last among one to three, and last of four; a bad field name beside none, one and two good ones | 73 |
| Two calls on one gate | three stored delegations of one, two and four lines, one service acting in two tenants. 15 states times four calls, every one before every one; then 7 moments times ten calls, the same way | 17000 |
| Two gates side by side | the same states, one-other-one, each gate with its own storage and clock; `made` across them | 675 |
| Calls that overlap | while the clock or `find` is asked, a second call of another person, session or tenant, on the same gate or another; no threads | 336 |
| Twin IDs | delegation, giver, service and giver's subject, and the ID asked for, each replaced by one that differs only at its end or only at its start | 10 |
| Refused calls | every refusing state twice, after a good call twice again (75 calls), and 20 wrong programs; `made` | 95 |
| Equality | outside the count: every class two that differ in one part, hash and set; doctypes, actions and field names that begin or end alike | – |

Outside it: more than four entries or lines, more than two calls in a row or one inside another, more
than three stored delegations, threads and tasks (what is written and read with no call of the host
between shows only there), and the wrong programs that need no list (their examples stay).

`tests/units/test_context_crossing.py` asks the places with the shared lists; the table is in the
[evidence](kernel-plan/evidence/D-094-context.md#the-crossing-dec-026-2).

## Test impact

- New: the three files above.
- `_asked` leaves `actor.py` for a module of its own, `_asking.py`, since Pyright refuses a name with an
  underscore from another module: `asked(ask: Callable[[], T], otherwise: Exception) -> T`, called as
  `asked(self._clock, EntryError("clock"))`. The underscore says that it is internal; no page offers it.
  `EntryError` stays in `actor.py`, and its `part` can also be "delegations". What an entry does stays: its
  tests ran unchanged with that move. `_unpicklable.py` holds the refusal of pickling, once for the four.
- D-060 changed expectations, ordered by the access review: a pickled actor, entry or context was "not
  `made`"; now pickling it is refused.
- Gates: three modules in `tools/architecture.py`, one file in `TYPED`. Nothing is weakened.

## Accepted when

The row K11b of [the queue](kernel-plan/WORK.md) holds, the tests failed first, Gate B of
[DELIVERY.md](kernel-plan/DELIVERY.md) passes, and an independent review agrees.
