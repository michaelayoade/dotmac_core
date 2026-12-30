# Domain work queue

The coordinator owns the queue, shared files and acceptance decisions. One row covers one decision at one phase. Use an independent domain workspace for delivery. Until one is assigned, return research as a reviewable brief and leave implementation unassigned. No phase depends on a K milestone. Integration into a module is a separate assignment with its own prerequisites.

## First assignment

**CAL-01.D · standards first.** A nominated day that a month doesn't have. Two people work apart.

1. The researcher finds what governs the question: law, standards and practice, with version, clause and what was really read. Terms, invariants, permitted policies, the smallest operations, and examples worked out by hand. Return `docs/discovery/CAL-01.md`. No in-house source is read.
2. The historian records what earlier applications really do, their difficult cases, and what a change would touch. Return `docs/history/CAL-01.md`, without a rule or a recommendation. The [month-boundary example](CAL-01.md) is the starting point.
3. The independent reviewer judges the first paper by the sources alone. Disagreements go to the reviewer with reasons on both sides, and the outcome is recorded. Stop. No edits to Starter, ERP, Sub or Kernel source.

## Pilot queue

| Row | After | Deliverable and exit check | State |
|---|---|---|---|
| CAL-01.D | None | Governing sources, versions and clauses, permitted policies and independent examples. An independent reader can follow each to its text. | Assigned 30 December 2026, workspace `dotmac_domain` |
| CAL-01.S | CAL-01.D reviewed | Sections 4–6. Agree on the rule, its exclusions and the exact cases. Record who resolved material choices. | Waiting |
| CAL-01.T | CAL-01.S approved, delivery workspace assigned | Fresh behavioural and typing cases, independently derived expectations, and proof that a plausible wrong answer fails. | Waiting |
| CAL-01.I | CAL-01.T verified | Minimal implementation and strict checks for the exact contract. Review the diff and all exposed behaviours. | Waiting |
| CAL-01.Q | CAL-01.I reviewed | Full [qualification](ACCEPTANCE.md), installed consumer proof, closed defects and independent sign-off. | Waiting |
| CAL-01.C | CAL-01.Q | Compare with earlier applications: each difference is intended, an earlier fault, or a need that was missed. A missed need reopens S. | Waiting |

For later decisions copy the phases with a stable ID. A discovery can finish with unresolved questions. Those questions block only the specifications that depend on them. A decision that belongs elsewhere ends with a reviewed disposition and destination. Do not create empty build rows. Mark the pilot qualified only after Q. No row starts automatically.

## Further questions worth investigating

These are candidate investigations, without an assigned order or authority to build. Start with the question and the [sources that govern it](README.md#sources-to-investigate). The places named below are for the historian. Starter source references use the package name followed by the filename within its Python source directory. Pin revisions in the brief.

| Candidate | Question and pressure test | Starting evidence |
|---|---|---|
| AMT-01 | Which operation owns rounding? Construct a case where rounding each line differs from rounding the total. Separate currency scale from settlement policy. | Starter `dotmac-payroll/totals.py`, `dotmac-billing/posting_vat.py`, `dotmac-assets/writeoff.py` |
| AST-01 | When value falls and later recovers, which earlier facts determine the split between reserve and result? Challenge a calculation that forgets earlier losses. | Starter `dotmac-assets/valuation.py` and `tests/unit/test_assets_valuation.py`, ERP fixed asset services |
| NET-01 | Which constraints follow from subnet membership and which depend on device or operator policy? Try the same address in two network roles. | Sub `app/services/network/reconcile/validator.py` and `tests/test_reconcile_validator.py`, Starter `tests/unit/test_ipam_allocator.py` |
| TAX-01 | Which arithmetic remains stable when rate, effective date or tax treatment changes? Compare inclusive and exclusive examples and verify applicable authority before adoption. | ERP `app/services/finance/tax/tax_calculation.py`, Starter tax and billing decisions |

## Dispatch and review

Follow workspace instructions, including scoped Knowledge search and retrieval, protection of credentials and ownership of active worktrees. Use the dedicated test server for any Docker work. No local Docker, live records or external changes. Preserve applicable review requirements for sensitive decisions and shared components.

- Use a reader for source tracing, a planner for difficult boundaries, a worker for a bounded build and a separate reviewer. Limit parallelism to three agents plus the coordinator. Parallelise independent questions or independent derivation of examples. Never run concurrent mutations against the same branch, host, database or external resource.
- Assign exclusive paths and a base revision. One coordinator integrates. Only the coordinator records a phase outcome, with a link to its exact evidence. A builder cannot approve their own work. Missing required reviewers leave the affected phase pending.
- At dispatch record owner, reviewer, phase, base, paths, dependencies and expected return. Track Waiting, Open, Assigned, Review, Blocked, Reopened and the applicable exit label in the table. Link supporting evidence and record the reason for any block or reopening. Keep domain defects and decisions out of the Kernel register.
- Report accepted decisions, qualified libraries, unresolved questions, escaped defects and next eligible assignments separately. Never count reviewed history as a delivered component.

### Copy into an assignment

```text
Take <ID.phase> only, at <repository and revision>. Own <paths or read-only>.
Read the domain guide, approved predecessor evidence and applicable agent rules.
Other agents are active. Preserve their changes. Report unavailable evidence.
The decision to explain is <question>. Out of scope is <boundary>.
Show the rationale, strongest counterexample, disposition and case IDs.
For delivery phases attach the applicable acceptance evidence.
Return to <coordinator> for <reviewer>. Stop at the assigned exit check.
Clean up only your temporary work. List anything deliberately left in place.
```
