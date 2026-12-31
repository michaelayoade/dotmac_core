# Domain work queue

Use the [engineering operating model](../engineering/README.md) for dispatch and handoff. Have a second reader derive a discriminating example before implementation. Domain rows are outside the Kernel pilot. Discovery can end with a reviewed gap or a decision to build nothing.

[Master roadmap](../../ROADMAP.md) · [Current assignments](#the-next-four) · [Domain coverage](COVERAGE.md)

The coordinator owns the queue, shared files and acceptance decisions. One row covers one decision at one phase. The coordinator assigns an independent domain workspace, owner, reviewer and exclusive paths. Under [DEC-008](../engineering/DECISIONS.md#subsequent-direction), progress from accepted discovery only where the recommendation and the next phase's entry criteria support it. A reviewed decision to build nothing ends that question until its assumptions change. No phase depends on a K milestone. Integration into a module is a separate assignment with its own prerequisites.

## First assignment

**CAL-01.D · completed pilot.** These instructions are retained as a process example. Use the [current assignments](#the-next-four) for dispatch.

1. Complete [brief sections 1–3](BRIEF.md) using primary sources. Separate Gregorian date validity, recurrence expansion and caller policy. Assess [RFC 3339 §5.7](https://www.rfc-editor.org/rfc/rfc3339.html#section-5.7) and [RFC 5545 §3.3.10](https://www.rfc-editor.org/rfc/rfc5545.html#section-3.3.10) within their respective scopes. Check applicable law, other standards, updates and exclusions. Identify the smallest operation and work through a common year, a leap year and a century boundary independently. Return `docs/discovery/CAL-01.md` in `dotmac_domain`. Do not consult earlier application code or tests.
2. An independent reviewer judges the paper by the sources alone. Disagreements go to the reviewer with the reasons on both sides, and the outcome is recorded. Stop. No edits to Starter, ERP, Sub or Kernel source.

## Pilot queue

| Row | After | Deliverable and exit check | State |
|---|---|---|---|
| CAL-01.D | None | Governing sources, versions and clauses, permitted policies and independent examples. An independent reader can follow each to its text. | Accepted after three reviews, 30 December 2026, workspace `dotmac_domain` |
| CAL-01.S | CAL-01.D reviewed | Sections 4–6. Agree on the rule, its exclusions and the exact cases. Record who resolved material choices. | Approved, revision 2, 30 December 2026: under the owner's instruction of that day, by the independent reviewer |
| CAL-01.T | CAL-01.S approved, delivery workspace assigned | Fresh behavioural and typing cases, independently derived expectations, and proof that a plausible wrong answer fails. | Accepted, 31 December 2026 |
| CAL-01.I | CAL-01.T verified | Minimal implementation and strict checks for the exact contract. Review the diff and all exposed behaviours. | Accepted, 31 December 2026 |
| CAL-01.Q | CAL-01.I reviewed | Full [qualification](ACCEPTANCE.md), installed consumer proof, closed defects and independent sign-off. | Accepted, 31 December 2026: `dotmac_domain` at `81fb63f`, qualified locally |

### The next four

The owner, 31 December 2026: "lets proceed with the domain as planned until all done". So the four questions below are
assigned, one after another or side by side, each through D, S, T, I and Q. The later phases of a question get their
rows when its discovery is accepted, and only if it recommends a library.

| Row | After | Deliverable and exit check | State |
|---|---|---|---|
| AMT-01.D | None | As CAL-01.D, for the question below | Accepted after three reviews, 31 December 2026, `dotmac_domain@d9c2758`, `docs/discovery/AMT-01.md`. **No library now:** `decimal` and `fractions` do, with six facts named by the caller. The sixth was added on 31 December 2026 and accepted by an independent reader at `3e7b42e`; its three small remarks are taken in at `dfd9414`. Splitting a total so that its parts add up is described, and waits for a named caller |
| NET-01.D | None | The same | Accepted after two reviews, 31 December 2026, `dotmac_domain@b73635a`, `docs/discovery/NET-01.md`. **No library now:** Python does the arithmetic. The check whether an address is excluded on a link is described, and waits for a named caller |
| TAX-01.D | A free agent | The same. What the law means, and its dates in dispute, are for a qualified person: they are named, not decided | Accepted after three reviews, 31 December 2026, `dotmac_domain@e65b17c`, `docs/discovery/TAX-01.md`. **No library now:** which version of a dated rule counts on a day is described, and waits for a named caller. Ten questions wait for a tax lawyer |
| AST-01.D | A free agent | The same, without the texts of IFRS and IAS: they need a licence before an AI system may read them. It may end with that as its result | Accepted after two reviews, 31 December 2026, `dotmac_domain@44ba0f7`, `docs/discovery/AST-01.md`. **No library now:** the adopted standards are blocked by their licence, and the Companies Act allows two readings. Questions wait for a lawyer, an accountant and the owner |

For later decisions copy the phases with a stable ID. A discovery can finish with unresolved questions. Those questions block only the specifications that depend on them. A decision that belongs elsewhere ends with a reviewed disposition and destination. Do not create empty build rows. Mark the pilot qualified only after Q. No row starts automatically.

## Further questions worth investigating

For future research, first identify the stable operation and [customer-configured inputs](SETTINGS.md). A local example may help expose variation. It does not define the rules a customer must activate. The completed discoveries retain their original scope and decisions.

Research leads. Their discovery was assigned on 31 December 2026, see above; building follows only from an accepted discovery and specification. Verify applicability, edition and scope before relying on any named source.

| Candidate | Question and pressure test | First references to assess |
|---|---|---|
| AMT-01 | When do line-level and total rounding differ? Which decisions remain with the settlement policy? | ISO 4217 currency metadata, General Decimal Arithmetic and applicable settlement rules |
| AST-01 | Which earlier facts affect the split between reserve and result on a recovery? | Applicable reporting framework, including IAS 16 and IAS 36 where adopted |
| NET-01 | Which constraints follow from the address family and prefix, and which belong to operator policy? | Applicable IETF addressing and subnet specifications for the selected use |
| TAX-01 | Given an administrator's dated settings and an explicit event date, which configured version applies, and what if none applies? | Governing legislation, regulations and official guidance for the jurisdiction and period |

## Dispatch and review

Follow workspace instructions, including scoped Knowledge search and retrieval, protection of credentials and ownership of active worktrees. Use the dedicated test server for any Docker work. No local Docker, live records or external changes. Preserve applicable review requirements for sensitive decisions and shared components.

- Use a reader for source tracing, a planner for difficult boundaries, a worker for a bounded build and a separate reviewer. Apply the [staffing criteria](../engineering/README.md#when-to-change-the-active-team) and [speed and risk decisions](../engineering/README.md#speed-and-risk-decisions) across all active assignments. Parallelise independent questions or independent derivation of examples. Never run concurrent mutations against the same branch, host, database or external resource.
- Assign exclusive paths and a base revision. One coordinator integrates. Only the coordinator records a phase outcome, with a link to its exact evidence. A builder cannot approve their own work. Missing required reviewers leave the affected phase pending.
- At dispatch record owner, reviewer, phase, base, paths, dependencies and expected return. Track Waiting, Open, Assigned, Review, Blocked, Reopened and the applicable exit label in the table. Link supporting evidence and record the reason for any block or reopening. Keep domain defects and decisions out of the Kernel register.
- Report accepted decisions, qualified libraries, unresolved questions, escaped defects and next eligible assignments separately. Never count reviewed history as a delivered component.

### Copy into an assignment

```text
Take <ID.phase> only, at <repository and revision>. Own <paths or read-only>.
Read the domain guide, approved predecessor evidence and applicable agent rules.
Other agents are active. Preserve their changes. Report unavailable evidence.
The decision to explain is <question>. Out of scope is <boundary>.
Trace mandatory rules to primary clauses. Separate invariants from administrator settings.
Use two synthetic customer configurations. Never seed a legal rule from a paper.
Derive examples and counterexamples independently of prior applications.
For delivery phases attach the applicable acceptance evidence.
Return to <coordinator> for <reviewer>. Stop at the assigned exit check.
Clean up only your temporary work. List anything deliberately left in place.
```
