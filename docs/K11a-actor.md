# K11a Verified actor

Who acts: a person or a program, whose evidence was verified just now. The host says how evidence is
verified and where subjects are known; the core decides, and is the only one that makes an `Actor`.
Contract: [K11.0](K11.0-access.md), cases C01 to C04 and C07.

    desk = Entry(BadgeVerifier(), directory)         # Entry[Badge], made once by the host
    answer = desk.actor(badge, now)                  # Accepted[Actor] | Rejected[NotSignedIn]

    answer.value.kind                                # ActorKind.USER or ActorKind.SERVICE
    answer.errors[0].reason                          # Reason.EXPIRED: for the log, not for the caller

## Signatures

`src/dotmac_core/actor.py`

    class ActorKind(Enum):       # USER = "user", SERVICE = "service"

    class Verified(Record):      # what a verifier found in evidence
        issuer: Declared[str]              # TextField(max_length=512), as are both IDs
        outside_id: Declared[str]          # how the issuer calls the subject
        kind: Declared[ActorKind]          # ChoiceField(choices=ActorKind)
        evidence_id: Declared[str]         # the ID of a session or key, never the evidence
        valid_from: Declared[datetime]     # DateTimeField(), as is the next
        valid_until: Declared[datetime]

    class Forged: ...            # final, frozen, slots: the evidence isn't what it says
    type EvidenceFault = Forged | SchemaFault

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
        withdrawn: bool

    class Directory(ABC):        # what the installation knows, as it is stored now
        def find(self, issuer: str, outside_id: str) -> tuple[Identity, Subject] | None: ...

    class Reason(Enum):          # MISSING, REFUSED, WRONG_ISSUER, NOT_YET_VALID, EXPIRED,
                                 # UNKNOWN, WITHDRAWN, INACTIVE, OTHER_KIND
    class NotSignedIn:           # final, frozen, slots
        reason: Reason

    class Actor:                 # final, frozen, slots
        subject_id: UUID
        kind: ActorKind
        identity_id: UUID
        evidence_id: str
        valid_until: datetime

    class Entry[E]:              # final, frozen, slots
        issuer: str
        def __init__(self, verifier: Verifier[E], directory: Directory) -> None: ...
        def actor(self, evidence: E | None, now: datetime) -> Accepted[Actor] | Rejected[NotSignedIn]: ...

## Who acts

`actor` asks in this order, and the first that fails is the one reason given.

| | Asked | Otherwise `Rejected((NotSignedIn(reason),))` | Case |
|---|---|---|---|
| 1 | there is evidence: not `None` | `MISSING` | C01, C04 |
| 2 | the verifier accepts it | `REFUSED`: forged, or without something that `Verified` needs | C01, C03 |
| 3 | it is of the issuer of this entry | `WRONG_ISSUER` | C01 |
| 4 | `valid_from <= now` | `NOT_YET_VALID` | C01 |
| 5 | `now < valid_until` | `EXPIRED` | C01 |
| 6 | the directory gives an identity with exactly this issuer and outside ID, and the subject of that identity | `UNKNOWN`: nobody is made on the way | C02, C07 |
| 7 | the identity isn't withdrawn | `WITHDRAWN` | C02 |
| 8 | the subject is active | `INACTIVE` | C02 |
| 9 | the subject is of the kind that the evidence says | `OTHER_KIND` | C02 |

- **For the caller there is one answer: not signed in.** The reason is for the refusal record (K16a).
- The directory isn't asked before 1 to 5 hold, so a stranger learns nothing about who is known.
- Texts are compared exactly: `ADA` isn't `ada`, also if the directory thinks so.
- The core allows no difference between clocks. A verifier that does says an earlier `valid_from`.
- What else the verifier knows about a refusal stays with it, since it could hold evidence.
- If a verifier or a directory raises, for instance without a connection, that exception goes on and
  there is no actor.

## A wrong program

| Rule | Otherwise `DefinitionError` |
|---|---|
| an entry gets a `Verifier`, and a `Directory` | `verifier: must be a Verifier`, `directory: must be a Directory` |
| the issuer is one line of text; it is read once, when the entry is made | `verifier.issuer: must be one line of at most 512 characters` |
| `now` is accepted by `DateTimeField()` | `now: must be a datetime in UTC` |
| `verify` answers `Rejected`, or `Accepted` with a `Verified` | `verifier: must answer with a Verified` |
| `find` answers `None`, or exactly a pair | `directory: must answer with an Identity and its Subject` |
| the ID of a subject and both of an identity: `ID.validate` accepts them (K06b) | `subject.id: must be a UUID`; `identity.id`, `identity.subject_id` alike |
| both texts of an identity, as in `Verified` | `identity.issuer: must be one line of at most 512 characters`; `identity.outside_id` alike |
| the kind is an `ActorKind`, not its text | `subject.kind: must be an ActorKind` |
| yes or no is a `bool`: `"false"` would count as true | `subject.active: must be a bool`; `identity.withdrawn` alike |
| an actor is made by an entry, not by its class | `actor: must be made by Entry.actor` |
| an actor isn't copied, pickled or put in a job | `actor: must not be stored or copied` |

- `Actor(subject_id=...)` and `dataclasses.replace(actor, ...)` end in Python's own `TypeError`: the
  class takes nothing. `copy.replace` of Python 3.13 too.
- `repr` of an actor gives its kind and the ID of its subject: `Actor(user 0000...0001)`. The ID of the
  evidence isn't shown. An entry shows neither its verifier nor its directory.
- Two actors are equal by all five things.

## From outside

A verifier makes a `Verified` with `record_from(Verified, claims)`, and may return a refusal as it is.
So wrong claims, such as an empty name, give `REFUSED` and never an exception. Claims that the core
doesn't know, a role or a tenant, are an `UnknownField`: a verifier hands over only the six.

**What an actor doesn't say:** whether it still holds later. It holds at `now`. `identity_id`,
`subject_id`, `kind` and `valid_until` are there so that K16b can ask again after a wait.

**Who may make an entry** isn't decided here. A module that makes one with a verifier of its own makes
its own actors. Which verifier serves which entry is said by the host, and checked at assembly (K19).

## For the type checkers

`E` is only taken and never given. So an entry for `Badge` takes a special badge, and never passes for
one that takes any `object`. Both type checkers refuse other evidence, also with the entry made in the
same line and in a generic function `enter[E](way: Entry[E], evidence: E)`.

## Depends on

K04 and K05 for `Verified`, K01.1, K01.6, K01.8, and `ID` of K06b. Standard library only.

## Outside

- Sign-in, passwords, tokens, keys, seals and second factors: the host's.
- Correlation, delegation (K11b), tenants and membership (K12a), rights (K13a).
- Keeping subjects and identities, and that a pair has one identity that isn't withdrawn: no row yet,
  see section 7 of K11.0. Here the directory is made up by the test.
- Asking again after a lock (K16b); the refusal record and the answer to the caller (K16a).
- Names with underscores of Python, such as `__setstate__` (TRUST 4).

## Tests

`tests/units/test_actor.py`, `tests/typing_actor.py`, `tests/refused/actor_wrong.py`. The verifier is
synthetic: badges with a seal, for people and for programs. The clock is a fixed moment.

| Must succeed | |
|---|---|
| S1 | a person and a program by the same entry: two actors, each with its own kind and all five things right |
| S2 | exactly at `valid_from`, and one microsecond before `valid_until` |
| S3 | two issuers that use the same outside ID: two entries, two subjects |
| S4 | two identities of one subject: the same `subject_id`, another `identity_id` |
| S5 | the same evidence twice: equal actors, with one hash |
| S6 | `assert_fixed` for the actor, `NotSignedIn`, `Forged`, `Subject`, `Identity` |
| S7 | a verifier whose issuer changes later: the entry keeps the first |

| Must refuse | |
|---|---|
| R1 | no evidence: `MISSING`, and neither verifier nor directory is asked |
| R2 | a wrong seal, an empty outside ID, a moment without a zone, a kind as text: `REFUSED` |
| R3 | a good badge of another issuer: `WRONG_ISSUER` |
| R4 | one microsecond before `valid_from`; exactly at `valid_until`; `valid_until` before `valid_from` |
| R5 | an unknown outside ID, the same in capitals from a directory that ignores them, an identity with another subject, and an empty directory: `UNKNOWN`, and nothing is made |
| R6 | `WITHDRAWN`, `INACTIVE`, and `OTHER_KIND` both ways |
| R7 | the order: evidence with several things wrong gives the first; the directory isn't asked before 6 |
| R8 | every row of "A wrong program", with its exact text |
| R9 | an actor from its class, with and without values, by `replace`, `copy`, `deepcopy` and `pickle`; on 3.13 `copy.replace` too |
| R10 | the evidence and its ID are in no `repr` of actor, entry, `Verified` or refusal, and in none of our messages |
| R11 | an exception of the verifier, and of the directory: it goes on, and there is no actor |
| R12 | both type checkers: other evidence, with the entry made before or in the same line, and through `enter`; `Entry[object]`, `Entry[Badge | str]` and `Verifier[object]` for a badge; `Entry[str](BadgeVerifier(), ...)`; no `now`; `.value` before asking which answer it is; an ID or a `Subject` for an `Actor`; `Actor(subject_id=...)`; an assignment to `kind`; `kind="user"` for a `Subject` |

`Actor()` without values passes both type checkers, as `Snapshot()` does, and is refused when it runs.

## Test impact

- New: the three files above. No existing test changes its expectation.
- Gates: one module in `tools/architecture.py`, one file in `TYPED`, and `actor.py` among the files of the
  declaration check, since it declares a record. Nothing is weakened.

## Accepted when

The row K11a of [the queue](kernel-plan/WORK.md) holds, the tests failed first, Gate B of
[DELIVERY.md](kernel-plan/DELIVERY.md) passes, and an independent review agrees.
