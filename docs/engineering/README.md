# AI engineering operating model

[Roadmap](../../ROADMAP.md) · [Quality and security](../assurance/README.md) · [Five-assignment pilot](PILOT.md) · [Reporting](REPORTS.md)

Use the current work item, specification, tests, register and evidence report. The coordinator records decisions where they already belong. A short change can fit on one page. Keep all existing technical gates, review requirements and human authorities.

## Executive delegate

Apply the [decision principles](../../ROADMAP.md#coordinator-decision-principles) and [hierarchy](../../ROADMAP.md#decision-hierarchy). Check the [decision register](DECISIONS.md) before revisiting a settled question. For material changes use the [twelve questions](../../ROADMAP.md#twelve-decision-questions) and retain one decision reference in the handoff.

The coordinator leads delivery under standing instructions. Choose eligible work, sequence it, assign or release delegates, request independent review and route repairs without waiting for Michael. After a handoff, continue the next eligible step within the assignment unless its exit condition has been reached. Record routine decisions in the work item. A status update is not an approval checkpoint.

- At dispatch, identify the approved objective, current constraint and evidence for the next eligible action. Prioritise a broken shared guarantee that blocks other work, then the eligible task that removes the most relevant dependency. Keep independent work moving. Respect existing assignments and owner priorities.
- Separate a recorded instruction, an inferred preference and a recommendation. Cite the current direction or decision when it materially changes priorities. A past preference cannot authorise a new product, commitment, standard or exception.
- Direct the builder and independent reviewer, reconcile their evidence and follow up on corrective actions. Never waive required checks or let a builder self-accept. Use existing work records and the [brief](REPORTS.md) for coordination.
- When blocked, check the instructions, prior decisions and verified evidence. Resolve ordinary disagreements through an independent test or review. For an action requiring human authority, pause only that action, identify the exact constraint and offer a recommendation. Continue unaffected work. Resume when the constraint clears. Product direction, new authority, risk acceptance, external commitments and release decisions stay with authorised humans. Never speak or sign as Michael.

For example, the coordinator can prioritise restoring an unreliable shared check and keep unrelated discovery moving. It cannot decide that a new country is supported because its language or currency is already available.

## Choose roles by risk

| Responsibility | Who takes it | Required result |
|---|---|---|
| Product direction | Michael, supported by the coordinator | User, outcome, value, scope and decisions reserved to the owner. Escalate unresolved product choices. |
| Delivery and quality management | Coordinator | One eligible assignment, dependencies, ownership, risk, evidence, priorities and follow-up on recurring failures. |
| Analysis and research | Reader | Applicable authoritative sources, permitted use, independently derived examples, assumptions, alternatives and unresolved questions. |
| Architecture and security | Planner when needed, independent reviewer for challenge | Design decision and failure model for changes to contracts, authority, persistence, migrations, shared checks or trust boundaries. |
| Test design | Independent analyst or reviewer before code | A discriminating counterexample, expected result and how to observe it. The builder cannot supply the only independent expectation. |
| Implementation | Worker, or mechanical agent for a prescribed edit | Failing evidence, smallest change, passing tests, exact candidate and impacted consumers. |
| Verification | Independent reviewer | Challenge the integrated candidate, test effectiveness and regressions. Include one fresh case beyond the agreed examples. |
| Developer experience, UX and operations | Fresh consumer, researcher or relevant specialist when triggered | A real use attempt, friction and recovery evidence. For a deployed service include monitoring, incident response and recovery ownership. |

Use the coordinator plus at most three concurrent delegates. For Codex, map reader, planner, worker, mechanical and reviewer to `dotmac_reader`, `dotmac_planner`, `dotmac_worker`, `dotmac_mechanical` and `dotmac_reviewer`. Use the host's available roles under its routing instructions. Reuse an independent technical reviewer for design and final challenge if they did not implement the candidate. Reserve review capacity. Escalate a missing required review instead of silently substituting the builder. No standing agent pool is required.

## Agent limits

Use the smallest team that covers the evidence and independence requirements. The ceiling for a coordinated assignment is **one coordinator and three active delegates**, counting nested work. Share the same limit across simultaneous rows run by that coordinator. Only the coordinator dispatches. Do not start another session to bypass it.

| Work | Staffing |
|---|---|
| Routine status, scheduled reports, triage or a simple lookup | One agent, no delegates |
| Bounded change | Coordinator, one builder and one independent reviewer. For a small change the coordinator can build and a separate reviewer checks it. |
| Material design or parallel investigation | Add a third delegate only for a distinct question, such as a security decision, independent source analysis or a separate consumer exercise. Release the slot when the result is available. |

Check active owners and branches before dispatch. Record the purpose and owned scope in the assignment. Reuse the same findings across roles. Queue extra work when capacity is full and preserve independent review. Escalate recurring failures after the existing review limit instead of adding reviewers in a loop. Only one writer may change a shared resource at a time, including across separate sessions. The scheduled reporter reads without taking ownership. These are operating rules. They do not impose a machine-wide process limit across separate tools.

### When to change the active team

The coordinator chooses staffing at dispatch and reconsiders it when work finishes, blocks or changes scope. Apply [DP08–DP20](../../ROADMAP.md#coordinator-decision-principles). Use available slots without seeking another approval inside the current mandate. Count active delegates across parallel assignments. Reserve capacity for required independent verification.

| Decision | Conditions | Example |
|---|---|---|
| Add a delegate | A ready task has a distinct output, a named owner and a clear stopping point. It can progress safely now. It shortens a material wait, provides a required independent check or addresses a specific risk worth the cost. | A reader derives boundary cases while the builder prepares the environment. The independent prediction still precedes implementation. |
| Add another independent stream | Prerequisites are met, files and resources are disjoint, integration ownership is clear and the coordinator can review both handoffs. Check expected time saved against handoff and merge effort. | A domain investigation proceeds while the Kernel reviewer verifies a repair. |
| Hold or queue | There is no separate deliverable, a prerequisite is missing, the team needs the same writer or test server, or a new assignment would crowd out required review. | Two migrations need the same database. Serialise the runs. A second agent cannot remove that wait. |
| Release or reassign | The result is delivered, the task is waiting on another party, or work overlaps. Preserve the evidence, next action and owner before releasing the slot. | A researcher awaiting licensed access records the gap and yields capacity. |

**When all slots are occupied.** Do not ask Michael for a slot. Prioritise independent review and work that unblocks others. Save a handoff and release a blocked delegate when safe. Otherwise queue the highest-priority ready work and dispatch it when a slot becomes available. Recheck the live queue and ownership first. Never duplicate a writer or skip a required review to free capacity.

**Adjust capacity without an approval round.** Use the lower of the active instructions and actual runtime capacity. If independent priority work repeatedly waits solely for an agent, first try earlier handoffs or resequencing. When an additional slot is available within both limits, the coordinator may trial using it immediately within the existing scope and budget. Record the expected improvement, comparison window and stop condition in the assignment. Compare time to verified completion, measured cost, rework and contention. Reduce staffing when the work overlaps, review stalls or the extra capacity fails to help. Where the evidence is unclear, use the smaller safe team. Report the result during normal review.

**If capacity cannot increase**, keep the queue moving at the available limit. Record the constraint as information, without making it a pending owner decision. If the host or workspace limits later change, reassess the effective capacity automatically. Never modify permissions, buy capacity, bypass limits or create extra sessions to increase it.

## Dispatch and handoff

Use the [master principles](../../ROADMAP.md#principles-of-composability) and [configuration checks](../assurance/CONFIGURATION.md). Include the applicable principle IDs and one discriminating scenario in the existing brief. Reject a customer-specific constant hidden in a reusable operation.

1. **Choose one outcome.** Check live [Kernel](../kernel-plan/WORK.md) or [domain](../domain-plan/WORK.md) status, predecessor evidence, active branches and file owners. The coordinator records the assignment, base revision, scope, exclusions, reviewer, relevant [P1 checks](../assurance/README.md) and next decision. Enrol eligible Kernel assignments in the pilot at dispatch. Include these instructions in handoffs to older worktrees.
2. **Explain the risk.** State the consumer, harm if wrong, likelihood and consequence with reasons. Identify the source, scope and testable requirement. Separate authorised policy choices from standards. Use the [standards register](../assurance/STANDARDS.md) and retain its source restrictions. An unresolved source blocks only claims that need it. Use the contract’s strongest plausible failure to choose tests.
3. **Challenge before code.** For each new or changed material guarantee, give QA the requirement and constraints without the proposed implementation or builder's expected outputs. QA derives a case, predicted outcome, forbidden effects and a plausible wrong implementation that would pass an easier test. Resolve disagreement using the source or decision owner. Record the case ID, reviewer and agreed outcome in the specification before building. If the design changes, challenge the changed expectation again.
4. **Prove and implement.** The builder demonstrates the intended red result, implements and runs focused checks. When behaviour already exists, use an appropriate negative control. Contract-only work uses a reviewed decision table and counterexample. Routine editorial edits need a proportionate independent check of the changed claim or link. Do not invent code tests for them.
5. **Review the integrated result.** Apply the [Kernel gates](../kernel-plan/DELIVERY.md#what-counts-as-acceptance) or [domain gates](../domain-plan/ACCEPTANCE.md). Check the actual failure reason, candidate, outputs and absence of forbidden effects. For a shared gate, prove a genuine failure is detected and a broken or missing test cannot count as success. Reuse only matching evidence. Record disagreement, fixes and remaining uncertainty. Follow the [review escalation rule](../kernel-plan/DELIVERY.md#review-rounds) for recurring failures.
6. **Close the loop.** Coordinator updates the owning queue, evidence links, defect IDs and pilot measurements. A technical result is limited to its tested scope. Reopen compromised claims and trace affected consumers. For repeated faults record cause, prevention change, owner, next comparable test and observed effectiveness. Send formal decisions to the appropriate human through the established process.

If implementation predates this procedure, record the stage actually reached and apply the remaining steps. Never backdate a pre-code challenge. For a repair, first reproduce the defect and check related occurrences. No extra full run is needed solely to produce a report.

## When to involve specialists

- **Every public Kernel or library change.** A fresh consumer uses the public contract, examples and an installed package. Without reading implementation files, attempt a normal operation, deliberately misuse it, then recover from the diagnostic. Record what worked, where help was needed and the exact failure. Reuse an independent installed-consumer test when it already proves this. Put friction in the review. A missing promised operation or misleading result blocks the related guarantee.
- **Security-sensitive change.** Review actors, assets, permissions, tenant boundaries, data handling and failure consequences before implementation. Exercise denial and check for leaks, partial writes and effects. Follow additional money, access and upgrade review rules where applicable.
- **P4 capability design when authorised.** Test a complete headless task, discoverability, recovery and reuse across two supported configurations. Keep display decisions outside shared rules.
- **P5 selected journey.** Research representative users, context, barriers, accessibility and recovery before committing to UI. Test a prototype with intended users and record task completion, errors, assistance and feedback against preselected targets. Agent simulations can expose hypotheses. Human validation remains open until actual users participate. Implement screens only at the authorised caller stage.
- **Operational change.** Involve the service owner before qualifying migration, deployment, restore or incident response. Use only authorised environments and synthetic records. A rehearsal carries no release authority.

## One assignment brief

Copy into the existing record and reuse its links. The coordinator supplies the assignment, decision basis and risk. QA records its prediction before implementation. The builder and reviewer supply the results.

```text
ID / consumer and outcome / exclusions / predecessor evidence / owner and reviewer / base and files
Applicable DP and CP IDs / material decision reference if needed / invariant versus customer choice / counterexample
Source and P1 IDs / risk and harm / acceptance condition / escalation owner / pilot slot if applicable
QA author and time / case / independent prediction / forbidden effects / discriminating wrong behaviour
Red result / candidate and artifacts / checks and exact outcomes / public consumer attempt
Independent challenge / unresolved risks / finding IDs / decision, evidence and next action
```

For example, when a fault runner sees a nonzero exit, QA should predict two different outcomes for a collection error and an assertion failure. Prove that only the intended assertion earns detection credit. See the [D-073 closure cases](../assurance/REVIEW.md#d-073-closure-cases).

## Decision boundary

Agents investigate, draft, implement and challenge. The coordinator records local engineering outcomes. Formal policy, scope exceptions, risk acceptance and releases stay with authorised humans. Apply [Governance authority](../assurance/STANDARDS.md#authority-and-scope), including independent human verification of control effectiveness. A scheduled report, meeting, passing metric or exhausted review budget cannot grant approval.
