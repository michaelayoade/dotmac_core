# P4.1 · Contract of the calendar decision

[Capability plan](README.md) · [Settings](../domain-plan/SETTINGS.md) · [Kernel queue](../kernel-plan/WORK.md) · [Access](../K11.0-access.md)

**Design on paper, second version, not accepted.** The first (`441f47f`) was rejected in review. No code or module follows from it. Base: `8e5eeb3`.
**†** rests on a draft or a row in review: K07b, K08b, K12a (`fc6c39b`), K19a, K19b (`108e791`). **‡** rests on K17a (`9a810fe`), whose design is accepted and has no code. If one changes, look again at those lines.

**In short.** A setting is an ordinary record of the module, kept per tenant. The customer's administrator writes it by an operation of the module, and the module picks the version in force in the same transaction. This needs no settings store in the Kernel. What it does need is on the last page, [For the coordinator](#for-the-coordinator).

## 1. Names

Module `decision` records which date a nominated day got in one target month. Module `tag`, optional, needs it and adds `tag.text` †. The library is `dotmac_month_days` (CAL-01.S revision 2), by `length_of_month` and `place_day`. Outside: correcting a placement, payment terms, holidays, schedules of work, money and any country.

## 2. One owner for each fact

| Fact | Owner and only writer | Others |
|---|---|---|
| Length of a month, and where a missing day goes | the library | nobody repeats a limit or a rule of it |
| Which policy holds, and from when | the customer's administrator, by the module's operations | the host can't set it, the operator can't override it |
| At most one version in force; which one it is | module `decision` | |
| The recorded placement | module `decision`, by `decision.place` alone | others read it and work nothing out |
| The tag text | module `tag` declares it, an authorised user fills it in at creation | it never changes the outcome |
| Who, when, which operation; tenant, ID, version | the Kernel | no module and no request says them |
| Which rights a module gets | the host at installation, later who may approve | not the module |

## 3. Records and field requirements

**`decision.schedule`**: one for each tenant. **Every change of its versions saves it too**, so two changes can't pass each other (section 5).

| Field | Kind | |
|---|---|---|
| `about` | choice with one member, `MISSING_DAY` | unique in the tenant |
| `last_number` | whole number from 0 | the last number given out; never goes down |
| `restore` | whole number from 0 | the count of restores when it was made or last confirmed (section 9) |

**`decision.policy`**: one record is one version, and it is **never changed**.

| Field | Kind | From |
|---|---|---|
| `schedule` | link to `decision.schedule` | the module |
| `number` | whole number from 1 | the module: `last_number` plus 1 |
| `starts` | date, the first of a month | the administrator |
| `ends` | date or null, the first of a month, not included. Null is said, and means "until the next version starts" | the administrator |
| `missing` | choice of `MissingDay`; no default | the administrator |

**`decision.placement`**: never changed or deleted by an operation of this contract.

| Field | Kind | From |
|---|---|---|
| `year`, `month`, `day` | `IntegerField()`, 64 bits | the request, as given |
| `outcome` | choice `EXACT`, `MOVED`, `OMITTED` | the class of the library's answer |
| `on` | date or null; null exactly when `OMITTED` | the library |
| `policy` | link to `decision.policy` | the module |
| `policy_number`, `missing` | copies of that version. **Restricted fields** (section 7) | the module |
| `library` | text, 1 to 100 characters: name and version | the installed package, read once |
| `tag.text` † | text of 1 to 40 characters, or null; null when left out | the request, where `tag` is on |

**`decision.repair`**: one for each repair, never changed: `kind` (`REINSTATED`, `STRUCK`, `CONFIRMED`), `number` or null, `restore`, `reason` (text, 1 to 500 characters).

## 4. Operations

All work in one tenant. The commands take a request ID beside the request. `expected` is the schedule's version that the administrator saw, or null for "there is none yet".

| Operation | Request | Writes | Faults of its own |
|---|---|---|---|
| `decision.place` | `year`, `month`, `day`, and added fields | a placement, event `decision.placed` | own input: `YearOutOfRange`, `MonthOutOfRange`, `DayOutOfRange`, `DayFromEndUnsettled`. About policies: `NoPolicy`, `PolicyUnclear`, `NotConfirmed` |
| `decision.activate` | `expected`, `starts`, `ends`, `missing` | a version, the schedule | own input: `NotFirstOfMonth`, `EndsBeforeStart`. About policies: `Overlaps`, `StartNotAhead`, `NotConfirmed` |
| `decision.withdraw` | `expected`, the version's ID | deletes it; the schedule | about policies: `AlreadyStarted`, `NotConfirmed` |
| `decision.reinstate`, `strike`, `confirm` | `expected`, `reason`, and the version or its ID | as the two above, and a repair (section 9) | own input: as `activate`. About policies: `Overlaps` |
| `decision.preview`, a query | see below | nothing: no key, event or audit | those of `place` and `activate` |

- **The result of a command is the record**, in the actor's view of today, also on a replay (C38). Without the right to see it: ID and version only (C17). `OMITTED` is a success.
- **Preview** (SETTINGS.md:14). Request: `year`, `month`, `day`, and a proposed `starts`, `ends`, `missing`. Result, a record without a DocType: `outcome`, `on`, and `by`, a choice `PROPOSED` or `EXISTING`. It runs the same rules and the same `decide` as the commands.
- Inside `place` is a pure function, `decide(request, versions)`, without Kernel or clock. P4.2 can prove it alone.
- `decision.placed` holds the placement's ID, year, month, outcome and date. No policy, tag or person.

**Which fault comes first in `place`.** (1) The request's fields, all at once, by the Kernel: missing, null, `True`, text, unknown name, and **a number beyond 64 bits: `TooSmall` or `TooLarge` of K01.2, never the library's fault**, although CAL-01 C12 to C14 answer such a number themselves. (2) Year, then month, by `length_of_month`: without a month no version can be looked up. (3) The version. (4) The day, by `place_day`. Day −1 to −28 is accepted, as the library does.

## 5. The policy

**Governing date: the first day of the target month.** It follows from the request, needs no clock and no time zone, and stays the same on every retry. With FORWARD the target month still decides. This is the choice of this fixture (SETTINGS.md:15 asks for one); a real capability has to ask its customers.

**Invariant: for one tenant and one month at most one version is in force.** A version is in force from `starts` until `ends`, or, when `ends` is null, until the next version starts.

| Rule, judged on all versions of the tenant | Otherwise |
|---|---|
| The new `starts` isn't that of another version, nor inside a version with an `ends`; no other version starts inside a new period with an `ends` | `Overlaps` |
| A start that cuts an open version lies after the current month, by the Kernel's moment in UTC | `StartNotAhead` |
| A start in a month that no version covers may lie in the past: nothing was decided there (SETTINGS.md case C) | |
| `withdraw`: the version hasn't started, and no placement points to it | `AlreadyStarted`; `Conflict` by the link |

**A unique number doesn't keep the invariant.** Version 2 runs April to June. A prepares 3 from July to September. B withdraws 2 and activates May to August. A commits: the numbers differ, and July has two. So the operation must hold the whole sequence:

| Step | Whose |
|---|---|
| Read the schedule first, then all its versions; judge the rules on these | module |
| Write or delete the version **and save the schedule with the version that was read**, also when nothing in it changes | module |
| Of two that save the same version of a record, one wins; the other gets `Conflict` with nothing written, or runs again as a whole | Kernel: K09c, K10c |
| **An empty sequence** has two forms. With a schedule (all versions withdrawn) the same step holds. Without one, two first activations both create it, and only a unique `about` lets one win | Kernel: item 1 of the last page |
| `PolicyUnclear` if a month still finds two, for example after a wrong backfill | module |

These rules were tried in a throwaway model, no code kept: 208,292 steps of `activate`, `withdraw` and `reinstate` never gave two versions in one month, nor changed by `activate` or `withdraw` who governs a month that has begun. In the interleaving above, and with two first activations, the second is refused.

`place` doesn't save the schedule. If a change commits meanwhile, either order is right, and the version that was read is the one recorded. A later version can end an open one before a month that already has placements: those keep theirs.

**Provenance.** The placement keeps the facts, the link, number and choice of the version, the library version and the outcome. Audit says who activated it and when, and hides dates and numbers ‡, so **the versions themselves are the history**. Of a withdrawn one, never used, only the deletion is kept.

## 6. What is trusted

| Input | Trusted for | Not for |
|---|---|---|
| Request | what is wanted | a policy, outcome, date, tenant or owner. Each is refused by name |
| Bound context † | actor, delegation, tenant | a right: judged at entry and again after the lock |
| Policy records | what the administrator chose, read in this transaction | being valid: two matches are refused |
| Library answer | the outcome, as the module itself called it | coming from a caller |
| Host | approved rights, installed versions, the clock | the customer's policy |

## 7. Rights, and what an answer may tell

| Right offered | Meant for | What the operation touches further on |
|---|---|---|
| `decision.placement.place` | operator, or a service with a delegation | reads schedule and versions; creates a placement |
| `decision.policy.activate` (also preview), `decision.policy.withdraw` | the customer's administrator | reads schedule and versions; writes both |
| `decision.schedule.reconcile` | a role of its own; not part of `activate` | the same, and creates a repair |
| `see` on placement, policy, schedule, repair | who needs it | – |

The module asks and the host approves. **No right to create, change or delete a placement, or to change a policy, is offered,** so nobody has one, a super administrator included (C14). No owner link: reach is `all`.

**Placing a day needs no right on policies. So `place` must not tell about them.** K11.0 C35 gives another record only through the actor's own view, and C28 answers a rule that fails on something hidden with `Conflict`.

| Fact | Told to |
|---|---|
| Faults about his own input | whoever has the right to the operation |
| `outcome` and `on` | whoever may see the placement. **For a missing day they show the policy's effect.** That is what the operation is for; the host approves this disclosure when it approves `place` |
| `policy_number`, `missing` | only a role line that names these restricted fields. The link: "set, not visible" without a right on the policy (C25) |
| Every fault "about policies" in section 4 | only an actor who may see `decision.policy`. **Everybody else gets `Conflict`,** without a reason; the refusal record has it (C28) |

So SETTINGS.md's "explicit missing-policy result" is always there: for the administrator in the answer, for others in the record of refusals. A customer who wants operators to read it gives them the right to see policies.

## 8. Which answer the caller gets

| Situation | Answer |
|---|---|
| Not signed in, no right, another tenant; `tenant` in the request † | K11.0 section 5; `NotWritable(tenant)` |
| `missing` or `outcome` in the request, or a tag where `tag` is absent | `UnknownField(name)` |
| A number missing, null, text, `True`, or beyond 64 bits | the field's own fault |
| Year, month or day that the library refuses | the fault of the same name; one table, checked for completeness by both type checkers |
| `CalendarTypeError`, or an answer that the module doesn't know | `Unavailable`, rolled back, reason private |
| Another change came first; a placement points to the version | `Conflict` (C31) |
| A fault about policies | itself, or `Conflict` (section 7) |

A refusal writes no placement, audit entry, event or completed key, so the same key works once the cause is gone.

## 9. Failure and recovery

| What happens | State afterwards | Recovery |
|---|---|---|
| Refused, or stopped before the commit at any write | nothing written, apart from a refusal record | the same key, after the cause is gone |
| Answer lost after the commit, or two equal requests at once | one placement, one event | the same key gives the recorded result; with another day `Conflict` |
| Two administrators change versions at once | one change | the other reads again and decides anew |
| Right withdrawn while waiting, or before a retry | nothing new, nothing shown (C36, C39) | – |
| No worker, or a module switched off | records and pending events are kept | delivery later, with the same event ID; switch on again |
| New library version with another answer | old placements unchanged | qualify `decision` again; nothing is recalculated |
| **Restore of an older backup** | below | below |

**After a restore, versions activated since the backup are gone,** and `activate` can't put back one that cut an open version in a past month. Without them `place` would decide by the wrong version, and nobody would see it.

1. **Hold.** The Kernel counts restores (item 9 of the last page). If that count isn't the schedule's `restore`, then `place`, `activate` and `withdraw` answer `NotConfirmed`. K11.0 C48 closes only access, and the notes propose that everybody may sign in while other data waits (`K11.0-notes-for-later-rows.md`:54).
2. **Repair**, by who has `reconcile`, with a reason each time. `reinstate` adds a lost version, also from a past month. `strike` removes one that was withdrawn since, also if it has started, but never one that a placement points to. All other rules of section 5 hold.
3. **`confirm`** sets `restore` to the current count, and `place` is open again.

- **What was decided stays.** Repair changes no placement. A placement in the backup keeps its version, and its key gives the recorded result, even before the repair, since a known key is judged before the operation runs (K11.0 section 5, "Order").
- **Limit.** A placement made after the backup is gone, and its key too. Its retry is a new request under the repaired versions. How much can be lost is the host's backup, not this contract.

## 10. Two customers, one build

North and South are tenants of **one assembly** †: same wheels, same hashes. Dates are invented; the answers were run against the public library. The actors here may see policies, but for row 7.

| Tenant | Activated by its own administrator on | Number | `starts` | `ends` | `missing` |
|---|---|---|---|---|---|
| North | 5 January 2026; 10 June 2026 | 1; 2 | 1 January; 1 July 2026 | null; null | BACKWARD; OMIT |
| South | 5 January 2026; 10 April 2026 | 1; 2 | 1 February; 1 June 2026 | 1 May; null | FORWARD; OMIT |

| # | Who asks what | Answer |
|---|---|---|
| 1 | North, 31 February 2026, on 20 February, key `n1`; South the same | `MOVED`: North 28 February, South 1 March, each by its own version 1 |
| 2 | North, 31 September 2026, after 10 June | `OMITTED`, no date, version 2 |
| 3 | **Old decision:** North, `n1` again, on 1 August | the same placement, 28 February, version 1 |
| 4 | North, 31 February 2026, a **new** key, on 1 August | `MOVED`, 28 February: February's policy is still version 1 |
| 5 | **Missing setting:** South, 31 May 2026 | `NoPolicy`, though 31 May exists. No fallback to another version or tenant |
| 6 | South's administrator, on 3 June, fills it: `starts` 1 May, `ends` 1 June, BACKWARD. Row 5 again | version 3; `EXACT`, 31 May |
| 7 | Row 5 by an operator who can't see policies | `Conflict`; the refusal record says `NoPolicy` |
| 8 | **Unauthorised:** an operator sends `missing` with `place`, or calls `activate` | `UnknownField(missing)`; `NotAllowed`. Nothing written |
| 9 | South, on 10 March, tries a version from 1 April. North, on 10 June, one from 1 June | `Overlaps`; `StartNotAhead` |
| 10 | **Restore**, on 5 August, of North's backup of 1 June: `n1`; then 31 September | the recorded 28 February; `NotConfirmed`. After `reinstate` from 1 July and `confirm`: `OMITTED` |

## 11. Cases A to H, and three more

| Case | Met by |
|---|---|
| A, B | Two assemblies †, each with its own administrator and version 1. `EXACT` under every policy; FORWARD keeps the source month |
| C | Sections 4 and 8. A missing port stops the start (C15); a missing policy is `NoPolicy` |
| D | Section 7; K11.0 C09, C11, C14, C18, C33, C39 |
| E | Sections 5 and 9 |
| F | `tag` in one assembly †; "duplicate owner" is two modules named `decision` † |
| G | Sections 5 and 9, rows 3, 4 and 10. "Future requests" are those for months that the new version governs |
| H | `decision` imports the Kernel, the library and Python. A second place that works out a last day fails review |
| **CT1**, new | Two tenants in **one** assembly with different policies at the same time, interleaved. G already changes a policy, but for one tenant; A varies it between assemblies |
| **CT2**, new | The administrator's side: gap, overlap, late start, no right, and two at once: two first activations, and withdraw plus activate against activate |
| **CT3**, new | A **super administrator** tries the general create, patch and delete on a placement and a policy, with a made-up outcome. All refused, nothing written |

## 12. What the Kernel must offer

**Where are settings kept?** In records of the owning module, per tenant. An assembly is the same for all its tenants †, so a value bound by the host can't differ between two customers; SETTINGS.md:14 names the capability. **Who finds the version in force?** The module's handler: only the module knows the governing date. **Who writes the change?** The customer's administrator, on the common command path, so rights, audit and replay come from what exists. No shared settings machinery is proposed: this is the only consumer (DP03, DP07).

**Covered by a row's text**, though not built: fields and links (K01, K05 to K07a); actor, delegation, tenant (K11a, K11b, K12a †); rights, roles, hidden fields (K13a–c); one typed operation with its own faults, and queries apart (K16a, ARCHITECTURE.md:50); lock, one commit, replay in today's view (K16b, K16c); audit and events (K17a ‡ to K18c, K16d); a link that stops a deletion (K07c, K14d); read-back (K14a); optional modules (K19a †, K19b †); switching, upgrade, restore of all stores (K19c, K09d, K19d).

The seven gaps of the first version, judged again. Items are those of the last page.

| | Verdict | Text |
|---|---|---|
| KG1 · a handler can't look for records | **real**, item 2 | K09c: "Load, save, update and remove a scoped snapshot". K14a has the "typed, bounded query", for the actor's view. K11.0:86 settles who decides: "Its approved `uses` decide, for every caller alike" |
| KG3 · nothing declares a unique value | **real**, item 1 | ARCHITECTURE.md:74 wants the tenant in "every … unique constraint", K14b refuses a "duplicate key", C31 "a unique value is taken". None says how a value is declared unique |
| KG4 · an added field can't enter a module's own operation | **real**, item 6 | K14b covers the general create only; K19b † adds to a DocType, not to a request |
| KG2 · only the owner's operation writes a record | **partly covered**, item 4 | C14: "right not held, or right not approved" is denied, and C16 refuses what `uses` don't cover. Open: K11.0:79 gives `uses` for "records of others", not for one's own |
| KG5 · the moment | **partly covered**, item 7 | K11.0:35: "The host binds the verifier, the directory and the clock … no module says what time it is". Open: how a handler gets it |
| KG6 · refusal records | **covered** | `K11.0-notes-for-later-rows.md`:29 gives "keeping R, limited per entry" to K17a and K17b, and K11.0:215 makes that binding. One question is left, item 8 |
| KG7 · a rule between two fields | **the module's own** | Its own commands are the only writers. Look again before K14b when a consumer needs general writing with such a rule |

## 13. Contradictions in the plan

1. **Who sets the policy.** The host: `capability-plan/README.md`:13, :19; `FEATURES.md`:9, :16. The customer's administrator: `ROADMAP.md`:48, :162; `SETTINGS.md`:13; DEC-001. Taken: the administrator.
2. **Partial: the policy in the build plan.** `VARIABILITY.md`:25, :50 and `PRODUCTION.md`:26 bind it in a selection; `VARIABILITY.md`:14 says a settings change needs no rebuild. They fit if `missingDay` in a selection is a test input that the test's administrator activates. The plan should say so.
3. **An omission:** `kernel-plan/TESTS.md`:14 gives module `separate` a setting, and nothing says where it is kept. An ordinary record will do.

Withdrawn after checking: the date of `PRODUCTION.md`:9 is about the inventory; `FEATURES.md`:11 calls its names logical IDs; `capability-plan/README.md`:34 can be met in memory, and :35 does ask for the authority rows; `WORK.md`:62 tells design from code.

## For the coordinator

Ranked by the row that has to know first. Findings, no changes of the queue. The examples use a made-up module `sample`. "Widens" means: more than the row's text says today.

| # | Before | Requirement, and the row that owns it | Minimal example | Principles | Widens the row? |
|---|---|---|---|---|---|
| 1 | K09a | A module can declare that one or more fields of a DocType are unique in the tenant, beside the DocType, and the database holds it. **K09a**, enforced by K09b | Two sessions both create the one `sample.counter` of a tenant; one wins | CP03, CP09, DP10 | **Yes, K09a a little:** its text has mapping and codecs, no such declaration. Enforcement isn't new (ARCHITECTURE.md:74, C31) |
| 2 | K09c | A handler can find records by a bounded, typed condition, in the command's transaction and tenant, judged by the operation's approved `uses`. **K09c**, handed out by K16b | `sample.open` needs the active `sample.limit`; the request names none, and the caller may not see limits | CP04, CP06, DP07 | **Yes, K09c:** it loads by ID. The rule of who decides exists (K11.0:86) |
| 3 | K09c | Saving a record with unchanged content still makes the next version, and collides with whoever read the same one. **K09c**, proved in K10c | Two sessions each add a different `sample.line` and both save `sample.list` 5; one wins | CP09 | No: "exactly one same-version writer wins". It only must not skip a save without changes |
| 4 | K13a | A `use` may name the module's own records, for one operation, without offering a right that a role could hold; a general operation exists only where its right is offered. **K13a** | `sample.count` stores its result; a super administrator who calls the general create is refused | CP02, CP03 | No for K13a. **It reads "records of others" (K11.0:79) more widely, so K11.0's reviewer has to agree** |
| 5 | K16a | Each fault of an operation says whether it tells about records that the request doesn't show; without a view on them the caller gets `Conflict`, and the refusal record the reason. **K16a**, view by K13b | `sample.open` fails on a hidden limit | CP02, CP07 | No: it applies C28 and C35 |
| 6 | K16a | An operation can name the DocType that it creates, and then takes that DocType's added fields, judged by schema and rights; the handler passes them on unread. **K16a** | `measure.high`, added to `sample.node`, is given to `sample.open` | CP04, CP05 | **Yes, K16a;** rests on K19b †. Without it the option F3 can't be built |
| 7 | K16a | A handler is given one trusted moment in UTC for each run. **K16a** | `sample.close` stores its day; a test sets the clock | CP06 | No: K11.0:35 binds the clock. That audit uses the same moment would be extra, and isn't asked |
| 8 | K16a | Decide whether a fault of the operation itself is also kept as a refusal record; item 5 needs it at least where the caller sees `Conflict`. **K16a** says the form, K17b keeps it | `sample.open` refused by its own rule | CP08 | No: a choice inside the row |
| 9 | K09d | A handler can read how many times this installation was restored; no restore and no operation can lower it. **K09d**, or K12d, whose first-administrator mark survives a restore in the same way | After a restore `sample.open` refuses until somebody has confirmed `sample.limit` | CP07, CP08, CP09 | **Yes, whichever row takes it:** C48 and K12d are about access data only. Until then only an instruction protects: confirm the operators' roles last |
