# K11a Verified actor

Who acts: a person or a program, whose evidence was verified just now. The host says how evidence is
verified, where subjects are known and what time it is; the core decides, and is the only one that
makes an `Actor`. Contract: [K11.0](K11.0-access.md), cases C01 to C04 and C07, completed by
[withdrawal](K11.0-withdrawal.md) (DEC-037).

    desk = Entry(BadgeVerifier(), directory, clock)  # Entry[Badge], made once by the host
    answer = desk.actor(badge)                       # Accepted[Actor] | Rejected[NotSignedIn]
    if isinstance(answer, Accepted):
        answer.value.kind                            # ActorKind.USER or ActorKind.SERVICE
        desk.made(answer.value)                      # True, and False for every other entry
    else:
        answer.errors[0].reason                      # Reason.EXPIRED: for the log, not for the caller

## Signatures

`src/dotmac_core/actor.py`. `Accepted` and `Rejected` are those of `dotmac_core.fields`.

    class ActorKind(Enum):       # USER = "user", SERVICE = "service"

    class Verified(Record):      # what a verifier found in evidence
        issuer: Declared[str]              # TextField(max_length=512), as are both IDs
        outside_id: Declared[str]          # how the issuer calls the subject
        kind: Declared[ActorKind]          # ChoiceField(choices=ActorKind)
        evidence_id: Declared[str]         # the ID of a session or key, never the evidence
        proved_since: Declared[datetime]   # when the holder proved who they are; DateTimeField()
        valid_from: Declared[datetime]     # DateTimeField(), as is the next
        valid_until: Declared[datetime]

    class Forged: ...            # final, frozen, slots: the evidence isn't what it says
    class IssuedInFuture: ...    # final, frozen, slots: it says that it was issued later than now
    type EvidenceFault = Forged | IssuedInFuture | SchemaFault   # Forged(), IssuedInFuture(): no arguments
    type Clock = Callable[[], datetime]

    class Verifier[E](ABC):      # the host makes one for each issuer
        @property
        def issuer(self) -> str: ...
        def verify(self, evidence: E, now: datetime) -> Accepted[Verified] | Rejected[EvidenceFault]: ...

    class Subject:               # final, frozen, slots, by name only
        id: UUID
        kind: ActorKind
        active: bool

    class Identity:              # final, frozen, slots, by name only
        id: UUID
        issuer: str
        outside_id: str
        subject_id: UUID
        needs_proof_after: datetime | None  # proof counts only if later; None: no such moment
        withdrawn: bool

    type Known = tuple[Identity, Subject]

    class Directory(ABC):        # what the installation knows, as it is stored now
        def find(self, issuer: str, outside_id: str) -> tuple[Known, ...]: ...
        def ended(self, issuer: str, evidence_id: str) -> bool: ...  # was it ended

    class Reason(Enum):          # MISSING, REFUSED, WRONG_ISSUER, NOT_YET_VALID, EXPIRED,
                                 # UNKNOWN, WITHDRAWN, TOO_OLD, ENDED, INACTIVE, OTHER_KIND
    class NotSignedIn:           # final, frozen, slots
        reason: Reason

    class Actor:                 # final, frozen, slots
        subject_id: UUID
        kind: ActorKind
        identity_id: UUID
        evidence_id: str
        valid_until: datetime
        origin: object           # which entry made it; says nothing else, isn't compared or shown
        def __init__(self, seal: Never, /) -> None: ...
        def __copy__(self) -> Self: ...                        # itself
        def __deepcopy__(self, memo: object, /) -> Self: ...   # itself

    class EntryError(Exception): # final: a part that the host gave has not answered
        part: str                # "clock", "verifier" or "directory"; K11b adds "delegations"

    class Entry[E]:              # final, frozen, slots
        issuer: str
        def __init__(self, verifier: Verifier[E], directory: Directory, clock: Clock) -> None: ...
        def actor(self, evidence: E | None) -> Accepted[Actor] | Rejected[NotSignedIn]: ...
        def made(self, actor: object) -> bool: ...
        def __copy__(self) -> Self: ...                        # itself
        def __deepcopy__(self, memo: object, /) -> Self: ...   # itself

## Who acts

`actor` reads the clock once, and that moment is `now` everywhere below. It asks in this order, and the
first that fails is the one reason given.

| | Asked | Otherwise `Rejected((NotSignedIn(reason),))` | Case |
|---|---|---|---|
| 1 | there is evidence: not `None` | `MISSING` | C01, C04 |
| 2 | the verifier accepts it | `REFUSED`: forged, malformed, issued in the future, or without something that `Verified` needs | C01, C03 |
| 3 | it is of the issuer of this entry | `WRONG_ISSUER` | C01 |
| 4 | `valid_from <= now` and `proved_since <= now` | `NOT_YET_VALID` | C01 |
| 5 | `now < valid_until` | `EXPIRED` | C01 |
| 6 | the directory gives identities with exactly this issuer and outside ID, no identity ID twice, all of one subject, and that subject, told one way: one activity and one kind | `UNKNOWN`: nobody is made on the way | C02, C07 |
| 7 | exactly one of them isn't withdrawn (asked after 6: an ID listed twice, withdrawn or not, is already refused) | `WITHDRAWN` if there is none, `UNKNOWN` if there are more | C02 |
| 7a | about that one identity: `needs_proof_after` is earlier than `proved_since` | `TOO_OLD`; an equal moment is refused | C02 |
| | or it is `None`, and no identity of the pair is withdrawn | `UNKNOWN`: the two contradict each other | C02 |
| 7b | the directory says that this evidence ID of this issuer wasn't ended | `ENDED` | C02 |
| 8 | the subject is active | `INACTIVE` | C02 |
| 9 | the subject is of the kind that the evidence says | `OTHER_KIND` | C02 |

- **For the caller there is one answer: not signed in.** The reason is for the refusal record (K16a).
- **A pair of issuer and outside ID never goes to another subject**, also not after its identity was
  withdrawn. So `find` gives every identity that the pair ever had, withdrawn ones too. If they name two
  subjects, nobody gets in: Ada's old badge never becomes Ben's. Ada herself may get a new identity for
  the same pair. That storage refuses the second subject is for K12c.
- The directory isn't asked before 1 to 5 hold, so a stranger learns nothing about who is known.
  `ended` is asked only once 6 to 7a hold, at most once a call.
- **Only the identity in use states a moment that counts.** A moment can be written too far ahead by
  mistake, and a withdrawn identity never changes: comparing with it would shut out its pair for good.
- A withdrawn identity without a moment, beside a live one with a moment, is everybody who comes back.
- **One identity listed twice contradicts itself**, withdrawn and live or both the same: an identity that
  is withdrawn stays so (K11.0, section 1), and a stale row beside the right one says nothing (D-096).
- Texts are compared exactly: `ADA` isn't `ada`, also if the directory thinks so.
- **Calls at one entry don't disturb each other**, also when one is made while the host answers another.
  The entry changes nothing after it is made. The host's own parts, verifier, directory, clock and the
  storage behind them, must bear simultaneous calls.
- **Equality.** `Subject`, `Identity`, `Verified` and `NotSignedIn` are equal, with equal hashes, exactly
  when every part is. `Actor` by the five things before `origin`. `Forged` is always equal to `Forged`,
  and so `IssuedInFuture`. An `Entry` and an `EntryError` are equal only to themselves.
- **The time comes from the host's clock**, never from a request, a module or the caller.
- **What a verifier must do:** answer `Rejected` to all evidence that is malformed, forged or issued
  later than `now`, say `proved_since` as the host promises below, and give the interval exactly as it was authenticated, `[valid_from, valid_until)`,
  no wider. A moment in another zone it turns into the same moment in UTC; one that it hands on as it
  is, `Verified` refuses. What else it knows about a refusal stays with it, since it could hold evidence.

## What the host promises

No test of the core can show these.

1. `proved_since` is the moment of the proof that began this session, or one that is certainly not
   later; never the time of a renewal, an exchange or a later proof. For a key it is the moment when it
   was handed out, or an earlier one, and never later than `proved_since` of the session or key with
   which it was asked for.
2. `evidence_id` names one session or key, stays the same through every renewal and every exchange, is
   never used again by that issuer, and is no secret. A new proof begins a new session with a new
   `evidence_id`, and whoever holds evidence of the old one doesn't get it. A key made with a session
   or with another key has an `evidence_id` of its own. `valid_until` is never later than
   `proved_since` plus the longest life that counts.
3. `outside_id` is the issuer's unchanging ID, and not a mail address where there is another.
4. Each part answers or raises within a limit, and puts no evidence or private data into what it
   raises, cancellation included. All use one trusted UTC clock, which raises when it can't be
   trusted. No error report keeps the local variables of these calls.

## Whose actor

A module can make an entry of its own, with a verifier that says yes to all. Its actors look the same
and may even be equal. So each entry puts its own mark on what it makes, and `made` compares that mark by
identity, not by issuer or value. **An application takes only actors for which one of its own entries, those
the host gave at assembly, says `made`.** K11b asks it when a context is made, and K19 says which entries
those are. An entry of another assembly with the same issuer has another mark.

An actor never changes, so a copy of it, deep or not, is the actor itself: no new object, and nothing
is taken from the `memo`. Otherwise a `memo` could give a foreign actor the mark of a trusted one.

**`actor` and `made` work only for an object whose class is exactly `Entry`.** They ask that first, before
any part of the host, because a class built on `Entry` could be given the mark of a trusted actor. And
only an object whose class is exactly `Actor` and that carries this entry's mark is `made`.

Making a class on `Actor` or `Entry` is refused at once, at runtime too, where `final` alone says nothing.
That is an early message and not the protection: a class beside it can keep the refusal from being asked.

A copy of an entry is the entry too. The mark of an actor is in sight, so a `memo` that names the
trusted `origin` for the own one could otherwise give a whole copied entry the trusted mark.

## If a part of the host fails

If the clock, the verifier or the directory raises an `Exception`, there is no actor, and `actor` raises
`EntryError` **`from None`**, for example `verifier: gave no answer`. Nothing of what the host raised,
which could hold evidence, is kept: not even in `__context__`, so no log can get it from there. Turning
this into `Unavailable` for the caller is for the dispatcher (K16a).

## A wrong program

| Rule | Otherwise `DefinitionError` |
|---|---|
| an entry gets a `Verifier`, a `Directory` (classes that really stand on them, not only registered ones) and a clock | `verifier: must be a Verifier`, `directory: must be a Directory`, `clock: must be a function` |
| the issuer is one line of text; it is read once, when the entry is made | `verifier.issuer: must be one line of at most 512 characters` |
| what the clock gives is accepted by `DateTimeField()` | `clock: must give a datetime in UTC` |
| `verify` answers `Rejected`, or `Accepted` with a `Verified` | `verifier: must answer with a Verified` |
| `find` answers with a tuple of pairs, empty if it knows nobody | `directory: must answer with pairs of an Identity and a Subject` |
| `ended` answers exactly `True` or `False` | `directory: must answer ended with a bool` |
| `needs_proof_after` of an identity is `None`, or accepted by `DateTimeField()` | `identity.needs_proof_after: must be a datetime in UTC, or None` |
| the ID of a subject and both of an identity: `ID.validate` accepts them (K06b) | `subject.id: must be a UUID`; `identity.id`, `identity.subject_id` alike |
| both texts of an identity, as in `Verified` | `identity.issuer: must be one line of at most 512 characters`; `identity.outside_id` alike |
| the kind is an `ActorKind`, not its text | `subject.kind: must be an ActorKind` |
| yes or no is a `bool`: `"false"` would count as true | `subject.active: must be a bool`; `identity.withdrawn` alike |
| an actor is made by an entry, not by its class | `actor: must be made by Entry.actor` |
| no class is built on `Entry` or `Actor`, as far as Python asks them | `entry: must not be built on`, `actor: must not be built on` |
| `actor` and `made` are asked of an `Entry` itself | `entry: must be an Entry` |

- `Actor()`, `Actor(subject_id=...)`, `dataclasses.replace(actor, ...)` and `copy.replace` of Python 3.13
  end in Python's own `TypeError`: nothing fits but one value, and that one is refused as above.
- `repr` of an actor leaves out the ID of the evidence and the mark. An entry shows neither its verifier
  nor its directory.
- Two actors are equal by the five things before `origin`. Equal isn't the same as `made`.
- **Neither an actor nor an entry is pickled** (D-060): every protocol ends in `TypeError`,
  `actor: must not be pickled` or `entry: must not be pickled`, and so does setting a state on one, by
  `__setstate__` or by a pickler's or unpickler's hooks. With those hooks, the trusted mark could be put on
  another object. `copy` and `deepcopy` give the object itself.

**The limit that stays:** code inside the process can find a live, genuine actor in memory and use it.
That is for the review of installed modules ([K11.0](K11.0-access.md), section 1).

A pair is exactly a `tuple`, and so is the answer: a `NamedTuple` passes the type checkers, and is a
`DefinitionError` at once.

## From outside

A verifier makes a `Verified` with `record_from(Verified, claims)`, and may return a refusal as it is.
So wrong claims, such as an empty name, give `REFUSED` and never an exception. Claims that the core
doesn't know, a role or a tenant, are an `UnknownField`: a verifier hands over only the seven. A
wrong `proved_since`, without a zone or in another one, is such a wrong claim: `REFUSED`.

**What an actor doesn't say:** whether it still holds later. It holds at the moment it was made.
`identity_id`, `subject_id`, `kind`, `evidence_id` and `valid_until` are there so that K14a, K16b and
K16c can ask again ([withdrawal](K11.0-withdrawal.md), section 2).

## What it must never do

Each line is an effect, held by a test of the row
([which](kernel-plan/evidence/D-094-actor.md#what-it-must-never-do-dec-034)).
"Step" is a row of the table under "Who acts".
S and R are the lines under "Tests".

| | Never | Follows from |
|---|---|---|
| 1 | A call without evidence (`None`) never gives an actor, and never asks the verifier or the directory. | step 1, R1 |
| 2 | Whatever the verifier hands back other than an exact `Verified` (a bare ID, a name, a word, a mapping with a role or tenant) never gives an actor, and a `Verified` has no place for a role or a tenant. | A wrong program, From outside, R2 |
| 3 | Evidence that the verifier accepts, but that says another issuer than the entry's, never gives an actor, even when the outside ID is known here. | step 3 |
| 4 | Evidence never counts one microsecond before `valid_from`, exactly at `valid_until`, or when its end lies before its start. | steps 4 and 5, R4 |
| 5 | A `Verified` whose start, end or moment of proof has no time zone, or another one than UTC, is never accepted. | What a verifier must do, R2b |
| 6 | One call never reads the clock twice, and never takes the time from the evidence, the caller or a module. | Who acts, S8 |
| 7 | The directory is never asked while steps 1 to 5 don't all hold. | Who acts, third bullet, R7 |
| 8 | An unknown outside ID never makes a subject, an identity or an administrator, also when the directory is empty. | step 6, C07 of K11.0 |
| 9 | An issuer or outside ID that differs in capitals, a blank, one character or the way an accent is composed never counts as the same, even when the directory answers that it is. | Texts are compared exactly, Near texts |
| 10 | When the identities of one pair name two subjects, neither of them ever gets in, whichever is withdrawn and whichever comes first. | step 6, R5a |
| 11 | An answer in which one identity ID stands twice never signs anybody in, also when both entries are equal. | step 6, One identity listed twice |
| 12 | An identity that stands beside another subject than it names, or a subject told with two kinds or two activities in one answer, never signs anybody in. | step 6 |
| 13 | A withdrawn identity never gives an actor, and of two that aren't withdrawn none is ever chosen. | step 7 |
| 14 | An inactive subject never gives an actor. | step 8 |
| 15 | Evidence for a person never gives an actor for a program, nor the reverse. | step 9, R6 |
| 16 | When several things are wrong, the answer never gives a later reason than the first, and never more than one. | Who acts, R7 |
| 17 | When clock, verifier or directory raises an `Exception`, the call never gives an actor, and its `EntryError` never holds the text or the object of what was raised, in its cause and context neither. | If a part of the host fails, R11 |
| 18 | A wrong form from the host, such as `"false"` for a yes or no, a text for a kind, or a list for the tuple, is never converted or read as true. | A wrong program, If a part of the host fails |
| 19 | Neither the class, `replace`, a copy with a prepared `memo`, nor pickling ever gives an actor that the entry didn't make. | Whose actor, A wrong program, R9 to R9e |
| 20 | `made` never says yes to an actor of another entry, also when both are equal and both entries have the same issuer and directory. | Whose actor, R9a |
| 21 | An object of a class built on `Entry` or `Actor` never works as one, even when it carries the mark of a trusted actor. | Whose actor, R9d |
| 22 | The evidence and its ID never stand in the `repr` of an actor, an entry, a `Verified` or a refusal, nor in a message of the core. | A wrong program, R10 |
| 23 | A verifier that later says another issuer never changes the issuer of an entry already made. | A wrong program, S7 |
| 24 | An identity withdrawn, a subject made inactive, or evidence ended, after a good call never gets in at the next call because of what the first one read. | `Directory`: as it is stored now; The entry changes nothing |
| 25 | Of two calls that overlap at one entry, neither ever gets the subject, the moment or the refusal of the other. | Calls at one entry don't disturb each other |
| 26 | Proof that is not later than the moment that the identity in use states never gives an actor, one microsecond earlier or exactly at it. | step 7a, R6a |
| 27 | A moment that a withdrawn identity states never shuts out its pair. | Only the identity in use states a moment |
| 28 | An identity in use without a moment, beside a withdrawn one of its pair, never signs anybody in. | step 7a, R6a |
| 29 | Proof later than now never gives an actor, and never asks the directory. | step 4, R4 |
| 30 | Evidence that was ended never gives an actor, and an ending of another issuer or ID never counts. | step 7b, R6b |
| 31 | An answer of `ended` that isn't exactly a `bool` is never read as yes or no. | A wrong program, R6b |
| 32 | `ended` is never asked while steps 1 to 7a don't all hold. | Who acts, second bullet |

## For the type checkers

`E` is only taken and never given. So an entry for `Badge` takes a special badge, and never passes for
one that takes any `object`. Both type checkers refuse other evidence, also with the entry made in the
same line and in a generic function `enter[E](way: Entry[E], evidence: E)`. No value is a `Never`, so both
refuse every way to call `Actor`, `Actor()` too.

## Depends on

K04 and K05 for `Verified`, K01.1, K01.6, K01.8, and `ID` of K06b. Standard library only.

## Outside

- Sign-in, passwords, tokens, keys, seals and second factors: the host's.
- Keeping ended evidence, how long, and who may end it: K12c, K13c. Setting `needs_proof_after`: storage.
- The longest life of evidence, the clock margin and what comes back on a return: K16d and the rows of
  [withdrawal](K11.0-withdrawal.md), section 5.
- Making a context of an actor, and asking `made` there (K11b); which entries an application has (K19).
- Correlation, delegation (K11b), tenants and membership (K12a), rights (K13a).
- Keeping subjects and identities, and refusing a pair to a second subject there: K12c, K13c. Here the
  directory is made up by the test.
- Asking again after a lock (K14a, K16b, K16c); the refusal record, and the answer to the caller, `Unavailable`
  included (K16a).
- Names with underscores of Python, such as `__init__` called again or `object.__setattr__`, and bytes of a
  pickle that somebody wrote by hand: reading them can run any code (TRUST 4).

## Tests

`tests/units/test_actor.py`, `tests/units/test_actor_withdrawal.py` (S4, S4a, R4, R5a, R6a, R6b),
`tests/typing_actor.py`, `tests/refused/actor_wrong.py`. The verifier is
synthetic, and a badge is what evidence really is, bytes: a seal and, under it, a JSON text, for people and
for programs. The verifier checks the seal over exactly those bytes, refuses a name given twice, reads
each time as a whole number, the microseconds since 1970 in UTC, as real tokens carry one, so no date
is written and no offset gets in; it takes only what is exactly an `int`; whatever reading the text raises is `Forged`. The
clock is fixed.

| Must succeed | |
|---|---|
| S1 | a person and a program by the same entry: two actors, each with its own kind and all five things right; `made` is true |
| S2 | exactly at `valid_from`, and one microsecond before `valid_until` |
| S3 | two issuers that use the same outside ID: two entries, two subjects |
| S4 | Ada's identity is withdrawn and she has a new one for the same pair, proved one microsecond after its moment: the same `subject_id`, the new `identity_id`; also when the withdrawn one states `None` or a late moment |
| S4a | `None`, and proved long ago: accepted |
| S5 | the same evidence twice: equal actors |
| S6 | `assert_fixed` for the actor, `NotSignedIn`, `Forged`, `IssuedInFuture`, `Subject`, `Identity` |
| S7 | a verifier whose issuer changes later: the entry keeps the first |
| S8 | the clock is read exactly once for each call, and the verifier gets that moment |
| S9 | an interval said in Africa/Lagos, in +01:00 and in an offset of half a second: accepted with the same moments in UTC, and refused at the same two moments as S2 and R4; half a second either way moves neither start, end nor issuance |

| Must refuse | |
|---|---|
| R1 | no evidence: `MISSING`, and neither verifier nor directory is asked |
| R2 | under the first seal another name, kind or end; a badge without a name, or with any claim left out; a bare ID and "administrator" instead of a badge; claims with a role or a tenant; a claim given twice (issuer, outside ID, kind, end); in every claim each kind of wrong value in JSON, such as null, a list or a number of 5000 digits, and as a time also a text date, a float, true or a number far out of range; and bytes that are empty, cut off, not UTF-8, no JSON object or nested very deep, or no bytes at all: `REFUSED` |
| R2a | issued one microsecond after now, with a right seal: `REFUSED` |
| R2b | an interval that is handed on with another zone than UTC, or without one: `REFUSED` |
| R3 | a good badge of another issuer: `WRONG_ISSUER` |
| R4 | one microsecond before `valid_from`; exactly at `valid_until`; `valid_until` before `valid_from`; proved one microsecond after now: `NOT_YET_VALID`, and the directory isn't asked; proved exactly now is accepted |
| R5 | an unknown outside ID, the same in capitals from a directory that ignores them, an identity beside another subject, two identities that aren't withdrawn, and an empty directory: `UNKNOWN`, and nothing is made |
| R5a | **Ada's identity is withdrawn and Ben gets the same pair; Ada's old badge still runs:** `UNKNOWN`, in either order, whatever the moments |
| R6 | `WITHDRAWN`, `INACTIVE`, and `OTHER_KIND` both ways |
| R6a | `TOO_OLD`: proved before the withdrawal; between it and the making; exactly at the moment; renewed since; history left out; another pair, first linked after an incident. `UNKNOWN`: a live `None` beside a withdrawn identity |
| R6b | `ENDED`; the same ID of another issuer isn't; an answer that is no `bool` is a `DefinitionError` |
| R7 | the order: evidence with several things wrong gives the first; the directory isn't asked before 6 |
| R8 | every row of "A wrong program", with its exact text |
| R9 | an actor from its class, with and without values, by `replace`; on 3.13 `copy.replace` too |
| R9a | `made`: false for an equal actor of another entry with the same issuer and directory, of an entry with a verifier that says yes to all, for `None` and for a `Subject` |
| R9b | `copy` and `deepcopy` give the same object, also inside a list. A foreign actor copied with a `memo` that names the trusted `origin` for its own: `made` is still false. `replace` with the trusted `origin` makes none |
| R9c | `copy` and `deepcopy` of an entry give the entry itself; an own entry copied with a `memo` that names the trusted mark makes nothing that the trusted entry takes |
| R9d | a class built on `Entry` or `Actor` is refused when it is made. Where a class beside it keeps that away, also one of the standard library: `actor` and `made` of such an entry say `entry: must be an Entry` with the mark of a trusted actor, and ask no part of the host; only an object whose class is exactly `Actor` and that carries this entry's mark is `made` |
| R9e | actor and entry, alone and inside a list, tuple, dict, set or frozen dataclass: every protocol of `pickle`, a `Pickler` with `persistent_id`, `reducer_override` or `dispatch_table`, `copyreg`, an `Unpickler` with `persistent_load` and a state set by hand end in the refusal and give no object |
| R10 | the evidence and its ID are in no `repr` of actor, entry, `Verified` or refusal, and in none of our messages |
| R11 | clock, verifier and directory (`find` and `ended`) each raise with the evidence in the message: `EntryError` names the part, and neither its text, nor the text of the full traceback, nor what `logger.exception` writes holds the evidence or the first exception. The evidence is made while the test runs: a traceback shows lines of source |
| R12 | both type checkers: other evidence, with the entry made before or in the same line, and through `enter`; `Entry[object]`, `Entry[Badge | str]` and `Verifier[object]` for a badge; `Entry[str](BadgeVerifier(), ...)`; a time given to `actor`; no clock, a moment or a function that gives text as the clock; `.value` before asking which answer it is; an ID or a `Subject` for an `Actor`; `Actor()`, `Actor("x")` and `Actor(subject_id=...)`; an assignment to `kind`; `kind="user"` for a `Subject` |

## The small world

`tests/units/test_world_actor.py` works out each answer, and what the host is asked in which order, from
this page and compares all of them: **19794 sign-ins** (D-094, D-096, DEC-023, DEC-037). The expected answer is
plain things; the program's answer is taken apart, its class exactly, each field by value and type.

| Part | Items and how many | Cases |
|---|---|---|
| One answer of the directory | a pair is right, of another issuer, of another outside ID, names another subject than the one beside it, or speaks of a second subject, of the same one with other activity or another kind; each withdrawn or not: 14. Up to two of them every way, then three with at least one right pair, or all three wrong in one way (the cut). Person and program | 2550 |
| Activity and kind | behind every answer of up to two pairs, and every good history of three: active or not, both kinds, evidence of both kinds | 1752 |
| Four pairs | three right or withdrawn, the fourth any of the 14 | 112 |
| One identity listed twice | two to four right or withdrawn pairs, every two or more places with one identity ID, equal or different; active or not | 424 |
| Near texts | issuer or outside ID longer, shorter, with a blank or slash after it, composed in another way, in capitals, with a letter or blank in front: in a pair, first, middle and last of up to three and last of four; and as what the verifier says | 832 |
| Order and time | no evidence, or a verifier that accepts, refuses, fails or says another issuer; a tick before the start, the start, now, a tick before the end, the end, a tick after; the directory empty, right or withdrawn; two people with different ends. Then clock and directory failing | 1200 |
| Withdrawal | up to three right or withdrawn pairs with the live ones stating a moment as an honest storage does, none, or always one; withdrawn ones stating none or a late one; proof old, a tick before the moment, at it, a tick after, now, a tick later; evidence not ended, ended, no answer, no bool. Every state and kind with ended or not; faults of the evidence before it | 2496 |
| No pair | eight wrong things, first, in the middle and last among one to three, and last of four | 336 |
| Two sign-ins at one entry | 35 states of host and evidence, two sessions of one person among them, every one before every one | 2450 |
| Two entries side by side | the same, one-other-one, the second of the same issuer and of another; `made` of each for the actors of both | 7350 |
| Calls that overlap | while the clock, the verifier or the directory (`find`, `ended`) is asked, a second call of another person or session, at the same entry, another of the issuer, or of another issuer; no threads | 144 |
| Split texts and twin IDs | issuer and outside ID that glued together are the right ones, split later or earlier; a named or a second subject whose ID differs only at its start; identity IDs that differ only there; one bad pair first, middle and last of up to three | 148 |
| Equality, and refused calls | outside the count: every class two that differ in one part, hash and set; every refusing state and wrong program twice, after a good call twice again | – |

For speed, one stored pair is built once for each place and reused; no case is left out.

Outside it: more than four pairs, more than two sign-ins in a row or one inside another, three pairs
wrong in different ways, threads (what is written and read with no call of the host between shows only
there), and the wrong programs that need no list (their examples stay).

`tests/units/test_actor_crossing.py` asks every place with every example of the shared lists; the table
is in the [evidence](kernel-plan/evidence/D-094-actor.md#the-crossing-dec-026-2).

## Test impact

- New: the three files above. Later, D-060 changed expectations, ordered by the access
  review: a pickled actor or entry was "not `made`"; now pickling it is refused.
- Gates: one module in `tools/architecture.py`, one file in `TYPED`, and `actor.py` among the files of the
  declaration check, since it declares a record. Nothing is weakened.

D-096 (an identity listed twice) changes one rule: a new test in `test_actor.py`, red before the code.
No test expected such an answer to sign anybody in, and no verifier, directory or clock of the tests
gives one. Only `actor.py` changes; `context.py` uses nothing that changes, and no other module judges
a directory's answer. The world of D-094 gains the repeated identity, the near texts and overlapping
calls. All protections stay.

DEC-037 (D-106, D-107), before the code:

- Changed expectations: a live identity beside a withdrawn one of its pair now states a moment, else
  `UNKNOWN`. Every verifier gives `proved_since`, every identity `needs_proof_after`, every directory
  `ended`. The small world grows from 14190 to 19794 sign-ins.
- Stand-ins: the badge carries `proved_since` in its sealed text; the other test hosts take both new
  parts from `lets_in_access.py`.
- Dependent modules: `context.py` reads only what an `Actor` says, which didn't change. No other source
  asks a directory.
- Protections stay: no test or line of the list is removed or loosened.

## Accepted when

The row K11a of [the queue](kernel-plan/WORK.md) holds, the tests failed first, Gate B of
[DELIVERY.md](kernel-plan/DELIVERY.md) passes, and an independent review agrees.
