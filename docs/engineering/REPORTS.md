# Engineering reports and review cadence

[Operating model](README.md) · [Pilot](PILOT.md) · [Management review](../assurance/README.md#management-review)

**One report around 08:00 Africa/Lagos each day.** Include weekly planning on Monday and the previous month's management brief on the first calendar day. If both fall together, combine all three sections in one delivery. The weekly and monthly reviews are due even when development is quiet.

## Read-only reporting procedure

Normally compile the brief directly. Use parallel read-only checks only when the [staffing criteria](README.md#when-to-change-the-active-team) justify them. Keep every participant within the same reporting scope and deliver one consolidated brief.

1. Read current instructions, [roadmap](../../ROADMAP.md), [Kernel queue](../kernel-plan/WORK.md), [domain queue](../domain-plan/WORK.md), [defects](../kernel-plan/DEFECTS.md), [pilot](PILOT.md) and applicable evidence. Use a scoped Knowledge search and retrieve relevant canonical records. Report access limitations without exposing credentials. Treat Knowledge as discovery. Cite the owning sources.
2. Check local revision, status, recent history and active worktrees. Distinguish main, pending working changes, branch-only results and verified evidence. A prior accepted link in a Reopened row is historical. Count the current state in the last column. Check prerequisites and occupancy before naming eligible work. Reconcile the main register with active branches. If sources conflict, flag the conflict and leave the disputed verdict open.
3. Use the last successful report as cutoff when available. Otherwise label the interval and use the preceding day, week or calendar month as appropriate. Always include currently unresolved material risks. State the observation time, evidence scope and any missing inputs. Deduplicate by work or defect ID. Link to precise files, headings or revisions. Skip unsupported estimates.
4. Reports are advisory and read-only. Never create or update Knowledge records from a reporting run. Never edit queues, claim work, start tests, accept risks, open Issues, contact others or deploy through a reporting run. Send the summary privately to Michael. A human decision can lead to a recorded ADR or an owned Issue through the approved process.

## Daily stand-up

During active development, give the owner a short asynchronous update. Aim for six lines with source links. If idle with no change or new decision, suppress the routine update where supported. Report missing access as a limitation, never as inactivity.

```text
As of / comparison period / revisions
Verified since last report / what remains provisional
Active work and owners / main bottleneck / what can run safely alongside it
Blocked claims / new risks / rework and affected IDs
Only if a reserved decision is blocked, give the specific constraint, consequence and recommendation
DEC-028 counts / accepted, clean independent samples, builder-complete / next eligible action / pilot slots filled and deviations
```

During DEC-028, show accepted, clean independent sample and builder-complete counts separately, with net acceptance under [formal acceptance first](../../ROADMAP.md#formal-acceptance-first).

## Weekly planning and retrospective

Apply [Deliver usable sets](../../ROADMAP.md#deliver-usable-sets) in this weekly brief. Show the current smallest usable target and its integrated qualification evidence. Measure elapsed time between independently qualified sets and, separately, between actual authorised releases, citing comparable event dates and owning evidence. Show unknown without comparable events. Activity, row counts and qualification events cannot substitute for release events. Keep individual row acceptance, integrated set qualification, release and deployment distinct.

Use the [master targets](../../ROADMAP.md#readiness-and-verification-stages) as diagnostics. Show A/B/C elapsed times, queue and review waits, time to first failure and time to verified acceptance. Separate timeouts, cancellations and missing proof. Record needless repeats, evidence reused and provisional work reconciled or discarded. Report first-review successes over decided rows with pending counts and measured escapes. Investigate delay and rework together. Never relax proof to meet a time or percentage target.

Check [prior decisions](DECISIONS.md) for material changes in evidence. Apply the [staffing criteria](README.md#when-to-change-the-active-team) to recorded delays. Distinguish ready work waiting for an agent from work blocked by review, dependencies, approvals or shared infrastructure. Use the [speed and risk decisions](README.md#speed-and-risk-decisions) to assess the previous allocation. Where measured, show time to verified completion, waiting time, rework, quality and cost together. Identify one avoidable wait and a safe way to remove it if the evidence supports one. Report staffing adjustments, observed outcomes and capacity constraints as information. Never request staffing approval. The delivery coordinator manages allocation during active work. This reporting run remains read-only.

Combine with the daily brief. Review progress against priorities, upcoming eligible rows, occupancy, dependency conflicts and stalled work. Report first-review acceptance, corrections, escapes, repair-induced defects, review rounds, elapsed time, review wait and incomplete pilot observations with denominators. Where attributable cost is available, include failed attempts and report total measured cost per independently accepted component in the same cohort. Show unknown for missing costs or no acceptances. Review [implementation gaps](README.md#learning-from-implementation-gaps) by finding ID. Show affected claims, repairs, recurring causes, outstanding prevention actions with owner and next check, and observed effectiveness on comparable cases. Keep absent observations pending. Recommend one improvement with an owner, evidence to collect and a review trigger. Propose priorities for the next week. Maintain the assigned scope until the owner changes it.

Review [knowledge and continuous learning](KNOWLEDGE.md#verify-learning) in this same brief. Link the lessons applied and the observed outcomes on comparable assignments. Flag recurrences, disputed or superseded guidance, failed lookups and pending updates for the delivery coordinator. Give the owning source, next check and owner. Keep missing measurements unknown and unobserved effectiveness pending.

For [Git and CI/CD](GIT.md), compare blocked PRs, stale review evidence, required checks, failed or cancelled runs and time spent waiting. Report observed protection drift separately from build failures. Link the exact candidate and run. Missing access leaves enforcement unverified.

## Monthly and milestone review

Prepare a human review brief for the completed month, a programme milestone or a serious escape. Report quality trends, risks, security and AI use, user feedback, service readiness where applicable, action effectiveness, resources and unresolved exceptions. State what needs a decision and the consequence of deferral. For the pilot, show the entire sample and follow-up maturity. Use the same evidence when reviews coincide.

Michael or the authorised human owner chairs and records decisions, accountable people, due dates and follow-up. A generated brief is preparation only. An actual serious issue goes to the coordinator immediately during active work, without waiting for a scheduled summary.
