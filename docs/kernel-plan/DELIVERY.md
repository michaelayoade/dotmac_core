# Agent workflow and acceptance

**Use focused checks during development. Require 100% statement and branch coverage and detection of every deliberate fault at acceptance.** Classify each finding before assigning a repair. Record severity and whether it blocks acceptance separately in the [defect register](DEFECTS.md).

## Assign one piece of work

Select the applicable [P1 checks](../assurance/README.md) at assignment. Include the strongest abuse case for a changed trust boundary. Record the result in the existing evidence below. If a shared check is unreliable, suspend the affected claims and trace prior uses before relying on it again.

The coordinator owns [WORK.md](WORK.md), shared integration files and the final decision record. The builder owns one row's implementation, tests and specification. An independent reviewer reads the exact candidate and challenges its guarantees. No builder accepts their own work.

1. Read the repository [ledger](../../README.md), [trust boundary](../TRUST.md), [architecture](ARCHITECTURE.md), assigned row, predecessor evidence and [cases](TESTS.md). Follow the applicable workspace instructions, including scoped knowledge search. Check the current branch, revision and uncommitted changes. Preserve other agents' work.
2. Check the [master readiness conditions](../../ROADMAP.md#readiness-and-verification-stages) and choose an unclaimed Open row. Record owner, reviewer, base revision, file boundaries and readiness. Normally require accepted predecessors. For provisional work, pin the reviewed contracts and predecessor candidates, list unresolved proof, isolation, expected rework and reconciliation trigger. Mark it Assigned before starting. The coordinator integrates shared changes.
3. Write a short unit specification. Include a consumer example, exact type signatures, invariants, typed faults, negative cases, dependencies, exclusions, compatibility and test impact. For policy or schema changes record migration and recovery. Review any new authority boundary before implementation.
4. Before code, use the [independent QA step](../engineering/README.md#dispatch-and-handoff). Record the reviewer, time, predicted outcome and a case that would detect a plausible wrong implementation. Resolve any disagreement and link the case in the specification. Add the tests. Capture the failing command, test ID and intended assertion on the pre-change code. An environmental error or unrelated collection failure is not red evidence. Where behaviour exists, cite a passing regression case and add a negative control that detects its removal.
5. Build the smallest change. Follow the four stages below. An independent reviewer verifies the failures and probes a fresh boundary case. Classify each finding, reproduce confirmed defects with regression tests and refresh affected evidence after repair.
6. Attach the evidence below. The coordinator records the outcome and updates the ledger only when the last row of a unit has passed. Do not automatically publish code, trigger paid infrastructure, migrate products or begin a later unit outside the assignment.

### Ready-to-send assignment

```text
Take row <ID> from docs/kernel-plan/WORK.md at <revision>.
Your owned files are <paths>. Other agents are active. Preserve their work.
Read docs/TRUST.md, docs/assurance/README.md, the row's dependencies and linked case IDs.
Check pilot eligibility with the coordinator. Obtain independent QA before code.
Record the predicted result, discriminating case and unresolved decisions.
Deliver its contract, failing evidence, smallest implementation and tests.
For public changes, report the fresh consumer attempt and recovery from misuse.
Follow docs/kernel-plan/DELIVERY.md. Report each finding with its contract,
reproduction, severity, affected rows and whether it blocks acceptance.
Record exact positive and negative results, changed files and defect IDs.
Do not weaken a check or self-accept. Stop at independent review.
```

### Parallel work

Apply the [speed and risk decisions](../engineering/README.md#speed-and-risk-decisions). Parallelise independent preparation and compatible checks on pinned inputs. DEC-028 reacceptance does not clear a blocked prerequisite. Do not let an unfinished branch, a draft prediction or an earlier acceptance clear one. See [formal acceptance first](../../ROADMAP.md#formal-acceptance-first).

- Follow the [master roadmap](../../ROADMAP.md) and select eligible rows from the [live queue](WORK.md). Check active branches and worktrees before allocating files, including rows still marked Open. Reconcile conflicting claims before a second writer starts. For access-sensitive rows include the [access contract](../K11.0-access.md) and its [required cases](../K11.0-notes-for-later-rows.md). After K19b, storage codecs and event definitions can progress while permission work completes.
- Use [evidence-based staffing](../engineering/README.md#when-to-change-the-active-team) under one coordinator. Give writers disjoint files and separate worktrees when touching the same branch would overlap. Reserve one independent review slot when possible. A reader can prepare cases while a builder works. No concurrent mutations on the same branch, host, database or external resource.
- Use a reader for evidence, a worker for bounded implementation, a planner for difficult architecture and a reviewer for independent acceptance. Assign simple edits to a builder or designer and have another reader check them under [DEC-007](../engineering/DECISIONS.md#current-authority). No agent may silently lower the required level of review.
- Serialize shared integration changes and dedicated-server jobs. Use two sessions inside one controlled concurrency test. Never run a local Docker daemon. No live data, secrets or production infrastructure.

## When to run checks

Apply the [master targets and timer definitions](../../ROADMAP.md#readiness-and-verification-stages). Launch B and C together where inputs permit. These stages replace the earlier three-stage labels for new handoffs. Earlier references to component acceptance retain their original full evidence requirements.

| Stage | What the agent runs | Exit decision |
|---|---|---|
| A · Development | Run the failing example first, then affected unit tests, both type checkers on changed contracts, and the relevant architecture and declaration checks. Expand to affected consumers when shared code changes. | A deliberate red test is valid evidence. Coverage and fault detection may grow during iteration. Independent work can continue. |
| B · Integration | Check the exact proposed combination and base, affected consumer regressions, static checks, dependency compatibility and check integrity. Start independent review. | No unresolved integration blocker. A fast pass alone cannot clear a required hosted check or mark an assignment accepted. |
| C · Qualification | Run all applicable G1–G6 checks, the full package suite, supported interpreters, negative fixtures, fault tests, installed consumers and independent review. At subsystem handoff and K19e include the applicable composition, database, isolation, recovery, concurrency and performance cases. | Require 100% statement and branch coverage, 100% detection of meaningful deliberate faults, all mandatory evidence, accepted prerequisites, including narrow DEC-028 reacceptance after each row's own proof completes, and zero unresolved blocking findings. See [formal acceptance first](../../ROADMAP.md#formal-acceptance-first). A component result cannot qualify the whole system. |
| D · Release | Only when authorised, verify protected hosted results, identified artifacts, dependency and licence evidence, provenance, operational readiness, support and tested recovery. | Independent approval of the identified release. Deployment remains a separate decision. |

Keep architecture, business independence, declared dependencies only, strict typing, tenant and permission safeguards in force throughout. Never disable a check, lower a threshold, remove a negative example or suppress a failure to make a stage pass. A full qualification run is unnecessary after each edit. Reuse an identical qualifying run across stages when it covers the required cases and matches the revision, dependencies, environment and artifacts.

## Classify findings before repair

First identify the affected requirement and the smallest example that demonstrates the impact. Use [TRUST.md](../TRUST.md) for public data, declarations and accidental changes. Assess access and isolation under their own contract. Then assign urgency and decide which rows are blocked.

| Severity | Typical effect | Required response |
|---|---|---|
| P0 · Critical | Tenant exposure, authorisation bypass, corruption or irreversible loss | Stop affected work immediately, contain the risk, notify the coordinator and owner, and verify the repair before resuming. |
| P1 · Major | Broken public contract, invalid data accepted, architecture or composability violation | Block the affected row and work relying on that guarantee. Repair and independently verify it. |
| P2 · Moderate | Bounded defect with limited impact and a safe alternative | Continue independent work. Resolve the defect before accepting the affected requirement. |
| P3 · Minor | Diagnostic, usability or efficiency issue with no broken guarantee | Assign an owner and schedule it. Defer only if no compulsory criterion is violated. |
| P4 · Improvement | Optional simplification, optimisation or additional feature | Put it in the backlog for a separate scope decision. |
| Outside scope | Unsupported use or deliberate interpreter tampering covered by trust category 4 | Cite the exclusion and close with a reason. Do not add defensive code solely for that case. |

**Severity determines urgency. The agreed contract determines acceptance.** Even a small violation of a compulsory requirement or trust categories 1–3 blocks affected acceptance until repaired. Only an explicit owner-approved change can alter a compulsory requirement; on 30 December 2026 the owner left such questions about the core to this plan and the independent reviewer together. Record that decision and update the specification, tests and affected evidence together. A workaround or a lower severity cannot waive it.

Distinguish a product failure from a test, tool or environment failure. A collection error, unavailable server or timeout leaves the check unverified. Restore the check and rerun it. A type checker limitation needs a minimal reproduction and evidence from each checker. If both must refuse the example, one refusal plus a runtime check cannot satisfy that rule. A proposed enhancement without a violated requirement belongs in the backlog. Not every imaginable edge of Python is a requirement.

### Decide what to hold

Classify the cause separately from severity. Record the owner, affected guarantee and consumers, evidence that remains valid, next check and condition for resuming. When the cause is unknown, hold every claim relying on the uncertain result until the impact is bounded.

| Cause | Containment and next action |
|---|---|
| Implementation defect | Hold the affected behaviour and consumers. The builder reproduces it, repairs it and requests an independent regression check. |
| Contract ambiguity or change | Pause work that assumes the disputed behaviour. The coordinator and reviewer settle the example, update the contract and reconcile provisional work against the new revision. |
| Test or verification defect | Identify every result that depended on the faulty check. Reopen affected guarantees. Prove the repaired check with valid, deliberately wrong and unavailable inputs before repeating the invalidated checks. |
| Infrastructure or scheduling failure | Keep the missing result open. Restore the runner or capacity and retry only the missing work when the remaining evidence still matches and the gate supports it. |
| Inconsistent results | Preserve each outcome and its inputs. Hold the affected proof, isolate the cause and demonstrate reliable behaviour with an independent check. A successful retry alone cannot clear a failure. |
| Evidence or coordination mismatch | Quarantine the disputed evidence or overlapping change. Establish ownership, reconcile the base and inputs and repeat affected checks. Never transfer an approval to a different candidate. |

For a shared failure, trace transitive consumers with [configuration control](../assurance/CONFIGURATION.md). Review the prevention measure at the next comparable handoff. Preserve independent results and continue work outside the affected scope.

## Review rounds

1. **Initial review.** Cover the whole assigned contract, correctness, architecture, security and test effectiveness. Consolidate findings by root cause.
2. **Repair review.** Verify the recorded failures and repairs, plus any behaviour affected by those changes. Reuse existing case IDs.
3. **Acceptance review.** Resolve remaining material findings and record the decision against the exact candidate.

These are review steps, not three compulsory passes. Record acceptance in the same review once proof is complete. A repair review is needed only for repairs and affected evidence. Preserve all independent proof. See [formal acceptance first](../../ROADMAP.md#formal-acceptance-first) and [DEC-063](../engineering/DECISIONS.md). Apply the [current sampling decision](../engineering/DECISIONS.md#current-authority), including any superseding direction. Replay every known meaningful fault. Respect the stricter access rule and the limit on further samples. The three-round cap applies only to repeating broad review: after three such rounds, escalate the recurring root cause or contract question for a recorded architecture or specification decision and run targeted review of the repair, affected behaviour and evidence. Record that review's scope and closure condition; any renewed broad review requires the escalation decision and a concrete reason. For work already past round three, apply this at the next decision. The cap never grants acceptance or suppresses a new material finding that violates a mandatory requirement or invalidates proof. Keep unrelated ideas separate from the agreed scope. The reviewer proposes the severity and names the requirement. The coordinator decides, asks the reviewer further when the cause or the repair is unclear, and records the reason. Severity sets urgency; the contract and evidence determine the affected acceptance hold.

If a finding invalidates an accepted guarantee, the coordinator reopens the affected row, records the dependent evidence at risk and pauses only work relying on that guarantee. Restore acceptance after independent verification. Keep unrelated rows moving.

Acceptance is current verified status at a named revision and date, with reopening and reacceptance history retained. Report currently accepted rows over all rows in the named queue scope. For the same window, show first acceptances, reopened rows and reaccepted rows separately with row IDs and the queue denominator; reacceptance adds no new capability. Report new implementation defects over reviewed implementation rows, new test/tool/evidence defects over reviewed evidence-bearing rows, and unresolved blockers over rows in scope as separate measures. Name unique defect IDs, affected rows, severity and mandatory contract; disclose overlaps and missing denominators, and distinguish numbers of defects from numbers of rows. Reopen only invalidated evidence and affected dependent claims, preserving matching independent proof. These reporting rules neither accept a candidate nor assert any release's defect count.

## What counts as acceptance

| Gate | Required evidence | Failure example |
|---|---|---|
| G1 · Scope and owner | One public contract and owner per operation, covered by the row. Review code paths as well as imports | A generic engine branches on a module name or an adapter validates business state |
| G2 · Static contracts | Strict mypy and Pyright on source and consumption fixtures. Exact expected diagnostic for every negative case | A declaration silently becomes optional, an error becomes untyped or a checker is excluded |
| G3 · Behaviour | Row assertions, applicable T/F cases, regression tests, exact errors and absence of forbidden effects | A refusal returns an error but writes a row or returns hidden data |
| G4 · Enforcement | Format, lint, architecture, declarations, import-alone, every applicable statement and branch covered and all deliberate faults detected | A skip, suppression, hidden dependency, timeout counted as detection or weakened gate |
| G5 · Integration | Real consumer and built distributions where claimed. Real PG evidence for storage, transaction, isolation and recovery rows | A mock substitutes for a real commit, connection reuse or tenant policy |
| G6 · Independent review | Exact artifact or commit, reviewer, counterexample attempted and findings closed against the agreed boundary | Reviewer saw an earlier revision or the implementer approved their own work |

Use the binding trust decision for every review. Findings about invalid data, erroneous declarations and accidental public mutation require repairs. Exclude deliberate interpreter tampering with a written reason. Access and tenant failures have their own contract. Do not classify a forged external actor or cross-tenant input as interpreter tampering.

### Current checks

Run from the repository root in the project's locked environment.

```sh
uv sync --locked
uv run --no-sync python -m pytest -q tests/units/test_record.py
uv run --no-sync python tools/check.py
```

Replace the focused test path with the row's tests. The last command is the existing full pure-package gate. The [workflow](../../.github/workflows/check.yml) specifies Python 3.12 and 3.13. Capture both versions for qualification. Keep local evidence distinct from an actual hosted run and protected-branch enforcement. Work can be accepted locally under the current project convention. A release requires separately verified release controls and authorisation.

- Add positive typing fixtures to `TYPED` in [tools/check.py](../../tools/check.py) and negative files with each checker's exact expected diagnostics to [tests/refused](../../tests/refused). The declaration checker sees only the files passed to it. Include new record declarations and run it in consumer packages. Keep intentionally invalid examples in the refusal suite.
- Register new pure modules and their minimal allowed imports in [tools/architecture.py](../../tools/architecture.py). Preserve the empty runtime dependency list, `py.typed` and clean installation. Do not relax type, import or coverage settings to admit the adapter.
- The existing runner covers the pure wheel. Before accepting a new provider or adapter, add a named consumer or adapter job, including its own strict types, dependency controls, full branch coverage and fault detection. An absent, skipped or empty required suite fails. List the expected test IDs and verify collection.
- PG cases run on the dedicated test server in isolated test databases with synthetic rows, fresh migrations and a restricted runtime role. Record the server job ID, revision and isolation result. Never save credentials in the report. If unavailable, mark those rows Blocked and continue eligible pure work.
- Reuse results only for the exact tested revision and matching dependency lock, interpreter, configuration and artifacts. During iteration use focused tests. A changed public contract reopens affected consumers, a changed gate reopens its protected evidence, and a migration change reopens upgrade and restore. Track transitive effects along the queue. Require full coverage of the integrated candidate. Reuse an existing qualifying run only with an exact evidence match. Repeat affected cases and required independent reproduction.
- Mutation counts change as the code changes. Acceptance is all generated, meaningful faults detected, with the test generator itself protected. Missing tests, missing rules or a lower count need explanation. Do not use line counts or passing examples as a proxy for delivered behaviour.

**G2, made precise on 30 December 2026** (K06b; by the plan and the independent reviewer, as the owner asked): Both type checkers must reject a wrong record when its incompatibility is known from the types supplied to the core. If the caller has already lost that distinction, for example through a mixed dictionary, the core must still reject the wrong record at runtime with `DefinitionError`.

## Tracking

Follow [configuration and evidence control](../assurance/CONFIGURATION.md). Run the record check before dispatch and after queue changes. Retain the prior decision and name the affected rows when a shared check is in doubt.

Use `Open → Assigned → Red → Review → Accepted`. Use `Blocked` with the unmet dependency and `Reopened` with the invalidated evidence. For a contract-only row use a failing design counterexample and an independently reviewed decision table. Only the coordinator changes the queue state. Link a report from every accepted row, for example `[Accepted](evidence/K05.1a.md)` once that file exists.

Report accepted rows out of all rows, clean independent samples and builder-complete rows as separate counts during DEC-028. Include open dependencies, blocked cases and next eligible IDs. See [report counts](../engineering/REPORTS.md#daily-stand-up) and [formal acceptance first](../../ROADMAP.md#formal-acceptance-first). Each row is counted once. These measure verification coverage, not effort or time remaining.

Report beside it, from the [register](DEFECTS.md#three-measures): escaped defects, defects caused by a repair, and rows accepted at their first review. A finding goes into the register when it is confirmed, also while its row is still being built. For each one, say whether its part was accepted before, and which repair caused it, if any: test that on the earlier version, don't guess. Every repair of an accepted part is reviewed with the rows that stand on it. Use the [implementation feedback loop](../engineering/README.md#learning-from-implementation-gaps) to check how the defect got through and whether prevention worked.

### Evidence template

Follow the [P1 knowledge workflow](../engineering/KNOWLEDGE.md) in this handoff. A pending Knowledge update alone does not change the technical verdict. Missing required evidence still blocks the affected claim.

For [pilot rows](../engineering/PILOT.md#measurement-at-handoff), include the measurement fields below this record and link it from the pilot slot. Keep the original assignment timestamp even when blocked or reassigned.

```text
Work ID and scope
Readiness / reviewed contracts and inputs / provisional boundary and holds / reconciliation owner and trigger
Stages and run IDs / elapsed, queue and review waits / evidence matched or rerun and why
Base revision / integrated candidate / wheel hashes where relevant
Owner / independent reviewer / decision date
Owned files / changed contracts / affected consumers
Roadmap principle IDs / applicable invariant or customer choice / requirement → case → result
P1 IDs / risks and exclusions / evidence references / status and next trigger
Reusable lesson applied or captured / saved slug and version or pending update owner / next comparable check
Specification and case IDs / tests collected
Pre-code QA reference, reviewer and prediction / changed assumptions and resolution
Public consumer task and recovery result or exclusion / remaining risks
Before — command, intended failed assertion and observed result
After — command, Python version, suite outcome, coverage, faults detected/total
Negative examples and observed diagnostic or refused effect
Database job and rollback evidence where relevant
Gate changes and why / scope of evidence reused
Review round / defect IDs and severity / blocked rows and reason
Regression evidence / independent verification / deferred owner and target
Decision — accept locally, reopen or block / next eligible rows
```

## Final decision for K19e

Require one evidence index covering every accepted row, T01–T07, F01–F11, both interpreter runs, built wheels, real PostgreSQL cases, invalid-control demonstrations and independent review. Confirm each installed component's physical separation, explicit ownership, typed declarations, strict internals, headless database lifecycle, expected extension behaviour and absence of domain logic. Require a clean install with no inherited business tables. Reject a new business requirement that needs a Kernel edit unless independently identified as a missing universal mechanism.

Publish two separate decisions in the report. **Kernel qualified** covers the reviewed artifacts and tested operations. **Release ready** also needs the actual hosted, protected and approved release process. Neither implies certification of deferred interfaces or products.
