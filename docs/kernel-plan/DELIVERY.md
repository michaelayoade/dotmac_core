# Agent workflow and acceptance

## Assign one piece of work

The coordinator owns [WORK.md](WORK.md), shared integration files and the final decision record. The builder owns one row's implementation, tests and specification. An independent reviewer reads the exact candidate and challenges its guarantees. No builder accepts their own work.

1. Read the repository [ledger](../../README.md), [trust boundary](../TRUST.md), [architecture](ARCHITECTURE.md), assigned row, predecessor evidence and [cases](TESTS.md). Follow the applicable workspace instructions, including scoped knowledge search. Check the current branch, revision and uncommitted changes. Preserve other agents' work.
2. Choose an Open row whose prerequisites have been accepted. Mark it Assigned with owner, revision and file boundaries. Resolve overlapping ownership before implementation. One owner integrates shared changes such as the check runner, import list, manifest and public API.
3. Write a short unit specification. Include a consumer example, exact type signatures, invariants, typed faults, negative cases, dependencies, exclusions, compatibility and test impact. For policy or schema changes record migration and recovery. Review any new authority boundary before implementation.
4. Add the tests. Capture the failing command, test ID and intended assertion on the pre-change code. An environmental error or unrelated collection failure is not red evidence. Where behaviour exists, cite a passing regression case and add a negative control that detects its removal.
5. Build the smallest change. Run the affected tests during iteration. When the candidate is ready run the complete applicable gates once on the integrated code. An independent reviewer verifies the failures and probes a fresh boundary case. Fix a finding with a regression test, then refresh affected evidence.
6. Attach the evidence below. The coordinator records the outcome and updates the ledger only when the last row of a unit has passed. Do not automatically publish code, trigger paid infrastructure, migrate products or begin a later unit outside the assignment.

### Ready-to-send assignment

```text
Take row <ID> from docs/kernel-plan/WORK.md at <revision>.
Your owned files are <paths>. Other agents are active. Preserve their work.
Read docs/TRUST.md, the row's dependencies and linked case IDs.
Deliver its contract, failing evidence, smallest implementation and tests.
Record exact positive and negative results, changed files and unresolved risks.
Do not weaken a check or self-accept. Stop at independent review.
```

### Parallel work

- Start with K05.1a. After K05.1c, the access specification and K06 descriptors can proceed independently. After K06c, links, registry indexing and the pure lifecycle can follow separate paths. After K19b, storage codecs and event definitions can progress while permission work completes.
- Use up to three subagents and one coordinator where useful. Give writers disjoint files and separate worktrees when touching the same branch would overlap. Reserve one independent review slot when possible. A reader can prepare cases while a builder works. No concurrent mutations on the same branch, host, database or external resource.
- Use a reader for evidence, a worker for bounded implementation, a planner for difficult architecture and a reviewer for independent acceptance. Keep simple edits with the coordinator. No agent may silently lower the required level of review.
- Serialize shared integration changes and dedicated-server jobs. Use two sessions inside one controlled concurrency test. Never run a local Docker daemon. No live data, secrets or production infrastructure.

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
- Reuse results only for the exact tested revision and matching dependency lock, interpreter, configuration and artifacts. During iteration use focused tests. A changed public contract reopens affected consumers, a changed gate reopens its protected evidence, and a migration change reopens upgrade and restore. Track transitive effects along the queue. The integrated candidate always gets a full run.
- Mutation counts change as the code changes. Acceptance is all generated, meaningful faults detected, with the test generator itself protected. Missing tests, missing rules or a lower count need explanation. Do not use line counts or passing examples as a proxy for delivered behaviour.

## Tracking

Use `Open → Assigned → Red → Review → Accepted`. Use `Blocked` with the unmet dependency and `Reopened` with the invalidated evidence. For a contract-only row use a failing design counterexample and an independently reviewed decision table. Only the coordinator changes the queue state. Link a report from every accepted row, for example `[Accepted](evidence/K05.1a.md)` once that file exists.

Report progress as accepted rows out of all rows, open dependencies, blocked cases and next eligible IDs. Each row is counted once. This measures verification coverage, not effort or time remaining.

### Evidence template

```text
Work ID and scope
Base revision / integrated candidate / wheel hashes where relevant
Owner / independent reviewer / decision date
Owned files / changed contracts / affected consumers
Specification and case IDs / tests collected
Before — command, intended failed assertion and observed result
After — command, Python version, suite outcome, coverage, faults detected/total
Negative examples and observed diagnostic or refused effect
Database job and rollback evidence where relevant
Gate changes and why / scope of evidence reused
Review findings and disposition / remaining limits
Decision — accept locally, reopen or block / next eligible rows
```

## Final decision for K19e

Require one evidence index covering every accepted row, T01–T07, F01–F11, both interpreter runs, built wheels, real PostgreSQL cases, invalid-control demonstrations and independent review. Confirm each installed component's physical separation, explicit ownership, typed declarations, strict internals, headless database lifecycle, expected extension behaviour and absence of domain logic. Require a clean install with no inherited business tables. Reject a new business requirement that needs a Kernel edit unless independently identified as a missing universal mechanism.

Publish two separate decisions in the report. **Kernel qualified** covers the reviewed artifacts and tested operations. **Release ready** also needs the actual hosted, protected and approved release process. Neither implies certification of deferred interfaces or products.
