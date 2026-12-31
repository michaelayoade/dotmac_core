# P4.1 · Contract of the calendar decision

[Capability plan](README.md) · [Settings](../domain-plan/SETTINGS.md) · [Kernel queue](../kernel-plan/WORK.md) · [Access](../K11.0-access.md)

**Design on paper, not reviewed.** No code, module or acceptance follows from it. Base: `8e5eeb3`.
**†** marks what rests on a paper that isn't accepted: K12a (`fc6c39b`), K17a (`9a810fe`: design accepted, the row isn't), K08b, K19a and K19b (`108e791`). If one changes, look again at the marked lines.

**In short.** A setting is an ordinary record of the module, kept per tenant. The customer's administrator writes it by an operation of the module. The module picks the version in force, in the same transaction. This needs no settings store in the Kernel. It does need [seven things](#gaps) that no row says yet.

## 1. Names

| | |
|---|---|
| Module `decision` | Records which date a nominated day got in one target month, under the policy in force for that month |
| Module `tag` | Optional. Needs `decision` and adds one field, `tag.text`, to `decision.placement` |
| Library | `dotmac_month_days` (CAL-01.S revision 2): `length_of_month` and `place_day`, by their public names only |

Outside: correcting a placement, payment terms, holidays, schedules, money and any country.

## 2. One owner for each fact

| Fact | Owner and only writer | Others |
|---|---|---|
| Length of a month, and where a missing day goes | the library | nobody repeats a limit or a rule of it |
| Which policy holds, and from when | the customer's administrator, by `decision.activate` and `decision.withdraw` | the host can't set it, the operator can't override it |
| That periods don't overlap, and which version is in force | module `decision` | |
| The recorded placement | module `decision`, by `decision.place` alone | reports, exports and `tag` read it and work nothing out |
| The tag text | module `tag` declares it, an authorised user fills it in at creation | it never changes the outcome |
| Who, when, which operation; tenant, ID, version | the Kernel | no module and no request says them |
| Which rights a module gets | the host at installation, later who may approve (K11.0 section 4) | not the module |

## 3. Records and field requirements

`decision.policy`, revision 1. One record is one version. It is **never changed**: a new choice is a new record.

| Field | Kind | Required | From |
|---|---|---|---|
| `number` | whole number from 1 | yes | the module: the highest one plus 1. Unique in the tenant |
| `starts` | date, the first of a month | yes | the administrator |
| `ends` | date or null, the first of a month, not included | yes: null is said, and means "until the next version starts" | the administrator |
| `missing` | choice of `MissingDay` | yes, no default | the administrator |

`decision.placement`, revision 1. Never changed or deleted by an operation of this contract.

| Field | Kind | From |
|---|---|---|
| `year`, `month`, `day` | whole numbers | the request, as given |
| `outcome` | choice `EXACT`, `MOVED`, `OMITTED` | the module, from the class of the library's answer |
| `on` | date or null; null exactly when `OMITTED` | the library |
| `policy` | link to `decision.policy`, required | the module |
| `policy_number`, `missing` | copies of that version, so that the decision explains itself without a right on policies | the module |
| `library` | text: name and version of the installed library | the module, read from the installed package once, never from a request |
| `tag.text` † | text or null, null when left out | the request, only where `tag` is on |

No field has a silent default. The limits of year, month and day aren't in the schema: the library owns them, and says which one is wrong.

## 4. Operations

All three work in one tenant, are commands, and take a request ID beside the request.

| | `decision.place` | `decision.activate` | `decision.withdraw` |
|---|---|---|---|
| Request | `year`, `month`, `day`; and the added fields of the placement | `starts`, `ends`, `missing` | the policy's ID and expected version |
| Result | the new placement, in the actor's view | the new policy version, in the actor's view | its ID and version |
| Effects | one placement, event `decision.placed` | one policy version | one policy version deleted |
| Faults of its own | `YearOutOfRange`, `MonthOutOfRange`, `NoPolicy`, `PolicyUnclear`, `DayOutOfRange`, `DayFromEndUnsettled` | `NotFirstOfMonth`, `EndsBeforeStart`, `Overlaps`, `StartNotAhead` | `AlreadyStarted`, `NotTheLatest` |

- **The result is the record**, not a separate answer. So replay, hidden fields and storage need nothing special. `OMITTED` is a success.
- **Inside `place` is a pure function,** `decide(request, versions)`. It knows no Kernel and no clock. P4.2 can prove it alone.
- **Order in `place`:** `length_of_month` judges year and month, since without a right month no version can be looked up; then the version; then `place_day`. So a wrong month is told before a missing policy, and a missing policy before a wrong day.
- `decision.placed` holds the placement's ID, year, month, outcome and date. No policy, tag or person.
- Reading back is the Kernel's own get, list and count. **Preview** (SETTINGS.md:14): a read without effect, `decision.preview`, runs `decide` with a proposed version. Its right is that of `activate`.

## 5. The policy

**Governing date: the first day of the target month.** It follows from the request, needs no clock and no time zone, and stays the same on every retry. The plan names no date for it (section 12, no. 3). FORWARD may give a date in the next month; the target month still decides.

| Rule | |
|---|---|
| In force for a month | the one version with `starts` ≤ the 1st, and the 1st < `ends`, or < the `starts` of the next version when `ends` is null |
| None | `NoPolicy`, **also when the day exists** and the policy would change nothing: a decision without a source isn't recorded |
| More than one | `PolicyUnclear`. The rules below prevent it; the check stays for stored data that is wrong |
| A new version | starts after the latest one starts, and not before its `ends`. Otherwise `Overlaps` |
| Prospective only | a later version starts after the current month, by the Kernel's moment in UTC. The first version of a tenant may start in any month |
| A mistake before it starts | `withdraw`: only the latest version, not started, and no placement points to it. The link refuses the rest. Its number may come back; its ID doesn't, and a placement has both |
| A mistake after use | stays. A correction of a used version is a separate operation, outside this contract (SETTINGS.md:16) |

**Provenance.** The placement keeps the facts, the link, number and content of the version, the library version and the outcome. Who activated the version, and when, is in its audit entry. Audit hides dates and numbers † (K17a "The price"), so **the versions themselves are the history**. That works because they are never changed; of a withdrawn one, never used, only the deletion is kept.

## 6. What is trusted

| Input | Trusted for | Not for |
|---|---|---|
| Request | what is wanted: three numbers, a tag | `missing`, `policy`, `outcome`, `on`, `tenant`, an owner. Each is refused by name, and nothing is placed |
| Bound context † | actor, delegation, tenant | a right: judged at entry and again after the lock |
| Policy record | what the administrator chose, read in this transaction | being valid: more than one match is refused |
| Library answer | the outcome, as the module called it itself | coming from a caller. An answer object proves nothing (CAL-01.S) |
| Host | rights approved, versions installed, the clock | the customer's policy |

## 7. Rights, reads and writes

| Right offered | Meant for | Reads on the way | Writes |
|---|---|---|---|
| `decision.placement.place` | operator, or a service with a delegation | versions of `decision.policy`: all four fields | creates `decision.placement` |
| `decision.placement.see` | operator, reader | – | – |
| `decision.policy.activate` | the customer's administrator | versions of `decision.policy` | creates `decision.policy` |
| `decision.policy.withdraw` | the same | the same | deletes one `decision.policy` |
| `decision.policy.see` | administrator, auditor | – | – |

- The module asks, the host approves. **No right to create, change or delete a placement, or to change a policy, is offered.** So nobody has it, a super administrator included (C14).
- The operator needs no right on policies to place a day. He sees the version's number and choice in the placement, and the link as "set, not visible" (C25).
- No owner link, so reach is `all`. `tag.text` is hidden until a role shows it, and can be written only with the right for that field.
- For history the host may approve `outcome`, `missing` and `policy` †. The rest stays hidden there.

## 8. Which answer the caller gets

| Situation | Judged by | Answer |
|---|---|---|
| Not signed in, no place, no right, another tenant | Kernel | those of K11.0 section 5 |
| `tenant` in the request † | Kernel | `NotWritable(tenant)` (C11) |
| `missing`, `outcome`, or a tag where `tag` is absent | Kernel, by the request's schema | `UnknownField(name)` |
| A number left out, null, text, `True` | Kernel, by the request's schema | the field's own fault |
| Year, month, day 0, day −29 to −31 | library, passed on by the module | the fault of the same name. One table, checked for completeness by both type checkers |
| `CalendarTypeError`, or an answer the module doesn't know | nobody: a program's mistake | `Unavailable`, rolled back, the reason private |
| No version, or more than one | module | `NoPolicy`, `PolicyUnclear` |
| Number taken by another administrator at once; a version to withdraw that a placement points to | Kernel | `Conflict` (C31) |

Day −1 to −28 is accepted, as the library does. A refusal writes no placement, audit entry, event or completed key. So the same key works once the policy is there.

## 9. Failure and recovery

| What happens | State afterwards | Recovery |
|---|---|---|
| Refused at any step, or stopped before the commit at any write | nothing written, apart from a refusal record | retry with the same key, after correcting the request or setting the policy |
| Answer lost after the commit, or two equal requests at once | one placement, one event | the same key gives the recorded result; with another day `Conflict` |
| Policy activated while `place` runs | either order is right; the version that was read is the one recorded | none |
| Two administrators activate at once | one version | the other reads again and decides anew |
| `withdraw` while `place` uses that version | one of them wins; no placement points to nothing | the loser is refused or retried |
| Right withdrawn while waiting, or before a retry | nothing new, nothing shown (C36, C39) | – |
| No worker, or the sink is down | placement and pending event are kept | delivery later, with the same event ID |
| `tag` or `decision` switched off | records, texts and events are kept, operations refused | switch on again |
| Restore of an older backup | placements and versions of one moment; access closed until confirmed (C48) | the administrator compares the versions, and activates what is missing |
| New library version with another answer | old placements unchanged, each with its library version | qualify `decision` again; nothing is recalculated |

## 10. Two customers, one build

North and South are two tenants of **one assembly**: same wheels, same hashes. The dates are invented; the answers were run against the public library.

| Tenant | Activated by its own administrator on | Number | `starts` | `ends` | `missing` |
|---|---|---|---|---|---|
| North | 5 January 2026 | 1 | 1 January 2026 | null | BACKWARD |
| North | 10 June 2026 | 2 | 1 July 2026 | null | OMIT |
| South | 5 January 2026 | 1 | 1 February 2026 | 1 May 2026 | FORWARD |
| South | 10 April 2026 | 2 | 1 June 2026 | null | OMIT |

| # | Who asks what | Answer |
|---|---|---|
| 1 | North, 31 February 2026, on 20 February, key `n1` | `MOVED`, 28 February, version 1 |
| 2 | South, the same | `MOVED`, 1 March, South's version 1 |
| 3 | North, 31 September 2026, after 10 June | `OMITTED`, no date, version 2 |
| 4 | **Old decision:** North, key `n1` again, on 1 August | the same placement: 28 February, version 1. Nothing is worked out again |
| 5 | North, 31 February 2026 with a **new** key, on 1 August | `MOVED`, 28 February, version 1: February's policy is still that of February |
| 6 | **Missing setting:** South, 31 May 2026 | `NoPolicy`, though 31 May exists. No fallback to version 1 or 2, or to North |
| 7 | **Unauthorised:** South's operator sends `missing: "BACKWARD"` with `place` | `UnknownField(missing)`, nothing written |
| 8 | **Unauthorised:** the operator calls `activate` | `NotAllowed`, versions unchanged |
| 9 | South's administrator, on 10 March, tries a version from 1 April 2026 | `Overlaps` with version 1 |
| 10 | North's administrator, on 10 June, first tries `starts` 1 June 2026 | `StartNotAhead`; then he takes 1 July |

## 11. Cases A to H, and three more

| Case | Met by |
|---|---|
| A | Two assemblies, each with its own administrator and version 1. Not by a value that the host binds |
| B | `EXACT` under every policy; FORWARD gives 1 March, `month` stays 2 |
| C | Sections 4, 6 and 8. "Without a required binding" is about ports: the application doesn't start (C15). A missing policy is no binding but `NoPolicy` |
| D | Section 7, K11.0 C09, C11, C14, C18, C33, C39. The delegation is for `place` only |
| E | Section 9; [KG1](#gaps) and KG3 |
| F | `tag` in one assembly, KG4. "Duplicate owner": two modules named `decision` † |
| G | Sections 5 and 9. "Future requests" are requests for months from `starts` on, see row 5 above |
| H | The import closure of `decision` is the Kernel, the library and Python. A second place that works out a last day fails review |
| **CT1**, new | Section 10 as written: two tenants in **one** assembly, a change on the same build. A to H vary the policy only between assemblies, so a policy fixed at build would pass them all |
| **CT2**, new | The administrator's side: gap, overlap, a start in the past, no right, and two activations at once |
| **CT3**, new | A **super administrator** tries the Kernel's general create, patch and delete on a placement and a policy, with a made-up outcome. All refused, nothing written |

## What the Kernel must offer

### Settings: the three questions

| Question | Answer | Why not the Kernel or the host |
|---|---|---|
| Where are they kept? | In records of the owning module, per tenant | An assembly is the same for all its tenants † (K19a.md:99), so a host value can't differ between two customers, and changing it is a new plan. SETTINGS.md:14 names the capability as owner |
| Who finds the version in force? | The module's handler, in the transaction that records the decision | "In force" depends on a governing date that only the module knows |
| Who writes the change? | The customer's administrator, by an operation of the module on the common command path | So rights, audit, replay and tenants come from what exists, without a second road |

**No row for settings is proposed.** Dated versions may return in other modules, but this is the only consumer (DP07). Look again when a second module needs them: what is equal in both could move, never the meaning of a date.

### Needs and rows

"Covered" is about the text of the row, not about anything built.

| Need | Row | Covered? |
|---|---|---|
| Typed fields and links; actor, delegation, one tenant for life | K01, K05, K06a, K07a; K11a, K11b, K12a † | yes |
| Asked and approved rights; hidden and protected fields; the administrator's role, delegations | K13a, K13b, K13c | yes, but for KG2 |
| One typed operation with request, result and its own faults | K16a | yes. Keep three families apart: refusals of K11.0, faults of the input, faults of the operation |
| **Handler finds records that the request doesn't name** | K09c, K16b | **KG1** |
| **Only the owner's operation writes this record** | K13a, K16a | **KG2** |
| **Two at once can't make the same number** | K09a, K09c, K14b | **KG3** |
| **Added field in a module's own operation** | K16a, K19b † | **KG4** |
| **The moment of the command, for the handler** | K16a, K16b | **KG5** |
| **Refusal records** | K16a, K17b | **KG6** |
| **A rule between two fields** | K14b, K14c | **KG7** |
| Judged again after the lock, one commit, replay | K16b, K16c | yes. K16c must say how long a key is kept: after that, a retry makes a second placement |
| Audit and event in the commit; delivery later | K17a †, K17b, K18a–c, K16d | yes. K18a or K16b must say how an event names the ID of a record made in the same command |
| A used version can't be deleted; read back in his own view | K07a, K07c, K14d; K14a | yes |
| Optional module, version needs, one owner; off and on, upgrade, restore | K19a †, K19b †; K19c, K09d, K12d, K19d | yes |
| Earlier content of a changed record | none keeps it, and audit hides dates and numbers † | not needed: versions are separate records. **A module that changes a rate in place loses the old one**; its contract must do as this one |

### Gaps

In the order of how much later work breaks. Each is a line that the nearest row's specification lacks. None needs a new row by itself. The coordinator decides; this page widens nothing. The examples use a made-up `sample` module.

**KG1 · A handler can't look for records, only load one by its ID.** Example: `sample.open` may only go on if some `sample.limit` is active; the request names no limit, and the caller may not see limits. K09c says "load, save, update and remove" of one snapshot. K14a has the bounded query, but in the *actor's* view, and comes after K16d. K16b describes writes only.
Needed: a bounded, typed query for a handler, in the command's transaction, tenant applied, judged by the module's approved `uses` and not by the actor's view. K11.0:79 speaks of "records of others"; K13a must say whether a module's own records, not named in the request, need a `use` too.
Universal: every rule that looks at stored data needs it, whatever the business. **Before K09c and K16a are specified.** Otherwise each module gets its own road into storage.

**KG2 · A record that only its owner's operation may write can't be declared.** Example: `sample.count` stores what it counted. The handler must create a record. If creating is an offered right, a super administrator has it as soon as it is approved (K11.0:91), and can store a made-up count. If it isn't offered, no text says that the handler may do it.
Needed: a write that is approved as a `use` of one named operation and never opens the general operation; and a general operation exists only for a right that the module offers.
Universal: it protects every worked-out record, and it is an access rule, so no module can do it alone. **Before K13a.**

**KG3 · Nothing declares that a value is unique.** Example: two sessions both see `sample.slip` 6 as the last one and both store 7. K09c and K14b refuse a "duplicate key", and K11.0 C31 a unique value that is taken, but no DocType, field or structure can say which value that is. Locking doesn't help: there is no row yet to lock.
Needed: a declaration of one or more fields that are unique in the tenant, standing beside the DocType as a structure does, so no accepted unit changes.
Universal: only the database can hold it against two sessions. **Before K09a and K09b make tables;** later it is a migration for every module.

**KG4 · A field added by another module has no way into a module's own operation.** Example: `measure.high` is added to `sample.node`. The general create takes it; `sample.open`, with its own request, answers `UnknownField`. K19b † adds to DocTypes only, and `sample` may not know `measure`.
Needed: an operation may say which DocType its new record is of. The dispatcher then takes the added fields of that DocType, judges them by their schema and rights, and puts them on the record; the handler sees that they are there, not what they mean.
Universal: otherwise an extension works only for records with nothing but general operations. **Before K16a.** Without it F3, half of the family, can't be built.

**KG5 · A handler isn't told what time it is.** Example: `sample.close` stores the day it was closed. K11.0:35 forbids a module to say the time; the bound context † has none; audit and access reading each use the host's clock † for themselves.
Needed: one moment for each run of a command, in UTC, given to the handler, and the same for audit. A replay doesn't ask for a new one.
Universal: otherwise modules read the machine's clock and a test can't set it. It isn't a tenant's "today": a time zone is the customer's setting. **Before K16a.**

**KG6 · No row's text keeps refusal records.** Example: a refused `sample.open` must leave time, case and operation, outside the transaction that was rolled back. K11.0:115 asks it for nearly every denial. WORK.md:38 and :66 don't mention it; the notes that do (`K11.0-notes-for-later-rows.md`:25, :29) are proposals, and K17a † passes it on to K16a and K17b. A fault of the operation itself has no case number either: must it be recorded?
Universal: it is an access guarantee. **Before K16a and K17b.** Case C can't be shown without it.

**KG7 · A rule between two fields has no home.** Example: `sample.span` with `low` ≤ `high`, changed by a general patch. K04 judges each field alone; ARCHITECTURE.md:60 validates "through K04/K05"; K11.0 C28 expects that "a rule" can fail.
This module can do without, as its own operations are the only writers. Universal for whoever uses general create and patch: those are the Kernel's writers, and the module isn't asked. **Before K14b.**

**Not for the Kernel:** policy versions, overlap, governing month and outcomes (the module and the library); that the qualified library version is installed (the host's tool, `VARIABILITY.md` V4: K19a † knows needs between modules only).

## 12. Contradictions in the plan

| # | Between | Taken here |
|---|---|---|
| 1 | **The host supplies the policy:** `capability-plan/README.md`:13, :19; `FEATURES.md`:9, :16; `VARIABILITY.md`:17 allows a fixed one. **The customer's administrator does:** `ROADMAP.md`:48, :162; `SETTINGS.md`:13; `VARIABILITY.md`:14; `DECISIONS.md`:13 (DEC-001). `ARCHITECTURE.md`:12 and `K11.0-access.md`:13 give "configuration" and "settings" to the host without saying which | the administrator |
| 2 | **The policy is part of the build:** `VARIABILITY.md`:25, :50; `PRODUCTION.md`:26, and :32 makes each changed input a new plan. **No new build for a policy:** `ROADMAP.md`:48, `VARIABILITY.md`:14 | `missingDay` in a selection is only the value that the test's administrator activates |
| 3 | **The date that selects a version** is given at build (`PRODUCTION.md`:9, `VARIABILITY.md`:25) or by the event (`SETTINGS.md`:15); the request in `capability-plan/README.md`:19 has none | the first of the target month |
| 4 | `FEATURES.md`:15, :17 name two owners `fixture.decision` and `fixture.tag`. In a key, `fixture` would be the owner of both, and one owner is one module † (K19a.md:53, :59) | modules `decision` and `tag` |
| 5 | `capability-plan/README.md`:34 lets P4.2 start after K19b and vary the policy and resolve declarations; operations and rights are declared from K13a and K16a on | P4.2 proves records, extension and `decide` only |
| 6 | The same file, :35, lets P4.3 start after K16d and K14a–b, and `product-line/TESTS.md`:21 asks case D there. The first administrator needs K12d, roles and a revoked delegation K13c, `withdraw` K14d; :17 forbids direct table changes | name these rows at P4.3, or move those cases to P4.4 |
| 7 | `kernel-plan/TESTS.md`:14 gives module `separate` a setting; no row says where one is kept | an ordinary record there too |
| 8 | `ROADMAP.md`:202 and the After column of `WORK.md`:62 let K17a start after K11b and K06b; the state of that same row waits for K12a | outside this paper; for the coordinator |

## 13. Decided here, to be challenged in review

- **Versions are separate records that never change:** one record changed in place would lose its old value. **The result is the record:** another answer type would need its own storage, replay and hidden fields.
- **The target month governs, not the day of asking.** SETTINGS.md:13 lets a customer choose the basis; this fixture supports one and says so. A real capability has to ask.
