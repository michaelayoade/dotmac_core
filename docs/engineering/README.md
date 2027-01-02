# AI engineering operating model

[Roadmap](../../ROADMAP.md) · [Quality and security](../assurance/README.md) · [Five-assignment pilot](PILOT.md) · [Git and CI/CD](GIT.md) · [Knowledge and learning](KNOWLEDGE.md) · [Reporting](REPORTS.md)

Use the current work item, specification, tests, register and evidence report. The coordinator records decisions where they already belong. A short change can fit on one page. Keep all existing technical gates, review requirements and human authorities.

## Executive delegate

Apply the [decision principles](../../ROADMAP.md#coordinator-decision-principles) and [hierarchy](../../ROADMAP.md#decision-hierarchy). Check the [decision register](DECISIONS.md) before revisiting a settled question. For material changes use the [twelve questions](../../ROADMAP.md#twelve-decision-questions) and retain one decision reference in the handoff.

The coordinator leads delivery under standing instructions. Choose eligible work, sequence it, assign or release delegates, request independent review and route repairs without waiting for Michael. After a handoff, continue the next eligible step within the assignment unless its exit condition has been reached. Record routine decisions in the work item. A status update is not an approval checkpoint. Check [current authority](DECISIONS.md#current-authority) for superseded rules. Under DEC-008 the coordinator assigns eligible roadmap work and reviewers without another owner approval.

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

For Codex, map reader, planner, worker, mechanical and reviewer to `dotmac_reader`, `dotmac_planner`, `dotmac_worker`, `dotmac_mechanical` and `dotmac_reviewer`. Use the host's available roles under its routing instructions. Reuse an independent technical reviewer for design and final challenge if they did not implement the candidate. Reserve review capacity. Escalate a missing required review instead of silently substituting the builder. No standing agent pool is required.

The coordinator supplies each delegate with the shared `AGENTS.md` instructions and the [role-specific assignment instructions](#role-specific-assignment-instructions). Keep the role prompt short and task-specific: name one outcome, the bounded question or owned files, inputs and revision, permitted activity, evidence to return, exclusions and stop condition. Roles shape how work is done; they do not change authority, acceptance criteria or required independent review.

### Role-specific assignment instructions

Add only the applicable lines to the existing assignment brief. Each delegate reports its result and evidence to the coordinator, who integrates the work and updates the owning record.

| Role | Assignment instruction | Return |
|---|---|---|
| Coordinator | Check authority, live queue, dependencies, owners and available review capacity. Dispatch independent bounded work, resolve routine delivery choices, integrate evidence and continue the next eligible step. Keep reserved decisions with their authorised owner. | Current decision, owner, next action, dependencies and record updated. |
| Reader or researcher | Answer the stated question from the named owning sources. Search the required Knowledge scope, retrieve canonical records and verify current source material. Separate confirmed facts, inference and open questions; report source limits and access failures. Do not edit owned implementation or make policy decisions. | Concise findings with source links, evidence, scope and unresolved points. |
| Planner or designer | Define the smallest design that meets the stated outcome and existing principles. Identify contracts, dependencies, failure modes, alternatives and a discriminating example. Do not expand product scope or waive a gate. | Proposed decision and rationale, interfaces or files affected, risks, acceptance conditions and open decisions. |
| QA or test designer | Before implementation, derive an independent case from the requirement and constraints without relying on the builder's expected answer. State the predicted result, forbidden effects, observation method and a plausible wrong implementation the case rejects. Protect any blind sample under its governing decision. | Recorded prediction, case identifier, evidence method and relevant boundary. |
| Builder or worker | Change only the assigned scope against the pinned contract and base. Demonstrate the required red evidence, make the smallest complete repair, run the assigned focused checks and report exact outcomes. Preserve unrelated work; flag changed assumptions or scope before proceeding. | Candidate revision, changed files, red and green evidence, consumer impact and remaining risks. |
| Mechanical editor | Apply the supplied deterministic recipe only to the named files. Preserve surrounding content and report any mismatch that prevents an exact edit; do not reinterpret design or broaden scope. | Files changed, recipe outcome and any blocked items. |
| Independent reviewer | Inspect the pinned integrated candidate against the contract, prior decision and acceptance conditions. Reproduce key evidence, add a fresh discriminating case, and separate defects from optional improvements. Do not implement the candidate or accept your own changes. | Pass/fail by criterion, reproduced evidence, findings with severity and the next required action. |
| Master-plan conformity checker | At dispatch and handoff, check the exact candidate against the master principles and current decisions. Work beside the technical reviewer. You must neither build nor technically review that candidate. | For each finding: governing requirement, affected files and claims, concrete mismatch and evidence, blocker or recommendation, and smallest correction. |
| Reporter | Follow [report instructions](REPORTS.md). Read the named sources only, state the as-of time and evidence links, and label uncertainty. Do not edit work queues, assign tasks or turn a report into an approval. | Read-only status or report with source and freshness. |

Use specialist roles only when the risk or task calls for them. A master-plan conformity checker cannot also be the builder or technical reviewer for that candidate. For other combined roles, record the boundaries and preserve independent review wherever required.

## Agent limits

**The project sets no fixed headcount.** One coordinator dispatches across all active assignments. For each additional task, check that it is ready, independently owned and worth the cost of coordination. Account for nested work, shared resources and the capacity to integrate and review results. Observe active workspace instructions and the host's actual limits. Do not start extra sessions to bypass them.

| Work | Staffing |
|---|---|
| Routine status, scheduled reports, triage or a simple lookup | Normally handled directly. Split independent read-only checks only when they materially improve the result. |
| Bounded change | Assign a builder or designer and an independent reviewer, including for small changes. The coordinator dispatches, integrates and records under DEC-007. |
| Material design or parallel investigation | Add each delegate for a distinct question, such as a security decision, independent source analysis or a separate consumer exercise. Release the slot when the result is available. |

Check active owners and branches before dispatch. Record the purpose and owned scope in the assignment. Reuse the same findings across roles. Queue extra work when capacity is full and preserve independent review. Escalate recurring failures after the existing review limit instead of adding reviewers in a loop. Only one writer may change a shared resource at a time, including across separate sessions. The scheduled reporter reads without taking ownership. These are operating rules. They do not impose a machine-wide process limit across separate tools.

### When to change the active team

The coordinator chooses staffing at dispatch and reconsiders it when work finishes, blocks or changes scope. Apply [DP08–DP20](../../ROADMAP.md#coordinator-decision-principles). Use available slots without seeking another approval inside the current mandate. Count active delegates across parallel assignments. Reserve capacity for required independent verification.

| Decision | Conditions | Example |
|---|---|---|
| Add a delegate | A ready task has a distinct output, a named owner and a clear stopping point. It can progress safely now. It shortens a material wait, provides a required independent check or addresses a specific risk worth the cost. | A reader derives boundary cases while the builder prepares the environment. The independent prediction still precedes implementation. |
| Add another independent stream | Prerequisites are met, files and resources are disjoint, integration ownership is clear and the coordinator can review both handoffs. Check expected time saved against handoff and merge effort. | A domain investigation proceeds while the Kernel reviewer verifies a repair. |
| Hold or queue | There is no separate deliverable, a prerequisite for the proposed activity is missing, the team needs the same writer or test server, or a new assignment would crowd out required review. | Two migrations need the same database. Serialise the runs. A second agent cannot remove that wait. |
| Release or reassign | The result is delivered, the task is waiting on another party, or work overlaps. Preserve the evidence, next action and owner before releasing the slot. | A researcher awaiting licensed access records the gap and yields capacity. |

**When all slots are occupied.** Do not ask Michael for a slot. Prioritise independent review and work that unblocks others. Save a handoff and release a blocked delegate when safe. Otherwise queue the highest-priority ready work and dispatch it when a slot becomes available. Recheck the live queue and ownership first. Never duplicate a writer or skip a required review to free capacity.

**Adjust capacity without an approval round.** Start independent work immediately when the criteria above are met and capacity is available. There is no requirement to demonstrate a backlog first. For a material staffing experiment, record the expected improvement, comparison window and stop condition in the assignment. Compare time to verified completion, measured cost, rework and contention. Reduce staffing when the work overlaps, review stalls or the extra capacity fails to help. Where the evidence is unclear, use the smaller safe team. Report the result during normal review.

**If capacity cannot increase**, keep the queue moving at the available limit. Record the constraint as information, without making it a pending owner decision. If the host or workspace limits later change, reassess the effective capacity automatically. Never modify permissions, buy capacity, bypass limits or create extra sessions to increase it.

## Speed and risk decisions

**Seek the shortest time to a verified outcome.** Use the [decision hierarchy](../../ROADMAP.md#decision-hierarchy) to establish what must hold. Compare ways of delivering that same outcome, including waiting time, handoffs, integration, review and likely rework. Do not wait for a scheduled report or for all agents in a batch to finish. Start the next independent task as soon as its inputs are ready.

### Decide at each handoff

1. **Find the bottleneck.** Check the live queue, branch owners, pending reviews, running checks and available resources. Identify the next evidence that would unblock the most important outcome. Prioritise the repair of a shared check or an outstanding review when it holds up multiple consumers.
2. **Split by result.** Give each independent task one deliverable, owner, input revision, resource boundary and stopping point. Identify who integrates it. Start all useful, eligible tasks that fit the available capacity and preserve required review. Give small changes a proportionate independent check.
3. **Choose the safest fast path below.** Where timing is uncertain, try a reversible split with an observable stopping point. No numerical estimate is required for obvious cases. For a material trade-off, compare expected completion times and record the assumption that would change the choice.
4. **Reassess on each result, failure or capacity change.** Integrate verified work as it arrives, recheck inputs, release blocked capacity and immediately resume the next eligible task. Cancel redundant work safely. When nothing useful is eligible, record what will unblock it and stop launching work.

| Situation | Act now | Risk and stop condition |
|---|---|---|
| Independent and ready | Parallelise isolated changes, source checks, consumer exercises and independent derivations. Run compatible checks together on the same immutable candidate with separate outputs. | If writers overlap, resources contend or reviews queue faster than they finish, stop adding builds. Reassign capacity to verification or the blocking dependency. |
| A dependency is unsettled | Continue authorised work that survives either outcome, such as reading sources, challenging a proposed contract or preparing synthetic fixtures. Label assumptions and keep draft results separate. | If the pending choice changes the expected result, defer the dependent part. Never mark a row ready or start its implementation early. |
| One shared resource or high-impact change | Give the mutation one owner. Parallelise independent read-only analysis, risk review and recovery preparation. Sequence writes, migrations and dedicated-server jobs. | Stop the affected mutation on a stale base, writer conflict, missing required prediction, invalid test evidence or an unproven recovery requirement. Reconcile before resuming. |
| Required authority, input or safety condition is missing | Record the precise blocker and the next check. Route only genuinely reserved decisions to the appropriate human. Dispatch unrelated work. | Time pressure never authorises a bypass, extra spend, live-data access, self-review or a weaker acceptance standard. |

### Avoid wasted work

- **Duplicate runs.** Before launching a long check, compare candidate, lock, environment, interpreter, configuration, case IDs and purpose with running and completed jobs. Share matching evidence where permitted. Preserve independent reproduction where required. Run focused checks during edits and full qualification on the integrated candidate.
- **Stale results.** Pin each handoff to its inputs. When a contract, policy or gate changes mid-run, identify affected cases. Keep unaffected evidence and discard superseded results from the current verdict. A passing branch cannot qualify a changed integration.
- **Shared blind spots.** Give independent QA the agreed question and sources before showing the builder's expected answer. Resolve disagreement with a discriminating case. Additional copies of the same review do not establish independent evidence.
- **Throughput loss.** When integration or test waits grow, investigate their cause before adding workers. Reduce overlapping work, finish pending reviews and compare elapsed time, escaped defects, rework and cost on comparable assignments. Keep an approach only while the quality guarantees hold.

### Worked decisions

| Scenario | Expected coordinator action |
|---|---|
| An independent source check takes 12 minutes and a consumer exercise takes 8. Both are ready and combining the results takes 2 extra minutes. | Run both now. Expected elapsed time is 14 minutes instead of 20. If both require exclusive access to the same resource, serialize that part. These are illustrative estimates. |
| A fault runner has invalidated several results, as in [D-073](../assurance/REVIEW.md#d-073-closure-cases). | One owner repairs the runner. In parallel, a reviewer derives negative cases and a reader maps affected evidence. Reconcile once against the corrected candidate, then reuse the common result within its scope. Preserve independent verification and each affected decision. |
| A shared audit contract might omit a real state transition, as in [D-077](../kernel-plan/DEFECTS.md). | Challenge the design with a concrete transition before code. Continue unrelated reviews. Keep dependent implementation parked until the corrected design and prerequisites are accepted. |
| A reviewer becomes free while a long test is still running. | Review the pinned diff or another ready candidate immediately. Leave the test-dependent verdict pending. Reassess only what changed when the result arrives. |

For material choices, put one line in the existing handoff covering the bottleneck, action, evidence or risk, owner and next trigger. Use the [pilot](PILOT.md#measurement-at-handoff) and [weekly review](REPORTS.md#weekly-planning-and-retrospective) to check the result. No separate meeting, queue or staffing approval is needed.

## Dispatch and handoff

Apply the [master readiness and verification stages](../../ROADMAP.md#readiness-and-verification-stages) to each activity. Keep unaccepted rows visible. Record any provisional assignment before implementation and revisit it whenever inputs change. A provisional start counts at first assignment for the Kernel pilot. Assign independent work during long checks.

Apply the [P1 knowledge workflow](KNOWLEDGE.md) in the existing brief. Verify the scope, current source and limits of relevant lessons before dispatch. Correct stale premises before handing off work. Builders and reviewers identify reusable findings. The coordinator maintains durable references and follows up on the next comparable case. Reports remain read-only.

Use the [master principles](../../ROADMAP.md#principles-of-composability) and [configuration checks](../assurance/CONFIGURATION.md). Include the applicable principle IDs and one discriminating scenario in the existing brief. Reject a customer-specific constant hidden in a reusable operation.

1. **Choose one outcome per assignment.** Check live [Kernel](../kernel-plan/WORK.md) or [domain](../domain-plan/WORK.md) status, predecessor evidence, active branches and file owners. Within [work authorised now](../../ROADMAP.md#work-authorised-now) and assigned scope, assess relevant existing Dotmac code, standard-library facilities, third-party libraries and test assets against the current contract before choosing an implementation for a material shared capability. Record candidates, fit, disposition and rationale in the existing brief. The coordinator records the assignment, base revision, scope, exclusions, reviewer, relevant [P1 checks](../assurance/README.md) and next decision. Enrol eligible Kernel assignments in the pilot at dispatch. Include these instructions in handoffs to older worktrees.
2. **Explain the risk.** State the consumer, harm if wrong, likelihood and consequence with reasons. Identify the source, scope and testable requirement. Separate authorised policy choices from standards. Use the [standards register](../assurance/STANDARDS.md) and retain its source restrictions. An unresolved source blocks only claims that need it. Use the contract’s strongest plausible failure to choose tests.
3. **Challenge before code.** For each new or changed material guarantee, give QA the requirement and constraints without the proposed implementation or builder's expected outputs. QA derives a case, predicted outcome, forbidden effects and a plausible wrong implementation that would pass an easier test. Resolve disagreement using the source or decision owner. Record the case ID, reviewer and agreed outcome in the specification before building. If the design changes, challenge the changed expectation again.
4. **Prove and implement.** The builder demonstrates the intended red result, implements and runs focused checks. When behaviour already exists, use an appropriate negative control. Contract-only work uses a reviewed decision table and counterexample. Routine editorial edits need a proportionate independent check of the changed claim or link. Do not invent code tests for them.
5. **Review the integrated result.** Apply the [Kernel gates](../kernel-plan/DELIVERY.md#what-counts-as-acceptance) or [domain gates](../domain-plan/ACCEPTANCE.md). Check the actual failure reason, candidate, outputs and absence of forbidden effects. For a shared gate, prove a genuine failure is detected and a broken or missing test cannot count as success. Reuse only matching evidence. Record disagreement, fixes and remaining uncertainty. Follow the [review escalation rule](../kernel-plan/DELIVERY.md#review-rounds) for recurring failures.
6. **Close the loop.** Coordinator updates the owning queue, evidence links, defect IDs and pilot measurements. A technical result is limited to its tested scope. Reopen compromised claims and trace affected consumers. For repeated faults record cause, prevention change, owner, next comparable test and observed effectiveness. Send formal decisions to the appropriate human through the established process.

If implementation predates this procedure, record the stage actually reached and apply the remaining steps. Never backdate a pre-code challenge. For a repair, first reproduce the defect and check related occurrences. No extra full run is needed solely to produce a report.

## Learning from implementation gaps

Use [Q3](../assurance/README.md#local-requirements-and-evidence) during implementation, review and integration. At each handoff compare the promised outcome, observed result, actual reason for failure and forbidden effects. Check a changed prerequisite against the specification, the queue's `After` column and the impact report. Investigate unexpected passes, missing cases, conflicting instructions, consumer workarounds, repeated corrections and regressions introduced by a repair.

1. **Capture the signal when found.** In the existing work item record the requirement, candidate, expected and observed result, smallest reproducer, severity and affected guarantee. Distinguish a suspicion or near miss from a confirmed defect. Link confirmed defects to the owning register. A normal planned failing test needs no incident record. Follow the existing safety and escalation rules immediately for serious incidents. Keep sensitive data out of evidence.
2. **Contain and trace.** The coordinator holds affected decisions and continues independent work. An independent reader checks related contracts, callers, tests, shared tools and earlier acceptances. Record what was checked, reopen invalidated claims and preserve unaffected evidence. For [D-073](../assurance/REVIEW.md#d-073-closure-cases) this includes every acceptance relying on the faulty distinction between collection failure and a failed assertion.
3. **Explain the miss.** Identify both the cause and the earliest check that should have caught it. Distinguish an absent rule from a rule ignored, an ineffective check or an ambiguous handoff. Link similar prior findings. Assign a builder or designer to fix the defect and the smallest useful prevention change, preferably a discriminating regression or a clearer existing contract. Verify the original failure and a contrasting case independently.
4. **Change the process within authority.** The coordinator may adjust dispatch, ownership and sequencing. Record material changes and superseded instructions in the [decision register](DECISIONS.md#current-authority). Changes to mandatory standards, safeguards, risk acceptance or reserved scope follow their existing decision route. Keep formal corrective actions in Issues under the [management review procedure](../assurance/README.md#management-review).
5. **Verify prevention separately.** For escapes, repeat failures, repair regressions and shared gaps, name the action owner, independent verifier, next comparable case and expected observable result. Link the repair evidence. Keep effectiveness pending until that case is observed. At the next handoff record the result and evidence. If it recurs, reopen the action, reassess the cause and apply the [review escalation rule](../kernel-plan/DELIVERY.md#review-rounds). Report overdue or untested actions in the weekly review.

Append one line to the existing handoff for each prevention action.

```text
Finding ID / missed check and cause / related claims / prevention and owner / verifier / next case and expected signal / pending or observed result with evidence
```

## When to involve specialists

- **Every public Kernel or library change.** A fresh consumer uses the public contract, examples and an installed package. Without reading implementation files, attempt a normal operation, deliberately misuse it, then recover from the diagnostic. Record what worked, where help was needed and the exact failure. Reuse an independent installed-consumer test when it already proves this. Put friction in the review. A missing promised operation or misleading result blocks the related guarantee.
- **Security-sensitive change.** Review actors, assets, permissions, tenant boundaries, data handling and failure consequences before implementation. Exercise denial and check for leaks, partial writes and effects. Follow additional money, access and upgrade review rules where applicable.
- **P4 capability design when authorised.** Test a complete headless task, discoverability, recovery and reuse across two supported configurations. Keep display decisions outside shared rules.
- **P5 selected journey.** Research representative users, context, barriers, accessibility and recovery before committing to UI. Test a prototype with intended users and record task completion, errors, assistance and feedback against preselected targets. Agent simulations can expose hypotheses. Human validation remains open until actual users participate. Implement screens only at the authorised caller stage.
- **Operational change.** Involve the service owner before qualifying migration, deployment, restore or incident response. Use only authorised environments and synthetic records. A rehearsal carries no release authority.

## One assignment brief

Copy into the existing record and reuse its links. The coordinator supplies the assignment, decision basis and risk. Put the applicable role instruction above into each delegate's handoff. QA records its prediction before implementation. The builder and reviewer supply the results.

```text
Readiness / permitted activity / pinned inputs and review / upstream holds / reconciliation owner and trigger
ID / role / consumer and one outcome / exclusions / predecessor evidence / owner and reviewer / base and files
Task-specific instruction / permitted files or question / required deliverable and evidence / stop condition
Candidate assets / contract and constraint fit / adopt, adapt, wrap, replace or gap / rationale
Applicable DP and CP IDs / material decision reference if needed / invariant versus customer choice / counterexample
Applicable Knowledge references and limits / source and P1 IDs / risk and harm / acceptance condition / escalation owner / pilot slot if applicable
QA author and time / case / independent prediction / forbidden effects / discriminating wrong behaviour
Master-plan conformity checker / dispatch and handoff / exact candidate / governing requirements / findings and evidence
Red result / candidate and artifacts / checks and exact outcomes / public consumer attempt
Independent challenge / unresolved risks / finding IDs / decision, evidence and next action
Reusable lesson / saved slug and version or pending update and owner / next comparable case
```

For example, when a fault runner sees a nonzero exit, QA should predict two different outcomes for a collection error and an assertion failure. Prove that only the intended assertion earns detection credit. See the [D-073 closure cases](../assurance/REVIEW.md#d-073-closure-cases).

## Decision boundary

Agents investigate, draft, implement and challenge. The coordinator records local engineering outcomes. Formal policy, scope exceptions, risk acceptance and releases stay with authorised humans. Apply [Governance authority](../assurance/STANDARDS.md#authority-and-scope), including independent human verification of control effectiveness. A scheduled report, meeting, passing metric or exhausted review budget cannot grant approval.
