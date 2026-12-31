# P4.1 · Contract of the calendar decision

[Capability plan](README.md) · [Settings](../domain-plan/SETTINGS.md) · [Kernel queue](../kernel-plan/WORK.md) · [Access](../K11.0-access.md)

**Design on paper, third version, not accepted.** No code or module follows from it. Base: main at `6ea1201`.

| Mark | What stands on it |
|---|---|
| **†** | a draft or a row in review: K07b (`89c8e60`), K12a (`afeb6ad`), K19a and K19b (`108e791`) |
| **‡** | a design that is accepted and has no code: K08b (`01696b9`, DEC-010), K10a (`33e4a39`), K17a (`9a810fe`) |

If one of them changes, look again at the marked lines. K11.0 is an accepted contract; its cases from K12b on have no code either.

**In short.** A setting is an ordinary record of the module, kept per tenant. The customer's administrator writes it by an operation of the module, and the module picks the version in force in the same transaction. The Kernel needs no settings store. Four things are for the coordinator, on [the last page](#for-the-coordinator).

## 1. Who owns which fact

Module `decision` records which date a nominated day got in one target month. Module `tag`, optional, adds one text †. The library is `dotmac_month_days` (CAL-01.S revision 2), by `length_of_month` and `place_day`. Outside: correcting a placement, payment terms, holidays, money and any country.

| Fact | Owner and only writer | Others |
|---|---|---|
| Length of a month, and where a missing day goes | the library | nobody repeats a limit or a rule of it |
| Which policy holds, and from when | the customer's administrator, by the module's operations | the host can't set it, the operator can't override it |
| At most one version in force; which one it is | module `decision` | |
| The recorded placement | module `decision`, by `place` and `settle` | others read it and work nothing out |
| Who, when, which operation; tenant, ID, version | the Kernel | no module and no request says them |
| Rights, installed versions, clock, **the current series** | the host | no policy |

**Series.** A UUID that the host binds at assembly, beside the clock, and keeps *outside* the database. It gives a new one after every restore, and that is how module and callers can tell "before" from "after" (section 7).

## 2. Records and field requirements

All links go to a record of the same tenant. No field has a silent default.

| Record and field | Kind | From |
|---|---|---|
| **`decision.schedule`** | **one for each tenant** | |
| `edits` | whole number from 0 | the module: **plus 1 at every change of the versions** |
| `series` | UUID or null | the series for which it was opened |
| `evidence` | text, 1 to 500 characters | the last opening |
| **`decision.policy`** | one record is one version, **never changed** | |
| `schedule` | link | the module |
| `number` | whole number from 1 | the new `edits`, so never given out twice |
| `starts` | date, the first of a month, unique in the tenant | the administrator |
| `ends` | the same, not included, or null. Null is said, and means "until the next version starts" | the administrator |
| `missing` | choice of `MissingDay` | the administrator |
| `evidence` | text as above, or null | only when reinstated |
| **`decision.placement`** | **never changed** or deleted by this contract | |
| `year`, `month`, `day` | `IntegerField()`, 64 bits | the request |
| `series` | UUID | the request |
| `outcome`, `on` | choice `EXACT`, `MOVED`, `OMITTED`; date, null exactly when `OMITTED` | the library's answer |
| `policy`; `policy_number`, `missing` | link; copies, **restricted fields** (section 5) | the module |
| `library` | text, 1 to 100 characters: name and version | the installed package |
| `former`, `evidence` | UUID, unique in the tenant; text. Both null, but for a settled one | `settle` |
| `tag.text` † | text, 1 to 40 characters, or null; null when left out | the request, where `tag` is on |

"One for each tenant" and "unique" are held by the module's own migration, in its own tables (K09b).

## 3. Operations

All work in one tenant. A command takes a request ID beside the request. `expected` is the `edits` that the administrator saw, or null for "no schedule yet".

| Operation | Request | Result | Writes |
|---|---|---|---|
| `place` | `year`, `month`, `day`, `series`, added fields † | **the placement** | it, and event `decision.placed` |
| `activate` | `expected`, `starts`, `ends`, `missing` | **the new version**, not the schedule | both |
| `withdraw` | `expected`, ID **and version** of the policy record | **the ID and version that were sent**, also on a replay (C42) | deletes it; the schedule |
| `reinstate` / `strike` | as `activate` / `withdraw`, and `evidence` for the first | as these | as these |
| `settle` | section 7 | the placement | it, and an event if one is due |
| `open` | `expected`, `evidence` | the schedule | it |
| `preview`, a query | `year`, `month`, `day`, and a proposed `starts`, `ends`, `missing` | a record without a DocType: `outcome`, `on`, and `by`, `PROPOSED` or `EXISTING` | nothing: no key, event or audit |
| `series`, a query | – | the host's current series | nothing |

- A result is in the actor's view of today, also on a replay (C38); without the right to see it, ID and version only (C17). The result's record, or for a deletion the one named, is the *first target* of C39.
- Inside `place` is a pure function, `decide(request, version)`. P4.2 can prove it alone.
- The event holds the placement's ID, `former`, `series`, year, month, outcome, date and `repeat`. No policy, tag or person.

**The order in `place`.** Steps 1 to 3 read no record of `decision`, so they tell nobody anything about a policy.

1. The request's fields, all at once, by the Kernel: missing, null, text, `True`, an unknown name, or beyond 64 bits (`TooSmall`, `TooLarge` of K01.2; the library never sees such a number).
2. Year, month and day, by the library. Which day is refused doesn't depend on the policy: `place_day` gives the same `Fault` for all three, tried for 5,628 requests. So the module asks once with any of them, and uses only a `Fault`.
3. `EarlierSeries`, if `series` isn't the host's current one.
4. The schedule and the version in force; then `place_day` with its `missing`.

## 4. The policy

**The first day of the target month decides which version governs.** It follows from the request, and needs no clock or time zone. With FORWARD the target month still decides. That is a choice of this fixture; a real capability asks its customers (SETTINGS.md:15).

**Invariant: for one tenant and one month at most one version is in force.** It is in force from `starts` until `ends`, or, when `ends` is null, until the next version starts.

| A new version | Otherwise |
|---|---|
| doesn't start where another one starts, nor inside one with an `ends`; if it has an `ends` itself, no other one starts before that | `Overlaps` |
| that cuts an open version starts after the current month, in UTC, by the host's `Clock` (K11a), which the module gets when it is made | `StartNotAhead` |
| in a month that nothing covers may start in the past: nothing was decided there (SETTINGS.md case C) | |

`withdraw` takes a version that hasn't started (`AlreadyStarted`) and that no placement points to (`Conflict`, by the link).

**Two changes at once.** A unique number isn't enough: while A prepares a version from July, B may withdraw the last one and activate a longer one. So each change reads the schedule first, then the versions, and saves the schedule with `edits` plus 1. Of two, one wins (K10c); the other gets `Conflict`, nothing written. If there is no schedule yet, the one-for-each-tenant rule lets one win.

**What has to be read** is bounded: the last version that starts up to a month, and the first one after it. For 2,536 sequences and 266,280 edits these two gave the same answer as all versions together (throwaway model, not kept).

`place` doesn't save the schedule. If a change commits meanwhile, either order is right, and the version that was read is recorded. A later version may end an open one before a month that already has placements; those keep theirs. Audit says who changed what and when, and hides dates and numbers ‡, so the versions themselves are the history.

## 5. Rights, and what an answer tells

| Right offered | For | Its operation touches |
|---|---|---|
| `decision.placement.place` | operator, or a service with a delegation | reads schedule and versions; creates a placement |
| `decision.policy.activate`, `.withdraw` | the customer's administrator; `preview` goes with the first, the query `series` with `place` | reads and writes schedule and versions |
| `decision.schedule.recover` | a role of its own: `reinstate`, `strike`, `settle`, `open` | the same, and creates a placement |
| `see` on placement, policy, schedule | who needs it | – |

**No right to create, change or delete a placement, or to change a policy, is offered,** so nobody has one, a super administrator included (C14).

**Full view** means: today, in this transaction, his lines show him, for all records, `starts`, `ends`, `missing` and `number` of `decision.policy` **and** `series` of `decision.schedule`. `see` on the record isn't enough, and part of it counts as none.

| Situation, for who has the right to the operation | With full view | Without |
|---|---|---|
| Steps 1 to 3 of `place`; `NotFirstOfMonth`, `EndsBeforeStart` | the fault | **the same fault** |
| It succeeds | the result | the same, fields by his lines; `policy_number` and `missing` only if a line names them; the link as "set, not visible" (C25) |
| `place`: no schedule, not opened, no version for this month | `NotOpen`, `NoPolicy` | **`Conflict`** |
| `activate`, `withdraw` and recovery: `NotOpen`, `AlreadyOpen`, `Overlaps`, `StartNotAhead`, `AlreadyStarted`, `DoesNotFit`, `AlreadyThere` | the fault | **`Conflict`** |
| Another change came first; a placement points to it | `Conflict` | **`Conflict`** |
| `preview`, **whatever the answer would be**, `EXISTING` and success included | the answer | **`Conflict`** |

- These are the rules of C28 and C35. The reason stands in the refusal record. A customer who wants operators to read it gives them the full view.
- **What success tells can't be hidden:** that the month has a policy, and for a missing day what that policy does. It is what `place` is for. The host approves this disclosure with the right.
- `series` tells only that the installation was restored, and nothing about a record.

Other answers: K11.0 section 5 for sign-in, rights and tenants; `UnknownField(name)` for `missing` or `outcome` in the request, or a tag where `tag` is absent; `Unavailable`, rolled back, for `CalendarTypeError` or an answer that the module doesn't know. A refusal writes no record, audit entry, event or completed key.

## 6. Failure and recovery

| What happens | Afterwards | Recovery |
|---|---|---|
| Stopped before the commit, at any write | nothing written | the same key |
| Answer lost, or commit `Unconfirmed` ‡ | one placement or none | the same key finds out |
| Two equal requests at once; same key with another day | one placement, one event; `Conflict` | – |
| Right withdrawn while waiting, or before a retry | nothing new, nothing shown (C36, C39) | – |
| No worker, or a module switched off | records and pending events are kept | delivery later, same event ID |
| New library version with another answer | old placements unchanged | qualify `decision` again |
| Restore of an older backup | section 7 | section 7 |

## 7. After a restore

What was committed after the backup is gone: versions, placements, completed keys. The module can't see that, and the database can't tell it. **This contract doesn't promise it back.** It promises that nothing is quietly decided anew.

| | |
|---|---|
| **The host holds the evidence** | the old database if it can be read, what the event sink received, callers' receipts, copies of the audit. It also binds a new series before it opens the application |
| **The module needs to know** | the current series, from the host. For each request the series in which it was *first* made, from the caller, who repeats it unchanged on every retry |
| **Recovery is open** | as long as the schedule's `series` isn't the current one, **or there is no schedule**. So a backup from before the schedule existed is held too, and so is a new tenant: his first step is `open` as well |

While recovery is open, `place`, `activate` and `withdraw` are refused (`NotOpen`). **`reinstate` and `strike` work only then** (`AlreadyOpen`): the first adds a lost version, also one that cuts an open version in the past; the second removes one that was withdrawn since, also if it has started. All other rules of section 4 hold. `reinstate` makes the schedule if there is none. `open` ends the recovery, with its evidence in words.

| A request comes again | Answer |
|---|---|
| Its key is in the backup | the recorded result, also during recovery: a known key is judged before the operation runs (K11.0 section 5, "Order") |
| Its key isn't, and it is of an earlier series | `EarlierSeries`, **now and later**: its first answer may have been lost. It is never answered anew |
| It is of the current series | a new request |

**`settle`** records such a lost answer from surviving evidence, during recovery or later. Request: `former` (the ID of the lost placement), its `series`, `year`, `month`, `day`, `outcome`, `on` and `library`, the ID of the version that governed it, `delivered` (`YES`, `NO`, `UNKNOWN`) and `evidence`. The module works the outcome out again under *that* version, whether or not it governs the month today, and refuses what differs (`DoesNotFit`); a `former` that is there already is `AlreadyThere`. The caller finds the placement by `former`; his old key stays refused, since no module writes the keys of the Kernel. Audit names who settled it, not who asked first.

**Delivery.** An event that was pending in the backup goes out with its old ID, so a receiver can see a repeat. For a settled placement: `YES`, no event; `NO`, an event; `UNKNOWN`, an event with `repeat: POSSIBLE`. All others say `repeat: NO`.

**What stays impossible.**

- To give back an answer for which no evidence survives. The request stays refused; asking anew, under the current series, is the caller's own decision. It gives a new decision, and the event shows the new series.
- To see that a caller put the current series on an old request, or that the host kept the old series after a restore. Then an old request can be answered anew. The host's recovery must refuse to open the application without a new series.

## 8. Two customers, one build

North and South are tenants of **one assembly** †. Dates are invented; the answers were run against the public library. Both were opened on 5 January 2026. The actors have the full view, but for row 6.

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
| 6 | Row 4 by an operator without the full view; the same with day 0 | `Conflict`; `DayOutOfRange`, as in every month |
| 7 | **Unauthorised:** an operator sends `missing` with `place`, or calls `activate` | `UnknownField(missing)`; `NotAllowed` |
| 8 | South, on 10 March, a version from 1 April. North, on 10 June, one from 1 June | `Overlaps`; `StartNotAhead` |
| 9 | **Restore**, on 5 August, of the backup of 1 June. North: `n1`; `n2` | 28 February as recorded; `EarlierSeries` |
| 10 | `reinstate` version 2, `settle` `n2` under version 1 as delivered, `open`. Then `n2`; a new request for 31 September | the settled placement says 30 September, and no second event goes out. `EarlierSeries`; `OMITTED` |

## 9. Cases A to H, and three more

| Case | Met by |
|---|---|
| A, B | Two assemblies †, each with its own administrator and version 1. `EXACT` under every policy; FORWARD keeps the source month |
| C, D | Sections 3 and 5; K11.0 C09, C11, C14, C15, C18, C33, C39 |
| E, H | Sections 4 and 6. `decision` imports the Kernel, the library and Python, nothing else |
| F | `tag` in one assembly †; a "duplicate owner" is two modules named `decision` † |
| G | Sections 6 and 7, rows 3, 9 and 10. **"Retrying never recomputes" holds for what the backup has; the rest is refused until settled.** K19d proves the Kernel's part with its own fixture: restored keys, audit and pending events. This module's part is P4.4 |
| **CT1**, new | Two tenants in **one** assembly with different policies at the same time, interleaved |
| **CT2**, new | The administrator's side: gap, overlap, late start, no right, two first openings, and withdraw plus activate against activate |
| **CT3**, new | A **super administrator** tries the general create, patch and delete on a placement and a policy. All refused, nothing written |

## 10. Contradictions in the plan

1. **Who sets the policy.** The host: `capability-plan/README.md`:13, :19; `FEATURES.md`:9, :16. The customer's administrator: `ROADMAP.md`:48, :162; `SETTINGS.md`:13; DEC-001. Taken: the administrator.
2. **Partial.** `VARIABILITY.md`:25, :50 and `PRODUCTION.md`:26 bind the policy in a selection; `VARIABILITY.md`:14 changes it without a rebuild. They fit if `missingDay` in a selection is only what the test's administrator activates.
3. **An omission.** `kernel-plan/TESTS.md`:14 gives module `separate` a setting; nothing says where it is kept. An ordinary record will do.

## For the coordinator

Findings, no changes of the queue. The examples use a made-up module `sample`.

| | Requirement | Minimal example | Row; does it widen? | Principles |
|---|---|---|---|---|
| **A** | A handler finds a record by a bounded condition, in its own transaction and tenant, judged by the operation's approved `uses` | `sample.open` needs the `sample.limit` that holds today; the request names none, and the caller may not see limits | K09c, handed out by K16b. **Yes, both** | CP04, CP06, DP07 |
| **B** | A `use` may name the module's own records, for one operation, without offering a right that a role could hold | `sample.count` stores its result; nobody can call a general create | K13a. No, but K11.0:79 says "records of **others**" and :210 builds a `Use` on a right. The reviewer of K11.0 has to agree to the wider reading | CP02, CP03 |
| **C** | A handler can ask whether the actor's lines show given fields of a DocType for all records, and can refuse with `Conflict` and a private reason. No duty to mark faults | `sample.open` fails on a hidden limit | K13b answers, K16a carries it. No: C28 and C35 | CP02, CP07 |
| **D** | The private reason of such a refusal is kept. Whether *every* fault of an operation is, is still to be decided | the same | K16a the form, K17b keeps it ‡. No for C28, which asks for it. Yes for every fault | CP08, DP03 |

**A as text, a proposal to the owner.** Added words in bold; nothing else in the two rows changes.

| Row, column | Now | Proposed |
|---|---|---|
| K09c, must succeed | Load, save, update and remove a scoped snapshot. A fresh session reads the same typed data | Load, save, update and remove a scoped snapshot. **Find the one with the greatest value of a named field up to a given value, or the least above it.** A fresh session reads the same typed data |
| K09c, must refuse | Stale write, duplicate key, wrong tenant and corrupted payload produce explicit failures | Stale write, duplicate key, wrong tenant, **a field without an order** and corrupted payload produce explicit failures |
| K16b, must succeed | Authorise before invocation, recheck after lock, and execute one effect in one unit of work | Authorise before invocation, recheck after lock, **let the handler load and find within its approved uses,** and execute one effect in one unit of work |
| K16b, must refuse | Revocation between check and lock, undeclared write, failed handler or second commit rolls back | Revocation between check and lock, undeclared **read or** write, failed handler or second commit rolls back |

**The alternative: load all versions.** It widens K09c as well, since that row loads by ID and has no list. Every placement would read every version the customer ever made, and it needs a limit, at which a customer is stopped by his own history. It does see an overlap that a wrong backfill stored; here the migration has to check that.

**No longer asked of the Kernel:** uniqueness (the module's migration, K09b); a save without changes (`edits`); the moment (the host's `Clock`); a count of restores (the host's series). **Waits for P4.2:** added fields in a module's own request. A first try in memory worked with K04 `extended` and K05 `record_from` alone; the checks of K13b on such a field, and the module being handed the extended schema, are still to be shown.
