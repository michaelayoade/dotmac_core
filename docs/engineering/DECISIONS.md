# Coordinator decision register

[Master decision principles](../../ROADMAP.md#coordinator-decision-principles) · [Hierarchy](../../ROADMAP.md#decision-hierarchy) · [Operating model](README.md) · [Authority](../assurance/STANDARDS.md#authority-and-scope)

Use this index to find material project decisions across assignments. Before reopening a question, check whether the scope, evidence, underlying assumption or authorised direction has changed. Routine assignments, ordinary staffing changes and check results stay in their existing records.

## Current authority

Use the [decision hierarchy](../../ROADMAP.md#decision-hierarchy) first. Apply the latest authorised direction for the same scope. Preserve the original record, its evidence and any limits that still apply. When direction changes, link both decisions, identify the clauses replaced, update active instructions and brief existing branches before their next handoff. Reconcile an unclear conflict before relying on the disputed permission. Continue independent work.

| Topic | Governing direction | Superseded or limited |
|---|---|---|
| Policy and delivery | DEC-001 and DEC-002, with the role split in DEC-007 | No inferred policy or authority from a prior example, report or technical sign-off. |
| Staffing and pace | DEC-004 autonomous dispatch, DEC-005 and DEC-006 | DEC-003 and the numerical limit in DEC-004 are historical. Workspace and runtime limits, single writers and independent review still apply. |
| Implementation | DEC-007 | Earlier exceptions allowing the coordinator to build small changes are retired. |
| Core integration | DEC-014, DEC-016 and DEC-018 | DEC-018 replaces the licence decision in DEC-015. Core pushes and CI are authorised through the protected PR process. No outside contributions, release, package publication or deployment. |
| Unit of delivery | DEC-036, releases 0.1 to 1.0, 0.1 first | Work is no longer ordered towards the whole Kernel as the first deliverable. Publishing stays reserved. |
| Roadmap execution | DEC-008 as amended for Core | Earlier requests for fresh owner approval of covered work are superseded. The coordinator still assigns eligible work. P5 selection, publication, deployment and the other decisions listed as reserved in DEC-008 remain with the owner. |

## Recorded direction

The following entries point to the project guidance in `dotmac_core@18a36f75829263da700e35e33300dd973fe65a41` on 31 December 2026. The links open current files. Check the pinned version for historical context and the latest applicable instructions for today's decisions.

| ID | Direction and source | Reason | Revisit when |
|---|---|---|---|
| DEC-001 | [Customer-managed settings](../domain-plan/SETTINGS.md). Authorised administrators supply supported policies and effective periods. | The same package can serve different customers without embedding statutory assumptions. | A supported choice cannot express the required behaviour, or a mandatory invariant is in doubt. |
| DEC-002 | [Ownership of delivery](README.md#executive-delegate). One coordinator directs work within the existing mandate and preserves independent challenge. | This makes ownership clear and leaves reserved decisions with the appropriate human. | The owner changes the mandate or evidence shows a conflict of responsibilities. |
| DEC-003 | Historical staffing rule, superseded by DEC-005. The original project ceiling was three active delegates. | Preserve review capacity and avoid conflicting work. | See DEC-004 for autonomous dispatch and DEC-005 for current staffing. |

## Subsequent direction

**DEC-004 · 31 December 2026 · Autonomous staffing.** Michael delegated routine delivery and staffing decisions to the coordinator. This supersedes the escalation procedure for DEC-003 and originally retained its numerical limit. DEC-005 supersedes that limit. Apply [DP14, DP23 and DP27](../../ROADMAP.md#coordinator-decision-principles) and the [staffing rules](README.md#when-to-change-the-active-team). A manual approval round would leave ready work waiting. The coordinator chooses the active team, tests a different allocation within available limits and reverses it if quality, cost or throughput deteriorates. Reassess when effective limits change. A full team does not require a decision from Michael.

**DEC-005 · 31 December 2026 · Staffing determined by the work.** Michael removed the project headcount cap in DEC-003 and DEC-004. The coordinator retains autonomous dispatch. Apply [DP08, DP09, DP11, DP14, DP16 and DP20](../../ROADMAP.md#coordinator-decision-principles) and the [staffing criteria](README.md#when-to-change-the-active-team). A fixed project count can leave independent work waiting. Add or release agents as work, risk, review capacity and cost change. Reassess when elapsed time, contention or rework worsens. Workspace instructions, actual runtime capacity, independent review and single-writer boundaries still apply.

**DEC-006 · 31 December 2026 · Maximise verified delivery speed.** Apply [DP08–DP20](../../ROADMAP.md#coordinator-decision-principles) and the [speed and risk decisions](README.md#speed-and-risk-decisions). The coordinator dispatches useful independent work as soon as it is ready and reallocates resources at each handoff. Waiting for an entire batch delays unrelated work. Launching overlapping changes creates rework. Use elapsed time to verified completion, queue delays, escaped defects, correction effort and measured cost to judge the effect. Change the allocation if contention or rework erodes the gain. DEC-005 and all technical gates remain in force.

**DEC-007 · 31 December 2026 · The coordinator doesn't implement.** Michael: "stay as coordinator and not implementer so that you can fulfil your role". The coordinator dispatches, checks real changes against the plan, integrates, decides and records. Code, tests, specifications, guides and repairs, small ones too, go to a builder or designer, and another reader checks them. This supersedes the former small-change exception in the [staffing table](README.md#agent-limits). The queue, the defect and decision registers and the acceptance records stay the coordinator's. Applies DP11 and DP14. Reason: whoever writes loses sight of the whole plan, and can't judge that work independently. Reassess if small repairs wait on a free builder.

**DEC-008 · 31 December 2026 · Access to implement the roadmap.** Michael: "you are the coordinator, i give you all access to implement the roadmmap as described". Read by the coordinator as follows, and to be corrected by Michael if he meant otherwise.

| Covered from now on, without asking again | Still his own decision, since the roadmap itself says so |
|---|---|
| Every Kernel row in the order of the queue | Publication, a GitHub repository, push, release, deployment |
| The dedicated test server for PostgreSQL rows: isolated databases, synthetic rows, a restricted role, one job at a time | Live systems, live data, their credentials, and other applications on any server |
| Domain phases that follow from an accepted discovery | Choosing a product, its users and its journey (P5.1), and with that P5 |
| P4.1 as a design now. P4.2 to P4.5 when each step's entry conditions hold | Spending, licences, accepting a risk, legal readings, deleting what others made |

No gate, review or safeguard changes by it. Applies DP23 and DP27.

**DEC-009 · 31 December 2026 · Align current instructions and learn from implementation gaps.** Michael asked to align the master plan with the review and use incidents to improve delivery. The coordinator applies DP11, DP23, DP26 and DP27 within DEC-005–008. Retain past decisions and evidence for their original scope. The supersession rules above replace conflicting delivery instructions only. No new authority, acceptance or risk waiver follows.

At `8e5eeb3`, K17a's handoff required K12a for code but the queue's `After` column omitted it. The report therefore missed K17a in K12a's impact list. Design acceptance stays intact. The [live dependency regression](../../tests/test_assurance.py) failed before the correction and passed afterwards. Independent review confirmed the edge, its impact and the unchanged design status. The 29 assurance tests passed.

**Prevention follow-up · pending.** The coordinator owns the [next dependency handoff](README.md#learning-from-implementation-gaps). The independent reviewer derives the required inputs from the specification before comparing them with the queue and impact report. Expect every required input to block implementation while unresolved and every affected consumer to appear in the report. Record the outcome against DEC-009 at that handoff. If a dependency is missed, hold the affected implementation, reopen invalidated claims and revise the check.

**First observation · 31 December 2026 · K08b.** The independent reviewer derived the inputs from the design at `cb4f0a9` before opening the queue: K08a and K07b, with K07a, K06a and K05 below them. The queue and the impact report matched, no input or consumer missing, and the row stayed blocked. This is a design handoff. The action stays pending until the row is assigned for building.

**Second observation · 31 December 2026 · K10a, a miss.** The reviewer of K10a derived its inputs from the design at `619cdb8` and found that K11a's `After` column omitted K06b: `actor.py` imports `snapshot`, `context.py` imports `snapshot` and `doctype`. The coordinator confirmed it in the source. So the impact report of K06a and K06b left out K11a, K11b, K12a and what follows them. Corrected with one edge, K06b before K11a; the rest follows from it. No acceptance rested on the missing edge: K06b was accepted before K11a, and all these rows are reopened or unaccepted. The first prevention, one test for one edge, could not find this, so **the action is reopened** (DP12, DP15). Next prevention, for a builder: the assurance check compares the imports between source modules with the queue and refuses a missing edge. Verifier: an independent reader, with this edge and K17a's removed as failing cases. Next case: the next row that is assigned for building. Pending. Built in `fbd4496`, repaired in `a0af80f`, accepted by an independent reader (Codex) on 31 December 2026 after one rejection: a subpackage, and a module named like the package, had slipped through. A design without code stays out of its reach: there the reviewer derives the inputs.

**DEC-010 · 31 December 2026 · K08b: the smaller rule for what isn't installed.** Three design rounds left one fault at `cb4f0a9`: the rule "one key has one class and one class one key" refused two optional alternatives that share a record class, though K08a accepts either one alone. Under the three-round rule the coordinator decides. Chosen: inactive claims are grouped by the DocType they point to and must agree among themselves on class and revision; a claim through the general `Record` says nothing about the class; that one class has one key among installed DocTypes stays K08a's rule. An inactive claim may share its class with an installed alternative. Rejected: the wider rule (breaks CP05), and expected DocTypes given by the host (makes the optional module's code compulsory, CP05). Applies CP05, DP03, DP07 and DP19. Limit, to be documented: two alternatives with one shared class can't both be installed, and K08a says so then. Evidence: independent review of 31 December 2026 (Codex) with a table of the four installation states, which become tests. Reconsider if a supported assembly needs both alternatives at once.

**DEC-011 · 31 December 2026 · P4.1: recovery after a restore leaves the module.** Three design rounds left faults in the contract at `a27d1e9`, nearly all in the module's own recovery commands (`reinstate`, `strike`, `settle`). Under the three-round rule the coordinator decides. Chosen: (1) every command carries the series of its original request; an unknown request of an earlier series is refused for good, never answered anew. (2) After a restore the module takes no command until the host's authorised recovery says that it may. What the backup lost comes back only from surviving evidence, with its original identities; what no evidence shows stays unknown and is said to be. The module offers no recovery command. How the host's recovery writes is designed with K09d and K12d and proved in K19d and the persistent capability steps. (3) Who may not see a record learns nothing about it: the same answer for a changed repetition, an unknown earlier request and an existing placement. What an authorised repetition or a unique value unavoidably tells is written down (K11.0). Rejected: repairing the three commands in a fourth round (no consumer can run them before those rows), and answering lost requests anew (CP08). Applies the decision hierarchy 1 and 3, CP07, CP08, DP03, DP07 and DP19. Limit: P4.2 claims nothing about recovery. Reconsider when K09d or K12d is specified.

**DEC-012 · 31 December 2026 · K09c and K16b: find a record by an ordered field.** P4.1 showed that a handler can't find the policy in force: K09c loads only by a known ID. Asked for the addition, Michael answered that the master roadmap gives the coordinator enough to decide it. Decided by the hierarchy: 1, the search stays inside tenant and approved `uses` (C16); 2, the capability plan sends a missing universal mechanism back to the Kernel queue with a minimal domain-free example, and [P4.1](../capability-plan/CONTRACT.md#for-the-coordinator) has one; 3, a tie and an absence are explicit (CP07); 4, no domain word enters (CP04), and every module whose rules change over time can use it (CP08, CP10); 6 and 7, cost doesn't grow with a customer's history, and no started row waits. Alternative rejected: read all versions, which needs an addition too, to enumerate. Not taken: a general query, which no consumer has asked for (DP07; K14a stays the row for lists). From now on the coordinator decides such an addition when it has a reviewed, domain-free example and an independent reader has confirmed the text. The same holds for a new row that serves an approved objective, and for an outside package that passes DP06 and brings no cost or licence risk to accept. Choosing between designs inside the architecture is the coordinator's too. Not the coordinator's, by the text of the roadmap: revising the architecture or an objective itself, or granting an exception from it ([decision hierarchy](../../ROADMAP.md#decision-hierarchy)). Dropping a guarantee is no option at all (DP13). (Corrected the same day, after Michael's question: the first text kept rows and packages for him without a reason in the roadmap.) Reversible until K09c is assigned. Reconsider if P4.2 works without it.

**DEC-013 · 31 December 2026 · Knowledge management and continuous learning.** Michael requested this P1 responsibility. Apply DP12, DP15 and DP26 through the [knowledge workflow](KNOWLEDGE.md). Use a scoped, source-backed lesson in the existing brief and handoff so later agents can challenge it. Duplicating acceptance records in Knowledge could leave agents acting on stale approvals. The coordinator owns reconciliation and durable updates during delivery. Reporting stays read-only. Revisit when a stale claim changes a decision, a known failure recurs or a handoff cannot recover the source. Retain the owning evidence and suspend reliance on disputed claims until reconciled.

**DEC-014 · 31 December 2026 · Core has a public GitHub repository.** Michael: "push new ccore to a public repo so that ci/cd can be run at no cost". Covers this repository, its branches and its CI. This replaces, for Core only, the reservation of "a GitHub repository" and "push" in DEC-008. Still reserved: a release, a published package, deployment, paid runners, and the Domain and Standards repositories. Before the first push all files and the whole history were searched for secrets, personal and customer data, server names and quoted standards: none found. The commit address was public before. From now on everything pushed is public for good: no licensed text, no data, no internal host, also in evidence and commit messages. There is no licence file, so all rights stay reserved; whether to grant one is the owner's choice. [D-029](../kernel-plan/DEFECTS.md) can now be worked on.

**DEC-015 · 31 December 2026 · No licence for now.** Michael chose to grant no licence and to be named as the owner of the rights: [LICENSE](../../LICENSE). Contributions from outside aren't accepted for now. Reason: a licence can be granted later and can't be taken back for a published version (DP22), and nobody has asked for one (DP07). Before any licence a qualified person confirms who owns the code, and how far copyright reaches for code that agents wrote. Recommended then: Apache 2.0. Reconsider when a customer, partner or product needs to use Core.

**DEC-016 · 31 December 2026 · Git management and CI/CD.** Michael requested protected integration and independent review. The coordinator activated [Core main protection](GIT.md#core-enforcement-and-transition) with both current GitHub Actions checks and no bypass. Apply DP11, DP13 and DP26. One GitHub account has write access, so require a PR and record independent technical review of the exact candidate separately. Revisit platform approvals when another eligible reviewer is available. Verify any replacement checks before switching them. Keep D-029 open until the hosted evidence is complete. Recover with reviewed reverts and retain the protection throughout.

**DEC-016 · Delivery amendment, 31 December 2026.** Michael approved the [four readiness decisions and stages](../../ROADMAP.md#readiness-and-verification-stages) after the sequential timeouts. Apply DP29–DP38. Requiring every implementation gate before even isolated contract work left eligible preparation idle. Starting unrestricted builds would let unsettled dependencies spread. The coordinator may assign a reversible, provisional scope after independent contract review and QA. Record inputs and holds. Reconcile changes before integration and preserve G1–G6 at acceptance. Stop dependent work on a broken guarantee. Revert to strict sequencing for affected scopes if rework outweighs time saved. Compare review wait, qualification time, repeats and escapes in the existing weekly review. No change to hosted protections, release authority or historic verdicts.

**DEC-017 · 31 December 2026 · What counts as noticing a fault (D-073, D-078).** (Point 1 and the additions about the source check are replaced by DEC-022.) The third independent review of `9186c52` rejected the repair with reproduced cases, so the coordinator decides the design (DP03, DP07, DP13). (DEC-016 is taken by an open pull request.)

1. A guarded call is one call with its arguments ready, in every unit test, not in one file. A guarded call is what is handed to a helper that catches, or what stands in `pytest.raises`. One check of the source enforces it, without a list of exceptions. It also refuses `getfixturevalue`, because a fixture could then fail inside a test.
2. A run is evidence only if it is whole: the exit code of the process is the one in its own report, at least one test was collected, and it ended with "all passed" or "tests failed".
3. The run without a fault must itself be one whole run in which at least one test passed and none failed. It isn't tried a second time to get a better answer.
4. Credit needs an assertion in the call phase of a test that passed without the fault. Leaving out the frames of pytest itself, the last frame must be in the tests, so `pytest.fail` in the program earns nothing. An assertion of `unittest` earns nothing either; Core's unit tests don't use it.
5. Each credit names the file and line of the assertion, also if it has no text.

Declined: crediting any failure of a test as noticed, since the run without a fault passed. It is simpler, but it is less than the [closure cases](../assurance/REVIEW.md#d-073-closure-cases) ask. Declined: telling the arguments from the call while it runs; a rule on the source can be read and reviewed. The full run on the final candidate, on both Python versions, replaces all earlier counts; nothing is reused. Reconsider if the check of the source refuses a useful test that can't be written another way.

**DEC-017, added after the fourth review, 31 December 2026.** `830eafc` and the CI change `fc2d91a` were each rejected with two reproduced false passes. All four let through what the check didn't recognise. So for both (DP13): **a check passes on positive proof, and refuses what it can't tell.**

- The check of the source refuses a guarded call that it can't follow; handed over by position or by name makes no difference. In a class body under a guard only `field(...)` with ready arguments may be called.
- A run is whole if every collected test has an outcome, or if it stopped itself at the first failure as it was asked to. Any other stop is no evidence, whatever the exit code.
- The gate of a Python version needs, for that version, the list of the checks that passed as well as the lists of the faults. Each list says its Python, revision, run and part, and the gate compares them. Another attempt of the same run on the same revision may be used: the inputs are the same (DP33).

**DEC-017, second addition, 31 December 2026.** The builder reported that the check of the source can't meet the first point above: it follows names through the files, and some road always stays open (a splat, a fixture, a method). Following them all took about 480 lines. So the check no longer predicts what will be called; **it judges the functions that ran** (DP03, DP13):

1. In the unit tests only two things catch: the helper in `tests/units/fixed.py`, and `pytest.raises` in a `with`. Any other form that catches is refused in the source, the helper's own file apart.
2. The helper judges when it has caught something, since only then does it matter. The exception itself says which functions were running: from the helper on, up to the first one of the program (`src/dotmac_core`), each function of the tests must be one step with ready arguments in the source. Otherwise, or if its place can't be read, the helper raises an error that is no assertion, so such a run without a fault isn't accepted, and with a fault earns nothing. What the program calls in the tests after that is the program running. Functions of Python's own library on the way are passed over, and don't end it: the builder showed that `copy`, `singledispatch` and a dataclass lead back into the tests. (The first form of this point judged the object before the call. `807de1b` showed that it leads to looking up names as Python does, 460 lines, and it was replaced before its review: DP07.)
3. Under `pytest.raises` stands one step with ready arguments, and a called name is one that this file imports from outside the tests, or Python's own. Everything else goes through the helper.
4. In a class body under a guard, a call is `field(...)`, or a function of the same file that is itself one step; each with ready arguments. That widens the first point above for two tests that need it.

This changes the refusal in DEC-017 of "telling the arguments from the call while it runs": the rule is still one on the source, only the place is found while running. **What it guards against** is a mistake of an author, not somebody who hides a catch on purpose; that is for the reviewer. Reconsider if a useful test can't be written so.

**DEC-017, third addition, 31 December 2026: where the hosted gate ends.** The review of `9b62bfa` switched off the step that judges, by a spelling of `if` that the tests of the workflow didn't know. A change that may alter the workflow may always alter its judge too, so no test in the same change can be the last word. Two things together are (DP13):

1. The tests of the workflow know a closed list: each job and step has only the keys and conditions that are written there, in one spelling. Everything else is refused, whatever it means. The same for the lists that the gate reads: exactly the keys that our own programs write, each once.
2. A change to `.github/`, `tools/` or the tests of these is read by somebody who didn't write it, before it is merged, and the pull request names who and what was tried. GitHub can't check that for us; it is a duty of the coordinator.

Not claimed: protection against somebody who can merge and wants to deceive. Declined: a judge in a second repository or a paid service, since one person holds the rights to both anyway (DP07). Reconsider when people from outside may contribute.

**DEC-018 · 31 December 2026 · Core is under the MIT licence.** Michael: "mit license". Replaces the refusal of a licence in DEC-015; the owner of the rights stays Michael Ayoade. Anyone may use, change and sell Core, also in closed products, if the notice stays with it; there is no warranty. The coordinator had recommended Apache 2.0, which also states patent rights; the owner chose the shorter text. A version published under it can't be taken back (DP22). Still open: a qualified person confirms who owns the rights and how far copyright reaches for code that agents wrote. Unchanged: no contributions from outside for now, no release or package publication, and nothing about the Domain and Standards repositories.

**DEC-019 · 31 December 2026 · K19a, settled before its design.** An independent reader wrote 34 cases before seeing the draft (`evidence/K19a-qa.md` on `work/specs`, `9ef6db4`). The coordinator decides the choices that the plan leaves open; all stay within the architecture, and all are as the reader recommended.

1. Only required needs count in a circle of modules (CP05). Otherwise the plan's own examples couldn't stand in one application (Q22). So no order of modules by dependence is promised.
2. K19a fixes the order of extensions and refuses a DocType that arrives extended; K19b adds the fields and judges their source (CP03).
3. That order is by the name of the source, as Python orders text (CP06, CP08): adding a need never moves a column.
4. The version of a module's contract is a whole number from 1; a need gives the lowest and the highest (DP06, CP07).
5. The namespace of migrations is said by the module itself, and a module that stores nothing has none.
6. All that is installed is judged, and again what is enabled (integrity of stored rows comes first). Loosening this later breaks nobody.
7. The host names the enabled modules; every other installed one is not enabled.
8. Which entry, gate and place gate an application has belongs to K16d, which already refuses a missing binding (D-082).
9. Rules in the order: input, modules once, needs (missing, version, not enabled), circles, namespaces, then the rules of K08a, K07b and K08b.

Reconsider if the code of K08b differs from its accepted design in `may_be_absent` or in the order of its rules.

**DEC-020 · 31 December 2026 · A way back carries the name of the module that gives it (D-084).** Two modules, each right by itself, could both call their way back to `sample.node` "notes", and could then never be installed together, not even with one of them off. That breaks CP05 and CP10: independent authors can't know of each other. An added field already avoids it by carrying its source (`Member.key`), and one rule serves both (CP03, DP03).

1. In the whole, a way back is called by its plain name if its link belongs to the module of the DocType it points to, and otherwise by `module.name`, as an added field is: `sample.node.alpha.notes`. The module is the first part of the key of the DocType with the link; nobody types it.
2. "There once" and "must not be a field too" are judged on that whole name. So a field that `sample` adds later never breaks a module that points to it (CP08).
3. K07b judges what it can see: the structures it's given and the DocType's own fields. K08b judges the whole name against the fields of the DocType as it is in the registry, those of other sources included.

Declined: refusing with a better message, since the installer can't repair it; and a name of the host's choice, since it's a second road. Reconsider if a program outside must read a way back by a name that doesn't show the module.

The search for more of the kind looked at twelve places (K08b's paper, `111fddb`). One stays, and is kept as a known limit of DEC-010: `alpha` and `beta` each bring their own copy of an absent, optional module's DocType, and the copies differ in revision or class. Both together are refused, though neither needs that module. Two modules that import the DocType from its owner never meet it, and a copy of another module's description is a second source of truth (CP03). Loosening the rule would let a wrong description pass in silence (CP07), and can still be done later without breaking anybody. Reconsider when a real module has to describe another's DocType without importing it.

**DEC-021 · 31 December 2026 · K19b, settled before its design; DEC-019 corrected.** An independent reader wrote 37 cases (`evidence/K19b-qa.md` on `work/specs`, `eb634b9`). The ten choices are decided as the reader recommended:

1. A contribution names the DocType by its key, so an optional module needn't be imported (CP05).
2. Fields that a customer defines have one source name that the core reserves, `custom`; no module may be called that, and data has no place to say a source (CP02, CP03).
3. **An added field has a default.** Otherwise a stranger's compulsory field stops a module from making its own record (X6, CP05). What a customer wants filled in is a rule of an operation (CP01). Loosening later breaks nobody.
4. A duplicate binding is one source that adds twice to one DocType. Bindings of the host are K16d's.
5. Declared needs are checked by the assembly; what Python imports, by a check of the source that a module runs on itself. The limit is written down.
6. A link in a customer's field counts as an optional need.
7. A contribution to what is off or absent is shown in a list, as an inactive link is (CP07).
8. No way back for an added link: nobody needs it (DP07). If it ever comes, its module is the source of the link, not the first part of the key as DEC-020 says for a DocType's own link.
9. Records with added fields are made by `record_from`; no second typed road (DP03).
10. A contribution's own rules, and whether its module says the needs of its contributions and links, when the module is declared: they need nothing else, so the author is told and not the installer (changed the same day, after the design). Whether the DocType is there: before rule 6 of K19a.
11. The application has to be told what the customer adds, also if it is nothing: forgetting it would drop the customer's fields without a word (CP07).
12. After the review of `95664cf`: a module that needs another optionally may only have links to it that can be null and have no reference as default. That is refused when the module is declared, since the module alone shows it (Q34 of K19a and X23 of K19b are answered earlier). A link in a customer's field follows the same rule always, so no customer field can stop a module from being switched off. K08b keeps its rules for a graph that is made without modules.
13. A module that adds a field and names a way back alike is told when it is declared, by `Reverse.key`. K08b's last rule stays.

**Correction of DEC-019, 5 (D-085).** A module no longer chooses a namespace for its migrations: two strangers could choose the same, and the installer couldn't repair it. The namespace is the module's name, and the module says only whether it stores anything (CP05, CP07). [ARCHITECTURE](../kernel-plan/ARCHITECTURE.md) already speaks of one stable namespace. The refusal in the row is kept in a stronger form: two modules can't share a namespace, because a module is installed once. The name of a module is its identity; two strangers with one module name stay a clash, as with packages.

For K09a: the revision of a DocType doesn't say which added fields it has (X30), so a codec isn't chosen by key and revision alone.

**The rule behind D-084, D-085 and X6.** For everything that a module may name, demand or claim, the paper of a row says what happens when two strangers do it. The early reader tries two authors on every such place. Owner: the coordinator, in each brief. Next case: the design of K19b. Pending.

**DEC-022 · 31 December 2026 · What a machine proves about a noticed fault, and what a reviewer does.** Replaces point 1 of DEC-017, the first point of its first addition and its whole second addition. Points 2 to 5, whole runs and the hosted gate stay. Five forms of "one call with its arguments ready" were rejected by five independent reviews, and the last one weakened about 50 tests (D-087). An independent architect compared four options without knowing the coordinator's preference, and tried them on Core.

1. A fault is noticed when a test that passed without it fails by an assertion of the tests, in its call phase, in a whole run. The test, the file, the line and the text are kept.
2. Each module is also written back without a fault, by the same road and in the same pool as the faults. Unless every such control is "not noticed", the run is no evidence (D-088).
3. No helper of the tests gives back an exception as an answer. `gives` returns what a call gave and fails if it raised; `said` tells what was raised from what was returned.
4. The machine doesn't prove that the assertion states the rule that was meant. An independent reviewer reads the 89 of D-073 one by one, each credited line whose text is a caught exception or a traceback, and every changed test. A test that compares the text of the source earns nothing.

**What this gives up, plainly:** nobody enforces any more that a guarded call has its arguments ready. A fault that breaks an argument may be credited under another rule's name. The suite is then truly red because of that fault, since the program is the only difference with the run without it; but it may be the wrong test that says so. D-078 is narrowed by this, not solved. G4 (every deliberate fault detected) and the closure cases 1 to 4 of [REVIEW.md](../assurance/REVIEW.md) stay as they are written; "intended" in case 2 rests on the reviewer. **Never claimed:** that every rule has an assertion of its own, or that a test that fails now and then can't earn credit. Both Python versions have to notice each fault.

Why this isn't a lower bar for G4 (DP13): the withdrawn rule was the coordinator's own addition of the same day, it never proved what was meant, and keeping it cost protection that was there. Declined: a sixth form of the rule; and no helper at all, since some faults only make a right call raise, and would then never be noticed by an assertion. Reconsider if a control fails, or if a reviewer finds a credited fault that no test would catch.

**DEC-022, added after three more reviews, 31 December 2026: without a fault, every test passes.** The reviews of `f55bf9e`, `d93ee28` and `9fc3053` each found another way in which a test that had not passed gave its credit to one that had: a skip in teardown, a name that follows the hash seed, and parameters whose order the program decides. All three need a test that is skipped or not verified without the fault. The unit tests have none, so nobody needs the allowance (DP07, DP13):

1. The run without a fault is refused unless every collected test passed, each name once, with no skip, xfail or other unverified step. The separate account of skipped tests goes.
2. Every run of the tool has one hash seed; the ordinary test run keeps a random one. "Not noticed" is said of exactly the same tests, by name.

This is stricter than point 3 of DEC-017, which asked for one passed test and no failure. What stays with the reviewer: a test file runs the program while it loads, so the program can decide what stands behind the name of a test, by its parameters or by which function gets the name. "A test that passed without the fault" means the test of that name. The suite is then red because of that fault, since nothing else differs, but the name may mislead.

The review of `f099817` rejected it for the second of those two, with `test_rule = regular if thing.LIMIT == 1 else fallback`. Accepted: the text spoke of parameters only. Declined: a change of the tool. G4 asks that the fault is detected, and it is; what a test means isn't for the machine (point 4 above). In Core all 624 test functions stand under their own name at the top of their file, looked up on 31 December 2026, and the same holds on the branches of K07b and K12a; a reviewer refuses a test that chooses its function by the program. Reconsider if a test must be skipped on one of the supported versions; it then belongs outside the unit tests of the fault run.

**DEC-023 · 31 December 2026 · How far the proof of combined faults goes (D-092, D-093).** The fault tool changes one small thing at a time. Reviewers then planted faults by hand that show only in a combination. Each round of new cases closed those that were named, and the next round found others: 3, then 11 of 29 in `check_structures`; 8 of 19 in `place.py`. One can always name another, such as "skip this rule when three kinds are there and one stands twice". So "100% of meaningful faults" (G4) gets a boundary that can be checked (DP03, DP07, DP13).

1. Where a rule judges several things together, or an answer depends on what came before, its paper names a **small world**: which items, how many at a time, which changes between two calls. It is as small as holds every rule, every kind, each pair of kinds, two authors who don't know each other, and the bad item first, in the middle and last.
2. A test goes through **all** of that world and compares each answer, and its words, with one worked out in the test from the paper: plainly, another way than the program does it, and never by calling the program's own parts. A person who didn't write the program reads that against the paper.
3. A planted fault that gives a wrong answer inside the world must be noticed; one that passes blocks. One that shows only outside it doesn't block, unless a real use or a likely mistake lies there; then the world was too small, and it grows.
4. The world stays quick: a few seconds for all of it, since the fault run repeats it. Where that can't be, it is cut by a rule that is written down, not by chance.

*Addition, the same day, after the review of the worlds of K06b, K07a, K08a and K15a.* Of 186 planted faults 28 passed, most from one cause: the test had made its expected answer with a class of the program (`Rejected((Blocked(...),))`). A fault in that class changes both sides alike. "Never by calling the program's own parts" therefore includes its constructors: an answer is taken apart into plain things, its class by `type(x) is C`, each field by its value and its type (`1 == True` hid a wrong version). What was made is looked at too, and not only that something was made. And a world is quick: half a second for each row, one second for K08b and K12a. It runs last, so only for faults that no other test notices.

The reviews of the other worlds the same day (14 of 92 passed in K05.1b, K05.1c and K06a, and 4 more only crashed; 12 of 72 passed in K12a, 10 of 55 in K08b) give four questions for whoever draws a world: what does this module remember; what do two objects or two calls share; what does it hand to a constructor; and who are the two different people, modules or absent owners here? Each planted fault stands in the evidence by place and change, so that a reader can repeat it.

Three further questions, each from faults that passed in a review of 31 December 2026, are answered before a world goes to review. *Is it still equal with exactly one part different?* Every part of every class is left out of the comparison once (K08b: the bond and way back of a connection, the registry and links of a graph; K05.1b: the added fields; K06a: the record class). *What does the very same call answer the second time?* A refused call is made twice, also after a good one, since a cache set before the check lets it through (K07b). *Which names begin alike?* `crm` and `crmplus` stand side by side, so that a comparison by the first letters is noticed (K07b). Whether this prevents the next case is open until a row that had these questions from the start has been reviewed.

The review of K08b also named two ways of writing that the program reads otherwise than a type checker: a class that a function declares `global`, and a type parameter with the name of a class at the top level. Declined as no likely mistake, since the core sees neither from the class; the paper of K08b names both as known limits. The review of K11a found a fault in the program, D-096, in repair.

*When a world is enough* (third round, after 22 of 98 new faults had passed the repaired worlds of K06b, K07a, K08a and K15a, in ever smaller details). A reviewer plants what a careful builder could write by mistake or a real use could meet. A fault that treats one named value of the test in a special way, or changes the text of the program so that only a comparison is fooled, is no such mistake and doesn't block; it is named. A world is accepted when the findings before are closed and at least fifteen new likely mistakes for the row, planted by somebody else inside the world, are all noticed.

The fault tool, its controls and the examples in the papers stay as they are. Declined: more hand-made cases for each review, since that has no end; random worlds, since a failure must come back the same; and leaving combinations to the reader, since K12a guards who may act in which tenant. Applies to K07b and K12a now, to K08b before its acceptance, and to a row accepted earlier where a fault of this kind is shown to pass. Reconsider if a fault inside a world escapes, or if the worlds make the run miss its 20 minutes.

**DEC-024 · 31 December 2026 · Recurring faults go into the tool, and the sample is written blind (D-094).** Seven reviews of the worlds of DEC-023 ended alike: the program was right, every finding before was closed, and a new sample planted by hand found a few more, nearly always of the same kinds at another line. In the last three, 15 of 84, 14 of 50 and 33 of 125 passed. Two causes. The kinds that come back were looked for by people, line by line. And each reviewer read the tests first and planted what they leave open, which measures the reviewer's skill and never ends.

Decided. (1) `tools/faults.py` makes the kinds that came back in a second row, as it already does with three that reviewers had found: one field left out of equality; a text compared by its beginning, in each direction, or without regard to case; a value that says zero, empty or false taken for one that isn't said; a class compared by its name. It makes each only where the code itself shows that an answer can change, by a rule and never by a list of exceptions kept by hand. (2) That a refused call is refused again is asked by one helper of the tests, not by the tool. (3) The sample of at least fifteen faults in each row stays, a new one after each repair, and all of them must be noticed. From now on its author writes it down from the paper and the source, each with the reason why a careful builder could write it, **before** reading the tests or the evidence. (4) What a reviewer finds beyond that, knowing the tests, is still recorded and closed at every like place, and is a kind for the tool when it comes back in a second row. It asks for no new sample unless it shows a fault in the program, a wrong access or a wrong amount.

Principles: DP13 (no guarantee is dropped), DP33 to DP38, CP02. Challenged before the decision by an independent reviewer, who refused a first form that would have ended the fresh sample; that part was taken over. They also showed that a tool can't promise that a kind never escapes: it covers the forms that it makes, no more. Declined: loosening every dictionary look up, since that is another algorithm; and asking every refusal twice silently, since a call may count. The new kinds are proven like the old ones, by a list written by hand for a small module. Reconsider if the run passes 20 minutes, or if a blind sample still finds a kind that the tool makes.

Added the same day, after the first review of the tool (rejected) and the first blind samples. A field that follows from the other compared fields can't change `==`, so it isn't stored a second time but computed from them, and a private class that nothing compares says `eq=False`. (A first form, `compare=False` on such a field, was withdrawn the same day: by K05.1a a public field that isn't compared makes the value count as changeable. Two builders stopped at it.) Where the paper promises the stored field, or the hash that a data class gets, as K07b does for `Owned`, the field stays and a test holds that promise. No exception in the tool, and no test of something that no paper promises. A comparison whose type the tool can't read is listed by file and line and counted in the result, so what isn't covered is seen. A reason why a fault changes nothing is given for exactly that line and judged by somebody else: of 61 such reasons, 18 were wrong.

**DEC-025 · 31 December 2026 · When a row misses again, sampling stops and the cause is looked for (D-094, extends DEC-024).** The blind samples of DEC-024 noticed 373 of 395 likely mistakes. Seven rows had a clean sample. Five missed again in the next one, at other places, and didn't get better by repairing what was found. An independent review went through all 22 misses: 14 of them no tool would make by a simple rule, four were about equality and hash in three rows, and the tool lacked some of the most ordinary kinds.

Decided. (1) The tool also makes: one operand of `and` or `or` left out; the filter of a comprehension left out; `any` for `all` and the reverse; and `isinstance` where the code asks for the exact class, also of a class held in an attribute and for `issubclass(type(x), C)`. Not made, because most would change nothing: invented filters, wider `except`, `min` for `max`. (2) One shared helper of the tests asks equality and hash everywhere: equal ones made apart are one key in a dictionary, a part without a hash, and unequal ones with equal hashes. (3) The author of a blind sample writes with each fault the promise it would break. The paper is frozen before the sample. A fault is left out only if somebody else shows against that paper, or a shared contract, that it breaks nothing; where the paper isn't clear, the row waits until it is. (4) After a miss every like place is repaired, all findings are planted again and one new sample is taken. If that one misses too, sampling stops and the row is held: an independent review of the paper, the design of the tests, the tool and the code names the cause, which is corrected first. A row is accepted only with a clean new sample. No exception for how serious a miss is, nor for time.

Principles: DP13, DP33 to DP38. The coordinator had proposed that a harmless miss could pass and that each condition of the source be listed by hand. The reviewer refused both: the first drops a guarantee of DEC-024, and the second proves little and repeats what the tool can do. Both were given up. Held now under (4): K05.1b, K05.1c, K06b, K15a and K08b, and later that day K08a, whose third sample, the first with a promise named for each mistake, missed 4 of 18. Reconsider if the run on GitHub passes 20 minutes.

**DEC-026 · 31 December 2026 · What may come in is one shared list, and every operation is asked with all of it (D-094, extends DEC-023).** The review of the cause asked for by DEC-025 planted 98 likely mistakes in the six rows that were held; 39 passed. One cause: a small world goes through what its own module decides, with one plain example of everything it is given. What may be given is laid down in the papers of other rows, and nobody carried that over. So each repair added one example, and the next sample found the next. Tried on two rows, a list of what may come in, crossed with the questions of the row, noticed 24 of 26 where 5 were noticed before; weak proof, since its author had seen most of them.

Decided. (1) One file, `tests/units/lets_in.py`: for each type that the core receives a short list of examples that a paper allows, each with that paper's line: values, states, DocTypes beside another of the same key, fields and names, kinds, IDs, and how many (none, one, two, three). Someone else reads it against the papers. (2) Each public operation and each rule of a row is asked with every example, at every place where that type is given, and on both sides where two are compared. Not every combination of all lists. The expected answer is still worked out in the test. "Outside" in a paper names only what no paper allows. (3) An example that is missing is added to the list and asked in every row. (4) Unclear lines of the papers are made clear before the next sample, and no promise is dropped to pass. A promise about an object that is gone holds where a row's paper gives it; where none does, `TRUST.md` decides, which only the owner changes. (5) K05.1b, sixteen modules, gets three blind samples instead of one. (6) From K17a and K10a on, the paper has the table of operations and rules against that list before the first test. A cell that nobody can fill in is a gap in the paper.

Principles: CP04, CP05, DP13, DP33 to DP38. Declined: tests for each sentence of a paper alone, since of 13 mistakes against one sentence none passed, and of 10 against a count or a sentence together with another paper five did. Only the new blind samples show whether this works.

**DEC-027 · 31 December 2026 · The shared testing approach is proven by people who don't know it (P1, D-094).** The owner set the priority: prove that the shared approach works independently, clear the nine reopened assignments, and restore the normal pace of the Kernel. The proof has its rules before any result is known.

Decided. (1) New blind samples of at least 15 likely mistakes for each row are written now, while the builders work, from the paper and the source alone. Their authors know neither the tests, nor the shared list, nor DEC-026. They are kept apart, the builders don't learn of their content, and the hash of each is recorded here before the builder names a head. What was planted before is taken out by comparison. (2) Each sample is planted twice: on the tests just before the shared list, and on those with it. So it is seen what the approach adds. (3) A row is accepted by DEC-024 and DEC-025 only: all noticed, by assertion. (4) The approach counts as proven when the rows of at least three builders have such a clean sample. If two rows miss for want of an example that a paper allows, or of a question that the table should have asked, the approach itself goes back to review, before more rows are repaired. (5) Rows are accepted one by one in the order of the queue; none waits for all nine. The work on K06a moves to a second builder, since K05.1b and K05.1c come first and one builder had all three. (6) New work that needs no accepted predecessor, as the table of DEC-026 (6) for K17a, K10a, K19a and K19b, goes on beside this.

Principles: DP13, DP29 to DP38. No check is loosened for the pace.

**DEC-028 · 31 December 2026 · Acceptance comes before new work (P1, changes DEC-027, 5 and 6).** The owner's concern: much work, no new acceptance; 3 of 49 rows are accepted, and nine need only their proof. A look at each row showed two causes of the coordinator's own making: K05.1b, the first in the queue and the longest, held up rows that were further on; and the findings of the renewed fault tool were gathered but not given to the builders, so that they would have stopped every row at its last step.

Decided. (1) Until the nine are accepted, no further assignment starts and no other work takes a builder, a reviewer or computer time from them. K17a stops where it is; the papers of K19a and K19b are finished, since they need neither. (2) A row that was accepted before and is held only for the strength of its tests is accepted again as soon as its own proof is complete, also while a predecessor is held for the same reason alone. Its own proof is its modules, its sample and its part of the full run; the behaviour that it relies on was accepted and hasn't changed. If a sample shows a fault in the behaviour of a predecessor, the rows that rely on it wait. K06c and K11.0 already stand accepted in this way. (3) A finished row goes to its sample at once, not with its neighbours. (4) The open findings of the tool go to each builder with the row. (5) Three counts are kept in each report: rows accepted, rows with a clean sample, rows whose builder is done.

Sealed samples, SHA-256, before any was planted: K06b and K15a `df7065c7…1e31`, K07a and K08a `921add43…27e7`, K08b `10565c82…3d95`, K11a and K11b `16f0ea70…c466`, K12a `e682afeb…80f1`, K07b `e8590c9e…25bb`, K06a `cf1c9cdb…d2aa`, K05.1b in three parts (sameness; record and schema; the fields) `e72cec51…7155`, `c3e40b32…04c1`, `83c400b9…fd93`.

Principles: DP13, DP29 to DP38. Every requirement for acceptance stays as it was.

**DEC-029 · 31 December 2026 · The extension of the fault tool is qualified before a row is accepted, and joined to the gate afterwards (D-094, carries out DEC-024 and DEC-025).** The extension was refused twice by independent reviewers. The part that plants and judges holds; what fails both times is its own reading of types: for none of the 41 comparisons with `None` in the source did it make a fault, a few comparisons are neither judged nor listed, and a few faults change more than they say.

Decided. (1) No third patch. The types come from mypy, which the project already runs, read from its result for the unchanged source. Wrapping the source in `reveal_type` was the first idea; the reviewer showed that it changes how types are narrowed. What mypy leaves open is listed. (2) The smallest form: the runner of `main` as it is; direct changes for the four kinds of DEC-025; one classifier of comparisons for DEC-024, which both makes the fault and lists the gap; and a separate mutator of equality that asks the real data class for its fields. Dropped: the comparison by the end of a text, which nobody had asked for. (3) A count made without types, of every comparison, condition and data class in the source, must equal what was judged plus what was listed. (4) It is qualified on its own, with a small module written by hand that holds every counterexample of both reviews, and an independent review that also looks at whether each fault changes just what it says. Then the pinned generator is run for each row, on both versions, and its result is evidence for that row. (5) It joins the gate in a change of its own (DP34). `main` keeps its gate until then.

Principles: CP03, DP07, DP13, DP34, DP38. The coordinator had proposed to accept rows with the gaps read by hand. Declined by an independent reviewer: it changes a requirement that DEC-028 says stays, and nobody knows all the silent gaps. Every requirement of DEC-023 to DEC-028 stays.

**DEC-030 · 31 December 2026 · The crossing ends, two checks are asked once for all rows, and the measure goes to the owner (D-094, replaces DEC-026, 2 and 3).** The blind proof of DEC-027 noticed 78 of 94 likely mistakes without the shared list and 80 with it ([figures](../kernel-plan/evidence/D-094-proof.md)). A second independent review went through all 84 misses so far and corrected its own first advice, on which DEC-026 rested: what a list holds doesn't carry over to the next sample.

Decided. (1) The crossing isn't extended. What is built stays, since it is green and costs little. K08b keeps its one table. The tables in the papers of K17a, K10a, K19a and K19b stay too: they settled thirteen open cells. (2) Two checks are built once for all rows, since each closes a whole kind: every right use of the core in a unit test is asked in a way that a crash becomes an assertion (15 of the 45 blind misses were noticed only by a crash), and every public signature is held against a table written by hand from the papers. (3) Then near misses and silence, if a trial on K08a carries: a new author seals 40 mistakes first, and it goes on only if at least half of what passed before is noticed. (4) Nothing else is rolled out to several rows before one row has shown, by a sample of somebody else, that it helps. DEC-026 wasn't tried so, and that was the coordinator's mistake.

**Pending, for the owner:** the clean sample that DEC-024 and DEC-025 ask for. By the reviewer's estimate 7 to 9% of likely mistakes still pass after (2) and (3), so that a sample of 23 is clean in one or two tries of ten, by luck and not by quality; five rows had a clean one and missed in the next. The measure was the coordinator's addition. The rule of [DELIVERY.md](../kernel-plan/DELIVERY.md) is that all generated, meaningful faults are detected, with the generator itself protected. To change what an acceptance promises is not the coordinator's to decide. Until it is decided the requirement holds, and no row is accepted against it.

Principles: DP13, DP33, DP38.

**DEC-031 · 31 December 2026 · Every known fault is noticed; the blind sample measures (D-094, replaces "all of them must be noticed" in a fresh sample in DEC-023 (3), DEC-024 (3), DEC-025 (4) and DEC-027 (3), and settles what DEC-030 left pending).** Authority: the coordinator put the choice to the owner with its price; the owner answered "use master doc and decide".

*What the master says.* [DELIVERY.md](../kernel-plan/DELIVERY.md) asks for 100% detection of meaningful deliberate faults, all generated ones detected, with the generator itself protected. DP13 forbids redefining success to meet a deadline or improve a metric. DP04 asks that what stays unknown is said. DP19 asks for an exit condition before another round. DP38 asks that ineffective controls are recorded and changed.

*Why this isn't a lower bar for the sake of time.* The clean sample can't prove what it was meant to. Likely mistakes have no end, so that no finite set of tests notices them all. Drawing again until a sample is clean selects luck: five rows had a clean one and missed in the next. It would be refused with no deadline at all. What the master asks for stays whole.

Decided, for every row of the Kernel. A row is accepted when, besides all other gates:
1. **every fault that is known is noticed by an assertion:** all that the fault tool makes on `main`, all that its extension makes once it is qualified (DEC-029), and every fault ever planted by hand for the row, its samples included. One that changes nothing is left out only by the judgement of somebody else;
2. **the two checks of DEC-030 (2) hold;**
3. **one blind sample measured it,** 25 likely mistakes by somebody who knows neither tests nor lists. Every miss is repaired, with its like places in the row, and planted again. A crash counts as a miss. The figure stands in the evidence, whatever it is;
4. **the sample stops the row** if it shows a fault in the program, or if 4 or more of 25 (16%) are missed. Then the cause is looked for, repaired, and a new sample measures it. The limit was set before any further sample was planted;
5. **access is stricter:** in K11a, K11b, K12a and every later row that decides who may do or see what, no miss may let somebody in wrongly, give a right, or show another tenant's data. One such miss is repaired and asks for a new sample, until one has none.

*What an acceptance no longer says:* that the tests notice every likely mistake. About one of ten subtle ones may pass them. Review, the integrated tests and the later rows are what is left against those.

*The samples already planted* count as measured, by the same limit: K06b 3 of 23 and K15a 2 of 23 stay below it. K07a, 4 of 25, and K08a, 5 of 23, don't, and get a new one after the two checks. Samples of earlier versions don't count.

Principles: DP04, DP13, DP19, DP25, DP38. Reconsider if a later row or a user meets a fault that tests of an accepted row should have noticed.

**DEC-032 · 31 December 2026 · The extension of the fault tool measures while the tests run, and reads no types (D-094, replaces DEC-029, 1 to 3).** The third form, with the types of mypy, was refused too. Three reviews, one cause in all: the tool decides from the source, before anything runs, that a change can't matter, and is wrong somewhere (now 8 of the 14 comparisons with `None` that it passed over). And a change written into the source may evaluate something twice or meet a name that is taken.

Decided, as an architectural decision after the third round. (1) Nothing is decided beforehand. Each comparison, membership, test of a class, condition and quantifier in the source is a place, counted by a plain walk of the tree. (2) At a place the tool puts a call of a small helper under a name that nothing else has. It gets the very values, each evaluated once and in the same order, and knows the right answer and that of each kind of fault. (3) One run of all tests with all helpers in place, each giving the right answer, notes at which places and for which kinds the two answers ever differed. (4) Where they differed, the fault is planted for real, alone, and judged by the runner of `main`. (5) Where they never differed, no test has an input that tells the two apart. That is listed by file, line and kind, and each entry gets a test, or the judgement of somebody else, against the paper, that no permitted input can tell them apart. So nothing is silent: places times kinds is the sum of planted, listed and not applicable by the form of the expression. (6) Equality with a field left out stays as it is by the real data class, with its two faults repaired. (7) Qualified as DEC-029 (4) says, then used as evidence for each row, and joined to the gate later.

*The limit of this road (DP19).* If this form is refused for a cause of its design, there is no fifth. Then the extension is a finder and no condition of acceptance, and the coordinator puts that to the owner with its price.

Principles: DP03, DP04, DP12, DP19, DP34. Declined: a third repair of the reading of types; planting everything without measuring, since hundreds of changes without effect would have to be judged by hand.

**Outcome, 31 December 2026: refused, for its design.** An independent reviewer showed that two equal answers don't prove that nothing can tell them apart: what is left out may also have done something. There were faults of the building besides: a measured copy that behaves otherwise in rare cases, a call counted twice and credited, places dropped in silence. So the limit above holds. There is no fifth form. The three branches stay as finders: what they find is repaired, and nothing they leave out is claimed. Whether an acceptance may stand without the qualified extension of DEC-024 and DEC-029 is put to the owner. Until the owner answers, the requirement holds and no row is accepted against it. The tool on `main` and its gate are untouched by this.

**DEC-033 · 31 December 2026 · Near misses and silence aren't rolled out; crashes are closed on every road (D-094, carries out DEC-030 (3) and DEC-031).** The trial on K08a missed the limits set beforehand ([figures](../kernel-plan/evidence/D-094-proof.md)).

Decided. (1) Near misses and silence stay in K08a, where they are built and green, and go to no other row. (2) Right uses as claims and the table of signatures stay conditions for every row, as DEC-031 says. The table added nothing in this trial; it isn't dropped because of a bad result, since it closes one kind whole and is short. (3) The first check was too narrow, partly by the coordinator's own instruction, which allowed `pytest.raises`: another exception goes through that as a crash. A claim now also covers a property that is read, an operator, `[...]`, `hash` and `repr` of the core's objects, and a refusal is asked so that any other exception is a failed assertion. An answer is kept in a name before it is compared, so that showing a strange argument can't end the test. What the check of the syntax tree can't see is said there. (4) K08a isn't measured as good enough: 7 of 40 (17.5%) is over the limit of 16%. Its misses are repaired with their like places and planted again, and a new sample of 25 measures it. (5) No further kind of shared test is invented for these nine rows. What is left is the repair of each row's own known misses.

Principles: DP04, DP13, DP19, DP21, DP38.

**DEC-034 · 31 December 2026 · A list of forbidden effects per row, and an end to sampling; two conditions go to the owner (D-094).** K07a missed 5 of 25 and K08a 7 of 25 in new samples, after 90 of 90 known mistakes were noticed. Two reviewers judged the cause and the measure apart from each other ([figures](../kernel-plan/evidence/D-094-proof.md)). Both: the misses are real; the tests don't tell neighbouring meanings apart; with the ban on all earlier mistakes each round got harder (the same early tests of K08a missed 0 of 18 in the first round and 12 of 24 in the last); a sample of 25 with a limit of 16% proves little either way; repeating it selects luck.

Decided by the coordinator, since it only adds. (1) All misses are repaired by their cause and replayed. (2) Each row gets a finite list in its paper of what it must never do, read, refuse or accept, written by somebody who doesn't know the misses, each line tested. K08a first; it goes to other rows if a sample of somebody else shows that it helps (DEC-030, 4). (3) No row is sampled again and again: after the next sample there is no further one, and a row over the limit goes to the owner with its figure. (4) For access every miss that lets in, gives a right or shows another tenant's data stops the row, whatever the figure, and the list is compulsory there.

**For the owner, since each eases a condition after a bad result (DP13).** (a) The next sample is drawn without the ban on earlier mistakes: two new authors, 25 each, repeats shown apart, the same limit (8 of 50 stops). (b) The extended fault tool, refused four times, is a finder and no condition of acceptance (DEC-032). The tool on `main` stays mandatory at 100%. Until the owner answers, both conditions hold as they stand, and sealed samples stay closed.

Principles: DP04, DP13, DP19, DP34, DP38. One reviewer would drop the limit and keep the sample as a finder; declined, as the wider weakening.

**DEC-035 · 31 December 2026 · Both open conditions of DEC-034 settled by the master (D-094, replaces the sample rule of DEC-031 (3) and (4) and the condition of DEC-029).** Authority: the owner got the two conditions, what is given up and one question, and answered "use master doc to resolve questions".

*The extended fault tool is a finder and no condition of acceptance.* [DELIVERY.md](../kernel-plan/DELIVERY.md) asks that all generated, meaningful faults are detected by a protected generator. The tool on `main` is that; it stays at 100%, and so does the gate. The extension was the coordinator's addition and never guarded anything, so that no gate is weakened (DP13, DP34). [Formal acceptance first](../../ROADMAP.md#formal-acceptance-first) says that an optional enhancement becomes work of its own. What the refused forms found stays repaired.

*One last measure per row, drawn differently, with the limit unchanged.* 50 likely mistakes by two new authors, 25 each, of two different models. They get a copy of the source and papers without tests, and no word on earlier mistakes, which they may repeat. Repeats and new ones are shown apart. A row stops at 8 of 50 (16%); a crash is a miss; every miss is repaired by its cause and replayed. There is no further sample: a row over the limit goes to the owner with its figure (DP19). K06b and K15a passed the harder one, 3 and 2 of 25, and need none. K05.1a, K06c and K11.0 stay accepted.

*The samples already sealed* were drawn with the ban on earlier mistakes. They are opened before the last measure, as finders: all their misses are repaired. They don't count for or against the limit, whatever they show; their figures stand in the evidence.

*Access is stricter,* as DEC-031 (5) and DEC-034 (4) say: for K11a, K11b and K12a a miss that lets somebody in, gives a right or shows another tenant's data stops the row, in either sample.

*Given up, and said in every acceptance:* no proof that each small mistake of the kinds of the extension would be noticed; and the last measure is easier than the one before, since repeats count.

Principles: DP04, DP13, DP19, DP25, DP34. Reconsider if a fault turns up in an accepted row that its tests should have noticed.

**DEC-036 · 31 December 2026 · The unit of delivery is a complete, usable set: Core is delivered in releases, 0.1 first.** Authority: the owner's direction of this day. The boundaries are the coordinator's, as the owner asked that they respect the dependency graph.

| Release | What somebody can do with it | Rows |
|---|---|---|
| 0.1 | Typed records with extensible fields | K01–K05, K05.1a–c |
| 0.2 | DocTypes, relationships, registry and lifecycle rules | K06a–c, K07a, K07b, K08a, K08b, K15a |
| 0.3 | Composition of modules | K19a, K19b |
| 0.4 | Contracts of identity, tenancy and permissions | K11.0, K11a, K11b, K12a, K13a, K13b |
| 0.5 | Storage and transactions, with tenants kept apart by the database | K09a–d, K10a–c, K12b, K12c, K07c |
| 0.6 | Commands, audit and events | K16a–d, K17a, K17b, K18a–c |
| 0.7 | Creating, reading, changing and deleting, transitions, relationship operations, administration of access | K14a–d, K15b, K07d, K12d, K13c |
| 1.0 | The whole Kernel, composed and qualified | K19c–e |

*Two changes to the owner's list, both from the queue.* Commands, audit and events come before reading and writing, since K14a needs K16d, and that needs K17b and K18b. K15a needs only K06c and goes into 0.2. Release 0.4 describes and compiles rights; the database enforces them from 0.5 on, and 0.4 says so. K09a needs K19b, so that 0.4 and 0.5 can be built side by side.

*Rules.* Every cycle aims at a release, and the smallest complete set is finished before the scope grows. A release is ready when all its rows are accepted, and an independent consumer, which installs the built package and uses public names only, shows what it's for. Accepted rows stay accepted unless evidence breaks a mandatory guarantee. Improvements to engineering have a backlog of their own and hold no release, unless a mandatory gate can't be shown without them. Reports give the time between completed releases, beside the counts of rows.

*Now:* K05.1b and K05.1c go before all else wherever builders, reviewers or computer time are short. The other reopened rows go on beside them, as nothing in 0.1 waits for them. DEC-028 stays: no new assignments, apart from the definition and the consumer of 0.1.

*Not included:* publishing. 0.1 is an internally qualified release candidate; whether and where it's published stays with the owner (DEC-018, DP36).

Principles: DP01, DP13, DP18, DP20, DP33, DP35, DP36, CP05. Reconsider when a release can't be used without a row of a later one.

**DEC-037 · 31 December 2026 · Withdrawal, ended evidence and coming back (D-106, D-107, D-108).** The accepted access contract K11.0 let evidence from before a withdrawal count again under a new identity, and said nothing of a session that its issuer ends early. Two design versions, each judged by two reviewers apart from each other. In the end one said build after named repairs; the other still said redesign, for single points. The coordinator settled each point, and all are worked in.

*Decided; each change denies more and opens nothing.* (1) A live identity says after which moment proof counts, or that none applies; evidence says when its holder first proved himself. The first has to be earlier than the second. A stored contradiction lets nobody in. (2) Ended evidence is stored, refused by K11a at the way in, and asked again by K14a, K16b and K16c. It is kept for the longest life of a session plus the margin between clocks. (3) No ID in access data is used again. (4) A delegation doesn't count while its giver is inactive or all his identities are withdrawn; that is a rule and no setting. (5) No application starts without a stated longest life and clock margin. (6) After a restore, if the replaced database can't be read, everybody proves himself anew.

*Declined:* a setting for how long withdrawn links are kept. It would let a customer limit the rule that a link never goes to a second person (CP02), and nothing needs it yet (CP07). They are kept until the open question is answered: whether a print that can't be read back is enough for somebody who left. That is for a lawyer, and holds only this part of K12c.

*Consequence.* The [design](../K11.0-withdrawal.md) holds the exact texts; K11.0 itself changes together with the program. K11a is repaired, tests first, with K11b's sentence; K12a and the later rows follow the design. A sign-in service that can state neither the moment of proof nor its longest session can't be connected.

Authority: DEC-008, DEC-012, DP23. The owner is told of the changes to K11.0 and may reopen any of them. Principles: CP01, CP02, CP06, CP07, DP13. Reconsider if a real sign-in service can't meet it.

*Added the same day, before the code.* The access reviewer wrote down beforehand what must be refused, and found four ways in although every sentence of the design is followed, and three unclear places. Decided, each denying more: (a) A new proof starts a new session with a new `evidence_id`, which whoever holds the old one doesn't get; evidence under the old ID keeps its old moment. (b) The moment of a key is never later than the proof of the session or key with which it was asked for. (c) `evidence_id` stays the same through every renewal and every exchange; a key made in a session has its own ID and isn't ended with that session, and the paper says so. (d) Proof is compared with the latest moment that any identity of the pair states, withdrawn ones too, so that a reader that lags behind lets nobody in. (e) Only a live identity without a moment, beside a withdrawn one of its pair, is a contradiction. (f) Proof in the future is `NOT_YET_VALID`. (g) The texts for a wrong moment and for an `ended` that gives no yes or no are fixed in the paper of K11a. (a) to (c) are promises of the host: the core can't check them. Principles: CP02, CP06, DP13.

*(d) withdrawn the same day, before it was built.* The design's author showed that it shuts out rightful people for good: a mistyped margin or a jump of the clock writes a moment far ahead, and as an identity never changes, the withdrawn one would keep that moment against every later one of its pair, in recovery too. Only the live identity's moment is compared, as the design first said. Against a reader that lags behind stand the duty of K12c, which must refuse one, and the second judgement inside the transaction (C36, K14a, K16b, K16c). (d) would have caught only one form of such a lag: an identity that is missing from the answer can't be seen by any comparison. Principles: CP02, CP06, DP13.

**DEC-038 · 31 December 2026 · A release is proved by its own tests (D-109).** A delivery set goes out without the later rows, so its promises have to be held by tests that need nothing beyond it.

*Decided.* (1) A test file imports modules of one release and those before it; a test that needs a later row stands in a file of that row. (2) Before a row counts for its release, the generated faults of the release's new modules are judged once by the test files of that release alone, beside the hosted run, which judges by all. What passes gets a test or a stated reason. (3) It is done once for each release candidate, not for each change, and is no new sample. For 0.1 it is done: 1,046 planted, 11 passed, all closed.

*Trade-off.* About an hour of computing for each release, against promises that only later tests hold. Making it a gate of every change was declined: it would cost each change what one release needs (DP29, DP33).

Authority: DEC-008, DEC-012. Principles: CP05, DP13, DP33, DP39. Reconsider if two releases in turn find nothing.

**DEC-039 · 31 December 2026 · How the stop of K11b ends (D-102).** Authority: the owner was told what the miss is and which question was coming, whether the evidence is enough or a further sample is wanted, and answered "resolve this with master doc".

*What the master says.* DP13: nothing is weakened, so a known way in that no test notices keeps the row unaccepted. DP19: an exit condition stands before another round, and time never grants acceptance. DP18 and DP33: no second proof of the same thing. DEC-035 allows no further sample and stops the row for its miss of access; it doesn't say how that stop ends. [DELIVERY.md](../kernel-plan/DELIVERY.md) asks, after three rounds, for a decision on the specification instead of the same review again.

*Decided.* No further sample. The stop ends, without a new question to the owner, when all of this holds on one version, on both Pythons: (1) the miss, and every known mistake that lets somebody in, gives a right or shows another tenant's data, is noticed by an assertion of the row's own tests; (2) each line of "What it must never do" has its test (DEC-034), which is the decision on the specification; (3) the access reviewer, who built none of it, confirms (1) and (2) there; (4) K11a is accepted, and the hosted run is green. If one is missing, K11b stays stopped. If (3) finds one more way in that passes, it is repaired and (3) is done again for it. The same holds for K12a, if it is stopped in the same way.

*Why no sample.* K11a missed 0 of 50, and the access reviewer then found 28 mistakes of access in the two rows that passed. A search by somebody who knows what must never happen finds what a sample doesn't. The figure of K11b's measure stays 1 of 50.

*Given up, and said at acceptance:* it isn't proven that the tests would notice every future mistake; the promises of the host and a withdrawal after sign-in (K16b) aren't covered by this row.

Principles: CP02, DP13, DP18, DP19, DP33. Reconsider if a way in turns up in an accepted access row.

**DEC-040 · 1 January 2027 · Core 0.2 is prepared while 0.1 is repaired.** Authority: the owner's direction of 1 January 2027. It widens DEC-028 and DEC-036 for preparation only.

- **First:** Core 0.1, with K05.1b and K05.1c, what they need and the repairs of related behaviour.
- **Beside it:** the reviews of K07b and K12a, and the design papers of K19a and K19b. K17a stays paused.
- **Prepared now for 0.2:** its definition, an independent consumer written from the papers alone, and the mapping to standards. Work on types, links, registry and lifecycle goes by the reviewed contracts.
- **Joined later:** nothing of 0.2 is joined before 0.1 is qualified. 0.2 qualifies only when each of its rows is accepted and the independent consumer demonstrates it.
- **Shared files have one owner each.** The definition of 0.2 names them. Until then each part writes only files of its own: `docs/releases/0.2.md`, `tests/outside/catalogue`, `docs/assurance/0.2-standards.md`, and the papers of K19a and K19b.

Principles: DP08, DP11, DP33, DP39. Review: when 0.1 is qualified.

**DEC-041 · 1 January 2027 · Seven points of Core 0.2's definition.** Authority: the coordinator, by the master roadmap and DEC-040, on the author's recommendations.

1. **Two lifecycles for one type, or one about an older revision,** are noticed by nobody yet. 0.2 says so. The papers of K19a and K19b say where the rule belongs, since two modules can only meet there; it stands before the first row that carries a move out (K14b). (CP03, DP14)
2. **K12a adds `tenant` to `Ref.at`, `Snapshot` and `BESIDE`.** 0.2 promises them as they are and warns of it. K12a is joined after 0.2 is qualified, so 0.2's wheel never holds half of 0.4. Its review and repair go on. (CP08, DP32)
3. **Of a refusal the type and `setting` are promised,** and the order where a paper fixes it. The English wording never is. (CP07, CP08)
4. **Helpers in the papers' signatures stay internal** unless the definition names them. Adding one later breaks nobody. (DP03, DP07)
5. **`Owner` and "the same DocType" keep their two meanings,** explained where a user first meets them. (DP03, CP10)
6. **A link asks for no revision,** because an ID outlives it; a target with another record fails by its class. Structures are checked. The queue's row of K08b now says so, as its accepted paper does. (CP08)
7. **The preparation is allowed** by DEC-040.

Review: at the verdict on 0.2.

**DEC-042 · 1 January 2027 · What the comparison with standards changes before 0.2.** Authority: the coordinator, by the master roadmap and DEC-040. Evidence: the mapping in `docs/assurance/0.2-standards.md` and an independent second opinion by a model of another maker.

- **A circle of required links stays allowed** in the graph. The mapping proposed to refuse it, because no first record could be made. That rests on a storage rule that nobody has decided: K07a (L2) allows two types that need each other, IDs are given before storing (K06b), and K10b wants two writes to succeed or fail together. K08b says in one sentence that a right graph doesn't promise that an empty application can be filled, and gets cases for a required link to itself, two that need each other, and one that an extension adds with a default. K07c and K14b decide how the first records are made, or refuse such a graph by name. (CP04 under CP02, DP14)
- **One sentence each:** K07b, a way back stands for any number of records; K15a, a state without a way out or that nothing reaches isn't reported; K06a, a released revision never changes. (CP07, CP08)
- **The page of 0.2 says which choices and unions of faults may grow.** A type checker may then ask a user for the new case. (CP08, CP10)
- The other gaps go to the later rows that the mapping names, or don't apply. No conformity is claimed. (DP05, DP07)

Changes my mind on the first point: an authorised rule that a target must always be stored before.

**DEC-043 · 1 January 2027 · References, lifecycles and isolation when modules are composed.** Authority: the coordinator, by the master roadmap and DEC-040, on the author's papers and an independent review.

1. **A field of a DocType whose value is itself a `Ref` has to be a `Link`.** A kind from outside can hold one today, and then the graph sees no link and nobody notices a need that wasn't declared (D-117). K08b refuses it, also where null is allowed, and by what was settled at the declaration, since it asks no kind anything. A reference deeper inside a value is a named limit. Release 0.1 holds neither `Ref` nor a graph, so its promise stays whole. (CP05, CP07)
2. **K19a owns the lifecycles:** one `Life` for each DocType of a module, `NoLifecycle` said aloud, and one that is missing is refused. K15a becomes a prerequisite of K19a. (CP03, CP07)
3. **The check of imports is a row of its own in 0.3,** about import statements only. (CP05, DP03)
4. **Of a refusal the names of the participants are promised too,** never the wording, as in DEC-041. Each name stands somewhere in `str(error)`, whole; where, in which order and among which words isn't promised unless a paper says so. That way a user can check it. (CP07, DP07)
5. **Nothing that one assembly extended may reach another,** also not through the other end of a way back. K19a refuses such an end at the declaration. (CP05, CP08)
6. **A module can't name a way back on another author's type by its key alone.** 0.2 says so. The application can already ask which links point to a type. A form for it only adds, and waits for a module that needs it. (DP07)

Review: at the designs' acceptance and at the verdict on 0.2.

**DEC-044 · 1 January 2027 · One rule keeps applications apart (K19a, K19b).** Authority: the coordinator after the third round on paper, by the master roadmap and DEC-040. Evidence: the author's comparison of four rules and two independent readings.

- **What an application extended is no constant.** K05.1a refuses, in a setting, a default, a value or a choice, whatever can change. An `Assembly` puts a private mark on each added field that this check takes for no constant; the mark stays through `extended`, `part` and copies. That closes the nine roads that the author and the reader found, without a walk and without a guard for each. (CP04, CP05, CP08, DP07)
- **Nobody of 0.1 or 0.2 notices:** only an `Assembly` marks, and that comes with 0.3. The price: no kind, default or choice can hold an application's DocType; who needs one gives its key.
- **What stays open is said in the paper:** what hangs on a class of the program, a new field that somebody makes from parts, and a declaration that is used twice, each on purpose.
- **The designs of K19a and K19b are accepted** in this form, `f4f5a3f`. Building waits for 0.2 (DEC-040). Whoever reviews the code tries to find a tenth road, since the trial so far is the author's own.
- **K08b names who said an old revision,** also where the DocType isn't there, and asks a kind for its type once. Confirmed as written. (DEC-043, 4)

**DEC-045 · 1 January 2027 · Access tests are judged by a complete table, not by the last finds (K11a, K11b; then K12a).** Authority: the coordinator, by the master roadmap and DEC-035. Evidence: the access reviewer at `2466441`.

- **K11a and K11b aren't accepted.** All 50 earlier mistakes of the reviewer are noticed, but of 22 new ones 15 that let somebody in wrongly passed, 9 in K11a and 6 in K11b. Twelve of them passed the longer tests of `ff1de46` too, which the reviewer had accepted. The program is right. A missed wrongful access stops the row. (DP13, DP34, DEC-035)
- **The cause is the method:** each round repaired the kinds that were found, and the next one found others. So somebody who knows neither the tests nor the finds derives from the program every value that a judgement reads, applies fixed rules of how it can go wrong to each, and plants each place by a script. What is complete is then decided by the program and not by the builder. (DP04, DP25)
- **Ready when** every row of the table that lets somebody in, all earlier mistakes and the 15 are noticed on both versions, and the access reviewer finds the table complete and, in one closing check, no new wrongful access that passes. If one does, there is no further round: the rows go to the owner with the figures. (DP19)
- **Time:** the whole unit tests are measured before and after on the same machine; the full run has to fit GitHub's limit before anything is joined. (D-113)
- K12a gets its tests by the same kind of table.

**Outcome, the same day, at `6d49229`: not accepted, with the owner.** All 525 rows of the table are noticed on both versions, the 408 that let somebody in among them, and the 19 older mistakes that pass are harmless. The closing check planted 60 new ones: 48 noticed, 12 that let somebody in passed, 7 in K11a and 5 in K11b. The program is right.

- Nine of the 12 add the same thing that the program doesn't have: a memory of the module, in which one call can find what another left. They differ only in how it's used. The longest access tests, those that overlap two calls at each instruction, look for the effects of such a memory and can't list them all.
- Three pass an altered issuer on to `ended`. The table called that impossible, wrongly.
- Proposed to the owner: forbid the cause by a check of the source, that these two modules keep nothing between two calls, and add what each question to the host is asked with; then accept without another open search, with what isn't proven said in the evidence. Nothing of 0.1, 0.2 or 0.3 depends on these rows; they belong to 0.4.

**DEC-046 · 1 January 2027 · The named limits of Core 0.1, each judged by TRUST.md.** Authority: the coordinator, by the master roadmap and the owner's page TRUST.md. Evidence: the final reviewer tried all 138 sentences of the papers of 0.1 that name a limit: 109 stay, 16 are texts, 13 were for the program.

- **A limit is no licence.** A sentence that says "not looked into" doesn't take back a promise; TRUST.md decides, and a fault of its kinds 1 to 3 is repaired before acceptance. (DP13)
- **Repaired in the program, at two causes and not at each place:** a choice is judged by one rule wherever it stands (D-119, D-120, and D-118 with them), and everything that a kind carries is compared (D-121). (CP02, CP03, CP05)
- **Five of the 13 stay as they are: types written as text,** as with `from __future__ import annotations`. The owner's plan for K05.1 says, after TRUST.md: keep existing deferred-annotation limits explicit, and refuse a wrong type "wherever the actual annotation is available". The start page says it; both type checkers refuse such a program. Refusing every written text would shut out programs that use that import. (DP19)
- **The texts are corrected,** the worst first: a kind of somebody else's decides what is right inside its values. Three of them are sentences of TRUST.md and are the owner's.
- D-122, errors that can't be copied, is named on the start page and repaired after 0.1.

**DEC-047 · 1 January 2027 · Access tests: the cause is forbidden at the source (K11a, K11b).** Authority: the owner asked which option follows from the master roadmap; the coordinator decides it by that (DP23, DP27). It settles the question that DEC-045 left with the owner.

- **Chosen: a check that these two modules keep nothing between two calls.** Nine of the twelve mistakes that passed add such a memory. Correct the cause and search related cases (DP12), prevent before correcting (DP10), and take the smallest design that meets the need (DP03).
- **Not chosen: searching on until a reviewer finds nothing.** It has no exit condition (DP19), and four rounds already spent are no reason for a fifth (DP21). **Nor setting the rows aside:** both are reopened rows that may go on beside 0.1 (ROADMAP, Formal acceptance first), as long as 0.1 and 0.2 come first (DP08).
- **Accepted when:** the check refuses such a memory in each form that an independent reviewer tries, and passes the program as it is; the other three mistakes, an altered question to the host, are noticed for every question; all twelve and all earlier ones are noticed on both versions; the full run is green; the exact candidate is independently reviewed. (DP11, DP32, DP34)
- **Corrected against the proposal to the owner:** no further open search is required, but a wrongful access that somebody shows by a concrete example still blocks, whenever it turns up. Accepting in spite of one would weaken the gate. (DP13; ROADMAP, Formal acceptance first)
- **The slow tests stay until the check has been shown to refuse and to pass** (DP34). Only then one goes, and only if what it notices is noticed elsewhere.

**DEC-047, outcome · 1 January 2027.** The check of the source was built (`609837c`) and isn't accepted. Of 34 new forms of memory the independent reviewer got 23 past it, and 11 of those past every test; it refuses 7 of 10 honest changes. What it alone noticed were nine memories, so it didn't make the other counts look better than they are. Every question to the host is noticed when altered, 178 of 178.

- **A longer list of what is allowed isn't the answer.** Such a list is wrong in both directions at once, and each round would find the next form (DP12, DP19, DP21).
- **The likely cause lies in the tests of overlapping calls.** At every step of a first call they run a whole second one. It always ends before the first goes on, so a memory that is emptied at the end of a call leaves nothing to see. In the reviewer's cases both calls are halfway at once. To be tried: the second call waits too, at the same step, while the first one ends.
- **Tried before it is built out (DP10):** it must notice the 34 and the nine with the check of the source switched off. If it doesn't, the work stops there; no third means is started, and K11a and K11b go to the owner with the figures, as DEC-045 says.
- **Until then** nothing is taken out (DP34), and K11a and K11b stay reopened. They belong to 0.4; 0.1 and 0.2 go first (DP08).

**DEC-047, the trial · 1 January 2027: 41 of 43, so the work stops and the question is with the owner.** Tried on copies, on both versions, with the check of the source switched off; nothing of it is committed.

| | The tests as they are (3.12) | Both calls halfway (3.12 and 3.13) |
|---|---|---|
| the 34 forms of memory | 13 | 34 and 34 |
| the nine that the check of the source alone had noticed | 0 | 7 and 7 |
| seconds for the four files of tests | 21 | 39 and 38 |

- **The cause was right,** for what two overlapping calls share: of that kind one is left.
- **Two still let somebody in and pass.** In one, two overlapping calls change each other's time; the tests give both callers the same time, so nothing shows. A trial with a clock for each caller shows it. In the other no calls overlap: a gate keeps something at its first refusal, and another gate of the same issuer uses it later. That cause was read in the code and not yet shown by a test.
- **The rule for stopping was written before the trial,** and 41 isn't 43. So nothing is built on it by the coordinator's own decision (DP13, DP19).
- **Proposed to the owner:** build it, with one test for each of the two, as the last step; the acceptance conditions of DEC-047 stay as they are, without another open search. If one of the 43 still passes after it, K11a and K11b stay reopened until 0.4 is worked on. Nothing of 0.1, 0.2 or 0.3 waits for this (DP08).

**DEC-048 · 1 January 2027 · A separate check of each candidate against the master principles and current decisions.** Authority: the owner's direction of this day.

- **Who and when:** an agent that neither built nor reviewed the candidate, at dispatch and at handoff, on the exact revision. It runs beside the technical review, never after it.
- **What it reports, for each finding:** the requirement or decision that applies; the changed files and claims it affects; the concrete mismatch, with evidence; whether it blocks acceptance or is a recommendation; the smallest correction.
- **What it doesn't do:** repeat the code review, invent criteria, or hold work over an optional improvement.
- **After it:** the coordinator settles each finding by the decision that owns the matter. Only a genuine blocker goes back to the builder.
- **First case:** the third candidate of Core 0.1, on the release boundary (DEC-036), the limits of recovery (DEC-028), the sampling rule (DEC-035) and the standards that apply.

Principles: DP01, DP11, DP18, DP32, DP33. Reconsider if it adds waiting time, or finds nothing in five candidates in a row.

**DEC-048, first case · 1 January 2027 · Core 0.1 at `797aada`.** The release boundary, the limits of recovery, the sampling rule for K05.1a and the standards conform. Five written requirements were missing from the coordinator's plan. Each was read at its source and stands; none holds the repair or its merge.

| Before | Missing | Owner | Done when |
|---|---|---|---|
| K05.1a is accepted again | DEC-038 (2): the faults of all 19 modules of 0.1, judged by the tests of 0.1 alone, on the final revision | the reviewer of the fault tool, beside the hosted run | each is noticed, or gets a test |
| the same | DEC-031, every known fault: the list of this row, last replayed on `73abde0`; `unchangeable.py` and `same.py` have changed since | the builder of the repair | replayed on the final revision, each noticed by an assertion, and recorded |
| the same | [DELIVERY.md](../kernel-plan/DELIVERY.md), a reopened row: which accepted rows stand on what was repaired, and what that means for them | the builder writes, the reviewer of the whole judges | one note in K05.1a's evidence |
| K07b and K08b are accepted | ROADMAP, readiness stages: proof on their real, accepted dependencies. Their green runs stood on K05.1a before its repair | their builders, after the merge of 0.1 | `main` merged into each, the difference reviewed, a full run green |
| the same | DEC-035: who wrote the 50 mistakes, their digests, and why fewer count | the reviewer gives the facts, the builders write | in the evidence of both |

The wheel of 0.1 doesn't wait for the last two. The three sentences for [TRUST.md](../TRUST.md) (DEC-046) are the owner's: an error from the program's own data source comes through; a call that is wrong for Python itself ends in Python's own error; what a choice holds is judged when it is declared, and what is put on it later is the program's. The final reviewer finds the promises met without them.

**DEC-049 · 1 January 2027 · An enumeration with a `cached_property` is refused, as a data class with one is (D-120).** Authority: the coordinator, by the owner's page [TRUST.md](../TRUST.md). It replaces D-015 and D-017 where they let it pass.

- **The case, by the rule's reviewer:** a `cached_property` that gives a list, read for the first time after the declaration, is kept on the choice. `append(9)` then changes what a finished rule takes. A frozen data class that does the same is refused.
- **Why it isn't the program's own:** TRUST.md leaves to the program an object that a value only points to. What a choice keeps is stored in the choice, which is the value, and "the state stored in a value is protected". Letting it pass would be an exception, and that is the owner's to give, not the coordinator's. Refusing needs none. (DP13)
- **One rule for both (CP05):** what a class remembers is asked of an enumeration as of a data class, wherever a choice is taken. It also ends what K01.8 had to warn of: that the order of imports decides whether a program starts. (CP02)
- **The price:** an enumeration with a `cached_property` that gives something fixed is refused too, since nobody can know before it runs. The way out is a `property`. Nobody uses 0.1 yet, so it is never cheaper than now. (DP22)
- **What stays:** a program that itself writes an attribute on a choice after the declaration. This rests on the accepted paper [K01.8](../K01.8-choice-field.md), which names it as a limit, and not on TRUST.md: that page has no sentence for it, and "stored in the choice" describes it too. The owner has been offered one.
- **Who decides:** the coordinator and the independent reviewer together ([DELIVERY.md](../kernel-plan/DELIVERY.md)). The reviewer of the rule, who had raised the case, agreed on 1 January 2027: the choice stores the result. Each changed expectation was found right, with no other protection lost.
- **Names too:** the same holds for the class of a name that isn't plain text, the choice's own or that of an attribute on it, at any depth: the choice keeps it, so what it remembers is stored in the choice. Both reviewers found this road open, and the reviewer of the rule accepted the code that closes it (`cc138b1`).

Reconsider if a real program needs a kept result on a choice.

**DEC-050 · 1 January 2027 · The master roadmap answers the questions; the access tests get their last step (K11a, K11b).** Authority: the owner, of this day: all questions are answered with the master document. That covers the question which DEC-045 and DEC-047 had sent to the owner. What the roadmap itself reserves for the owner stays reserved.

- **Decided: build what the trial showed,** both calls halfway at once, and one test for each of the two mistakes that passed it: a clock for each caller, and two gates of one issuer after a refusal. It corrects the cause that was found (DP12), is the smallest step that closes what is known to be open (DP03), and was tried before it is built (DP10).
- **Not chosen: waiting until 0.4.** It would leave tests in place of which we know that they miss 30 of the 43, while the better ones are ready. Nothing of 0.1 or 0.2 waits for this work, and those go first wherever they need the same people or machines (DP08).
- **Accepted when,** as DEC-047 has it: all 43 and every earlier mistake noticed on both versions; every question to the host noticed when altered; the full run green within its limits; the exact candidate independently reviewed. A wrongful access that somebody shows by a concrete example still blocks (DP13).
- **The end is fixed (DP19):** this is one step. If one of the 43 still passes after it, K11a and K11b stay reopened until 0.4 is worked on, with the figures in their evidence. Nobody begins another round before that.
- **The check of the source** (`keeps_nothing.py`) refused 7 of 10 honest changes and isn't accepted. It is taken out in the same change, but only if the new tests notice all that it alone had noticed (DP34). The slow tests stay until that has been shown.
- **Before the code,** somebody other than the builder writes down for the two new tests what must happen, what mustn't, and which wrong program each must catch.

**DEC-051 · 1 January 2027 · What the assessment of earlier work changes for the next five rows (K19a, K19b, K09a, K10a, K09b).** Authority: the coordinator, by the roadmap's "Existing asset and evidence assessment" of this day. An independent planner compared 63 promises of these rows with the owner's earlier applications and their recorded test results, reading only.

- **Outcome:** none can be taken over as it is, and no old result accepts anything here; for 23 a case can be adapted, 16 are replaced, 24 have nothing to start from. Most is saved in K09b: eight of its 14 have old cases that plant a fault and see it refused.
- **Cases and lessons are taken, code isn't.** They are written anew, with the expected answer from today's papers. Some old cases demand the opposite of today's contract: the order of declaration decides, an absent target is refused, an unreadable stored value becomes the default, a returned refusal keeps what was written. (CP02, DP12)
- **First negative cases of K09b,** before its code: an upgrade that finds no revisions and still ends with success; a dependency between two lineages that removes a row of the version table; and a check at start that therefore never runs. (DP10, DP12)
- **The check of imports gets its row, K19.1,** in 0.3. DEC-043 (3) had decided it and the queue didn't have it. K19d waits for it. There are 50 rows from now on. (CP05)
- **To be decided on paper before K19a is built:** whose migration makes the column of a field that one module adds to another's DocType. If the answer asks something of `Module`, it belongs in 0.3; found later, it would change a contract that is already released. (DP02, DP39)
- **K09a and K09b get their papers now;** building waits for their prerequisites. The one for K09a decides first in what form a decimal and a moment are stored, since a plain column may lose what `is_same` tells apart.

Reconsider when the next five rows are assessed.

**DEC-052 · 1 January 2027 · A module that adds fields stores them itself (K19b now, K09b later).** Authority: the coordinator, by the master roadmap. Evidence: two answers to the question of DEC-051, by a designer and by Codex; neither saw the other's, and both came to the same table and the same rule.

- **Decided for 0.3: a `Module` with a non-empty `adds` has to say `stores=True`,** and is refused with the names of the DocTypes it adds to if it doesn't. The values stand in its own namespace. Nothing else of `Module`, `Adds` or the assembly changes. It is the safe choice whatever K09b finds: taking the rule away later breaks nobody, adding it later would break modules that were right. (CP03, CP07, DP39)
- **Direction for K09b:** the module's own migrations make a table of its own, one row for each record of the other module, under the same tenant and ID. The other module's table and migrations never change because of it. Not chosen: a column made in the other's table by the one that adds (it breaks C16, and fails when the other comes later); one open column for all (an added link would be no reference in the database, DP13). (CP03, CP05, CP10)
- **Second choice, if the first is refuted:** a column that the runner makes, worked out from the assembly.
- **Tried before K09b is designed (DP02, DP10),** with two hand-made tables: can any reader get a record of one version with an added value of another? And: a record is deleted while the module that added to it is removed, a new one gets the same ID, and the module comes back; the old value may never appear. If no single rule of the store closes both on every road, the second choice is taken.
- **C16 and the step that ties the rows together:** C16 speaks of a module's migrations; this step is the runner's own, and ordinary links between modules need it too. Whether that reading holds is judged at the design review of K09b, together with its rights, since it reads the IDs of all tenants.
- **Still open, not decided here:** who keeps the definitions and values of a customer's own fields (D-086); the stored form (K09a).

## Recording a material choice

The coordinator adds an entry when a decision affects multiple assignments, changes a shared contract or priority, introduces significant cost or risk, or needs an authorised decision. Link an existing decision record instead of repeating it. Give new entries the next unused DEC number. Preserve earlier entries and cross-link superseding decisions. Record a pending recommendation as pending. Do not treat it as permission to proceed.

```text
ID / date / scope / objective / applicable DP and CP IDs / state
Problem and options including deferral / verified facts / assumptions and uncertainty
Recommendation or recorded direction / decisive trade-off / impact of waiting
Authority and source revision or human decision reference / affected work and owner
Expected result and evidence / recovery path / review trigger / supersedes or superseded by
```

This register grants no approval. Organisational policy belongs in Governance, technical architecture decisions in the affected repository and formal corrective actions in Issues. Human approvals and execution evidence remain in their controlled systems. Reports may read this register and flag a trigger. They cannot amend it.
