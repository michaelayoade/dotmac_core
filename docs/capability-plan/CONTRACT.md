# P4.1 · Contract of the calendar decision

[Capability plan](README.md) · [Settings](../domain-plan/SETTINGS.md) · [Kernel queue](../kernel-plan/WORK.md) · [Access](../K11.0-access.md)

**Design on paper.** Three review rounds; what they left open is decided in [DEC-011](../engineering/DECISIONS.md) and applied here. No code or module follows from it. Base: main at `4ba0519`.

- **†** rests on a draft or a row in review: K07b (`89c8e60`), K12a (`afeb6ad`), K19a and K19b (`108e791`).
- **‡** rests on a design that is accepted and has no code: K08b (`01696b9`), K10a (`33e4a39`), K17a (`9a810fe`).

**In short.** A setting is an ordinary record of the module, kept per tenant. The customer's administrator writes it, and the module picks the version in force. The Kernel needs no settings store. Four things are for [the coordinator](#for-the-coordinator).

## 1. Who owns which fact

Module `decision` records which date a nominated day got in one target month. Module `tag`, optional, adds one text †‡. The library is `dotmac_month_days` (CAL-01.S revision 2), by `length_of_month` and `place_day`. Outside: correcting a placement, payment terms, holidays, money and any country.

| Fact | Owner and only writer | Others |
|---|---|---|
| Length of a month, and where a missing day goes | the library | nobody repeats a limit or a rule of it |
| Which policy holds, and from when | the customer's administrator, by the module's operations | the host can't set it, the operator can't override it |
| Which version is in force; the recorded placement | module `decision` | others read the placement and work nothing out |
| Who, when, which operation; tenant, ID, version | the Kernel | no module and no request says them |
| Rights, installed versions, clock, **the current series** | the host | no policy |

**Series.** A UUID that the host binds at assembly, beside the clock, and keeps *outside* the database. After every restore it binds a new one. So "before" and "after" can be told apart (section 7).

## 2. Records and field requirements

A **business record** is a record of one of these DocTypes. What the Kernel keeps of a refusal (R in K11.0) is called a **refusal note** here. All links go to a business record of the same tenant. No field has a silent default.

| Record and field | Kind | From |
|---|---|---|
| **`decision.schedule`**: `edits` | **one for each tenant.** Whole number from 1 | the module: plus 1 at every change of the versions |
| **`decision.policy`** | one record is one version, **never changed** | |
| `schedule`; `number` | link; whole number from 1 | the module; the number is the new `edits` |
| `starts` | date, the first of a month, unique in the tenant | the administrator |
| `ends` | the same, not included, or null. Null is said, and means "until the next version starts" | the administrator |
| `missing` | choice of `MissingDay` | the administrator |
| **`decision.placement`** | **never changed** or deleted by this contract | |
| `year`, `month`, `day` | `IntegerField()`, 64 bits | the request |
| `outcome`, `on` | choice `EXACT`, `MOVED`, `OMITTED`; date, null exactly when `OMITTED` | the library's answer |
| `policy`; `policy_number`, `missing` | link; copies, **restricted fields** (section 5) | the module |
| `library` | text, 1 to 100 characters: name and version | the installed package |
| `tag.text` †‡ | text, 1 to 40 characters, or null; null when left out | the request, where `tag` is on |

"One for each tenant" and "unique" are held by the module's own migration, in its own tables (K09b).

## 3. Operations

All work in one tenant. A command takes a request ID, and in its request **`series`: the one in which this request was first made**, the same on every repetition. `expected` is the `edits` that the administrator saw, or null for "no schedule yet".

| Operation | Request, beside `series` | Result | Writes |
|---|---|---|---|
| `place` | `year`, `month`, `day`, added fields †‡ | **the placement** | it, and event `decision.placed` |
| `activate` | `expected`, `starts`, `ends`, `missing` | **the new version**, not the schedule | both |
| `withdraw` | `expected`, ID **and version** of the policy record | **the ID and version that were sent**, also on a replay (C42) | deletes it; the schedule |
| `preview`, a query | `year`, `month`, `day`, and a proposed `starts`, `ends`, `missing`; no `series` | a typed answer, not kept: `outcome`, `on`, and `by`, `PROPOSED` or `EXISTING` | no business record, audit entry, event or key |
| `series`, a query | – | the host's current series | as `preview` |

- A result is in the actor's view of today, also on a replay (C38); without the right to see it, ID and version only (C17). The result's record, or for a deletion the one named, is the *first target* of C39. His lines alone tell his reach (step 1 below), so a version that was withdrawn since is no lost reach.
- Inside `place` is a pure function, `decide(request, version)`. P4.2 can prove it alone.
- The event holds the placement's ID, the series, year, month, outcome and date. No policy, tag or person.

**The order,** the only one; every table below follows it. The first step that fails gives the answer.

1. **Who he is, the tenant, his right and his reach, as they are now** (K11.0:170). No right: `NotAllowed`. No business record of this module has an owner link, so his lines alone tell his reach: `all`, or with only `own` nothing, and then `NotFound` (C18, C21). It is the same for a new request, a changed repetition, an unknown earlier key and a `preview`, with or without a fault in the input. K13b and K16b have to show it. One exception, C42: who repeats exactly his own `withdraw` gets back the ID and version that he sent.
2. **The request's fields,** all at once, by the Kernel: missing, null, text, `True`, an unknown name, or beyond 64 bits (`TooSmall`, `TooLarge` of K01.2; the library never sees such a number).
3. **A known key,** by the Kernel: the recorded result (C38), or `Conflict` for another request (C41).
4. **An unknown key of an earlier series:** refused for good.
5. **Faults of the input that rest on no business record:** year, month and day by the library; `NotFirstOfMonth`, `EndsBeforeStart`. The library's fault never depends on the policy (tried for 5,628 requests), so the module asks with any of the three.
6. **The business records:** the schedule and its versions; then `place_day` with the `missing` in force.

`preview` has no key and no series, so it skips 3 and 4. Step 1 is judged again in the transaction.

## 4. The policy

**The first day of the target month decides which version governs.** It follows from the request, and needs no clock or time zone. With FORWARD the target month still decides. That is a choice of this fixture; a real capability asks its customers (SETTINGS.md:15).

**Invariant: for one tenant and one month at most one version is in force.** It is in force from `starts` until `ends`, or, when `ends` is null, until the next version starts.

| A new version | Otherwise |
|---|---|
| doesn't start where another one starts, nor inside one with an `ends`; if it has an `ends` itself, no other one starts between its own `starts` and `ends` | `Overlaps` |
| that cuts an open version starts after the current month, in UTC, by the host's `Clock` (K11a), which the module gets when it is made | `StartNotAhead` |
| in a month that nothing covers may start in the past: nothing was decided there (SETTINGS.md case C) | |

`withdraw` takes a version that hasn't started (`AlreadyStarted`) and that no placement points to (`Conflict`, C31).

**Two changes at once.** A unique number isn't enough: while A prepares a version, B may replace the last one by a longer one. So each change reads the schedule first, then the versions, and saves the schedule with `edits` plus 1. Of two, one wins (K10c); the other gets `Conflict` and writes no business record, audit entry, event or key, only a refusal note is kept. If there is no schedule yet, the one-for-each-tenant rule lets one win.

**Two reads are enough:** the last version that starts up to a month, and the first one after it. They gave the same answer as all versions for 266,280 edits in a throwaway model.

`place` doesn't save the schedule: if a change commits meanwhile, either order is right, and the version that was read is recorded. A placement keeps its version, also when a later one ends that version earlier. Audit says who changed what and when, and hides dates and numbers ‡, so the versions themselves are the history.

## 5. Rights, and what an answer tells

| Right offered | For | Its operation touches |
|---|---|---|
| `decision.placement.place` | operator, or a service with a delegation | reads schedule and versions; creates a placement |
| `decision.policy.activate`, `.withdraw` | the customer's administrator; `preview` goes with the first | reads and writes schedule and versions |
| `see` on placement, policy, schedule | who needs it | – |

**No right to create, change or delete a placement, or to change a policy, is offered,** so nobody has one, a super administrator included (C14). The query `series` goes with every command.

**Two views, judged today, in this transaction, for all records of the tenant.** Neither includes the other.

- **Policy view:** his lines show `starts`, `ends`, `missing` and `number` of `decision.policy`. A part of it counts as none.
- **Placement view:** his lines let him see `decision.placement`.

| Step | Situation, for who passed step 1 | With the view | Without |
|---|---|---|---|
| 2, 5 | a fault of the input, in `preview` too | the fault | **the same fault** |
| 3, 4 | *Placement view* for `place`, *policy view* for the others: another request under a known key; an unknown one of an earlier series | `Conflict`; `EarlierSeries` | **`Conflict` for both** |
| 6 | *Policy view.* `place`: no version for this month | `NoPolicy` | **`Conflict`** |
| 6 | *Policy view.* `activate`, `withdraw`: `Overlaps`, `StartNotAhead`, `AlreadyStarted` | the fault | **`Conflict`** |
| 6 | *Placement view.* `withdraw`: a placement points to the version | `Conflict`, naming it | **`Conflict`** |
| 6 | *Policy view.* `preview`, **whatever the answer would be**, `EXISTING` and success included | the answer | **`Conflict`** |
| 6 | `expected` is out of date, or another change came first | `Conflict` | **`Conflict`** |
| – | It succeeds, or he repeats exactly his own request | the result | the same, fields by his lines; `policy_number` and `missing` only if a line names them; the link as "set, not visible" (C25) |

**Tried** in a throwaway model of this order: `place`, `activate` and `withdraw`; no right, reach `own`, reach `all` without and with the view; a new key, completed with the same or with changed contents, unknown earlier; no fault, a fault at step 2, a wrong day or date at step 5; a policy that allows or refuses. That makes 240 combinations; a completed request with a fault can't exist. Without the view, a changed repetition and an unknown earlier request always got the same answer. With no right or only `own`, every request did, but for C42. The order before this one failed for reach `own`: in 12 situations the unknown earlier request got another answer. What still tells is the exact repetition, below.

These are the rules of C28, C31 and C35; the refusal note has the reason. A customer who wants operators to read it gives them the view.

**What can't be hidden,** in the words of K11.0:170–174. The host approves it with the right:

- Success tells that the month has a policy, and for a missing day what it does.
- Whoever repeats his own request gets its result, at least ID and version, so he learns that it was done; for his own `withdraw` also when his reach is `own` (C42). `Conflict` for something new under his own old key, in the current series, tells the same. Another actor's key tells nothing (C40).
- A `withdraw` that is refused though everything he can see is in order tells that something points there; an `activate`, that somebody was first.
- `series` tells that the installation was restored.

Other answers: K11.0 section 5 for sign-in, rights and tenants; `UnknownField(name)` for `missing` or `outcome` in the request, or a tag where `tag` is absent; `Unavailable`, rolled back, for `CalendarTypeError` or an answer that the module doesn't know. A refusal writes no business record, audit entry, event or completed key; the Kernel keeps the refusal note, outside the transaction ‡.

## 6. Failure and recovery

| What happens | Afterwards | Recovery |
|---|---|---|
| Stopped before the commit, at any write | no business record, audit entry, event or key | the same key |
| Answer lost, or commit `Unconfirmed` ‡ | one placement or none | the same key finds out |
| Two equal requests at once | one placement, one event | both get it |
| Right withdrawn while waiting, or before a retry | no business record, audit entry, event or key is added, nothing shown (C36, C39); a refusal note is kept | – |
| No worker, or a module switched off | records and pending events are kept | delivery later, same event ID |
| Restore of an older backup | no command is taken | section 7 |

## 7. After a restore

The module offers no recovery command (DEC-011).

1. **No command is taken, a repetition included, until the host's authorised recovery says so.** Everybody gets `Unavailable`. The host binds a new series first.
2. **What the backup has, stays:** a known key gives its recorded result.
3. **An unknown request of an earlier series is refused for good,** never answered anew.
4. **What the backup lost comes back only from surviving evidence** that the host holds, and with its original identities: IDs, numbers, keys, series. Nothing is worked out again.
5. **What no evidence shows stays unknown, and is said to be.** The module can't see that a caller put the current series on an old request, or that the host kept the old one.

Handed to K09d and K12d, which specify how the host's recovery writes this, and to K19d and P4.4, which prove it. P4.2 claims nothing about it. **They must pass these cases:**

| Case | Start | Must hold |
|---|---|---|
| **June and August** | North's backup of 1 June. On 5 June key `n2` places 31 September: 30 September, version 1. On 10 June OMIT is activated from July. Restore on 5 August | `n2` gives 30 September if evidence brought it back, else it is refused. Never `OMITTED`, and no second event under another ID |
| **Two restores in a row** | The same backup twice. A command that was done after the first restore is repeated after the second; its `expected` fits again, also when it is null | refused with a refusal note, and no business record, audit entry, event or key written, unless evidence brought its key back. The first recovery doesn't count for the second |
| **A backup from before the schedule** | The tenant has no schedule, version or placement in it; a receipt names a version's ID | no command before the recovery. The version comes back under that same ID and number, or it stays unknown, and so does what rests on it |

## 8. Two customers, one build

North and South are tenants of **one assembly** †‡. Dates are invented; the library gave the answers. The actors have both views, but for row 6.

| Tenant | Activated by its own administrator on | Number | `starts` | `ends` | `missing` |
|---|---|---|---|---|---|
| North | 5 January; 10 June 2026 | 1; 2 | 1 January; 1 July 2026 | null; null | BACKWARD; OMIT |
| South | 5 January; 10 April 2026 | 1; 2 | 1 February; 1 June 2026 | 1 May; null | FORWARD; OMIT |

| # | Who asks what | Answer |
|---|---|---|
| 1 | 31 February 2026, on 20 February, key `n1`; South the same | North 28 February, South 1 March, `MOVED`, each by its own version 1 |
| 2 | North, 31 September, on 5 June, key `n2`; a new request on 20 June | `MOVED`, 30 September, version 1; then `OMITTED`, version 2 |
| 3 | **Old decision:** `n1` and `n2` again, on 1 July | as recorded, version 1 |
| 4 | **Missing setting:** South, 31 May 2026 | `NoPolicy`, though 31 May exists. No fallback |
| 5 | South's administrator, on 3 June, fills it: 1 May to 1 June, BACKWARD. Row 4 again | version 3; `EXACT`, 31 May |
| 6 | Row 4 by an operator without the policy view; the same with day 0 | `Conflict`; `DayOutOfRange`, as in every month |
| 7 | **Unauthorised:** an operator sends `missing` with `place`, or calls `activate` | `UnknownField(missing)`; `NotAllowed` |
| 8 | South, on 10 March, a version from 1 April. North, on 10 June, one from 1 June | `Overlaps`; `StartNotAhead` |
| 9 | On 20 June the operator's reach has become `own`. He sends `n2` with day 30, an unknown key of an earlier series, and a new request; each again with day 0 | `NotFound`, six times |

## 9. Cases A to H, and three more

| Case | Met by |
|---|---|
| A, B | Two assemblies †‡, each with its own administrator and version 1. `EXACT` under every policy; FORWARD keeps the source month |
| C, D | Sections 3 and 5; K11.0 C09, C11, C14, C15, C18, C33, C39 |
| E, H | Sections 4 and 6. `decision` imports the Kernel, the library and Python, nothing else |
| F | `tag` in one assembly †‡; a "duplicate owner" is two modules named `decision` † |
| G | Row 3 for a changed policy, section 6 for pending work, section 7 for a restore. "Never recomputes" holds: what isn't recorded is refused |
| **CT1**, new | Two tenants in **one** assembly with different policies at the same time, interleaved |
| **CT2**, new | The administrator's side: gap, overlap, late start, no right, two first activations, and withdraw plus activate against activate |
| **CT3**, new | A **super administrator** tries the general create, patch and delete on a placement and a policy. All refused (C14), each with a refusal note; no business record, audit entry, event or key written |

## 10. Contradictions in the plan

1. **Who sets the policy — resolved in the documentation.** The customer's administrator owns scoped policy versions and effective periods and activates them through this module's authorised operations, as DEC-001 and [customer-managed settings](../domain-plan/SETTINGS.md) require. The host selects qualified assets and supported mechanisms, binds providers and grants, and supplies trusted context; it cannot choose or activate live business policy. The owner table and proposed input in [the capability overview](README.md), and the scope and F2 entry in [the feature catalogue](../product-line/FEATURES.md), now state this consistently.
2. **Selection versus setup — resolved in the documentation.** The binding-time explanation, fixture selection and V4 in [VARIABILITY.md](../product-line/VARIABILITY.md), and the inventory and pilot in [PRODUCTION.md](../product-line/PRODUCTION.md), distinguish selecting supported mechanisms from activating business settings. `missingDay` in a synthetic selection names what the test's administrator activates. The selection and build cannot write or authorise a customer's policy; a supported policy change still needs no rebuild.
3. **An omission.** `kernel-plan/TESTS.md`:14 gives module `separate` a setting; nothing says where it is kept.

## For the coordinator

Findings, no changes of the queue. `sample` is made up.

| | Requirement | Minimal example | Row; does it widen? | Principles |
|---|---|---|---|---|
| **A** | A handler finds a record by a bounded condition, in its own transaction and tenant, judged by the operation's approved `uses` | `sample.open` needs the `sample.limit` that holds today; the request names none, and the caller may not see limits | K09c, handed out by K16b. **Yes, both** | CP04, CP06, DP07 |
| **B** | A `use` may name the module's own records, for one operation, without offering a right that a role could hold | `sample.count` stores its result; nobody can call a general create | K13a. No, but K11.0:79 says "records of **others**" and :210 builds a `Use` on a right. The reviewer of K11.0 has to agree to the wider reading | CP02, CP03 |
| **C** | A handler can ask whether the actor's lines show given fields of a DocType for all records, and can refuse with `Conflict` and a private reason. No duty to mark faults | `sample.open` fails on a hidden limit | K13b answers, K16a carries it. No: C28 and C35 | CP02, CP07 |
| **D** | The private reason of such a refusal is kept. Whether *every* fault of an operation is, is still to be decided | the same | K16a the form, K17b keeps it ‡. No for C28, which asks for it. Yes for every fault | CP08, DP03 |

**A as text, a proposal to the owner.** Added words in bold; the other cells stay. C16 refuses an undeclared read already.

| Row, column | Now | Proposed |
|---|---|---|
| K09c, must succeed | Load, save, update and remove a scoped snapshot. A fresh session reads the same typed data | Load, save, update and remove a scoped snapshot. **Find the one whose ordered field is greatest up to a typed value, or least above it, or learn that there is none.** A fresh session reads the same typed data |
| K09c, must refuse | Stale write, duplicate key, wrong tenant and corrupted payload produce explicit failures | Stale write, duplicate key, **a tie,** wrong tenant and corrupted payload produce explicit failures |
| K16b, must succeed | Authorise before invocation, recheck after lock, and execute one effect in one unit of work | Authorise before invocation, recheck after lock, **let the handler load and find,** and execute one effect in one unit of work |

An ordered field is a whole number, decimal, date or moment that can't be null; both type checkers refuse a value of another type. Here it is `starts`, and `edits` to find the schedule.

**The alternative: read all versions.** Simpler for the handler, and it sees an overlap that a wrong backfill stored. It needs a way to enumerate, which K09c hasn't either, and its cost is linear: every placement reads every version. It needs no fixed ceiling.

**Waits for P4.2** †‡: added fields in a module's own request. K04 `extended` and K05 `record_from` alone did it in memory; the checks of K13b, and handing the module the extended schema, are still to be shown.
