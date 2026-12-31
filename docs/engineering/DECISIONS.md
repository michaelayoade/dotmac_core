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
| Roadmap execution | DEC-008 | Earlier requests for fresh owner approval of covered work are superseded. The coordinator still assigns eligible work. P5 selection, publication, deployment and the other decisions listed as reserved in DEC-008 remain with the owner. |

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

The fault tool, its controls and the examples in the papers stay as they are. Declined: more hand-made cases for each review, since that has no end; random worlds, since a failure must come back the same; and leaving combinations to the reader, since K12a guards who may act in which tenant. Applies to K07b and K12a now, to K08b before its acceptance, and to a row accepted earlier where a fault of this kind is shown to pass. Reconsider if a fault inside a world escapes, or if the worlds make the run miss its 20 minutes.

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
