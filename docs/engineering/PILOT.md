# Pilot for five new Kernel assignments

[Operating model](README.md) · [Kernel queue](../kernel-plan/WORK.md) · [Defect register](../kernel-plan/DEFECTS.md) · [Report instructions](REPORTS.md)

**Question.** Does independent test design before implementation reduce corrections and escaped defects at an acceptable cost, with the same acceptance gates?

## Enrolment

Baseline 31 December 2026, `dotmac_core@c688145a93154c32847228cae844d7e4f6d4c9dc`. At this snapshot 34 of 49 rows were Open. Of the remainder, three were Accepted, nine Reopened for G4, two in Review and one Assigned. The snapshot records queue labels only. Verify live dependencies, active worktrees and actual ownership before dispatch.

The coordinator fills the first vacant slot **at the first eligible assignment**, before outcomes are known. Take the first five distinct new Kernel work IDs moving from Open to Assigned after this baseline. If assigned together, use queue order. Record the timestamp with zone, assignment revision, owner, reviewer and link to the working specification. Preserve the order and subsequent evidence. Check for missed assignments against queue history and working records before claiming that the sample is complete.

Exclude pre-existing work including K07b, K12a, K17a, repairs such as D-073, reacceptance, reassignment, domain work and documentation-only maintenance. A genuine new Kernel contract-only row is eligible. For a misleading Open label check actual start evidence. Record any further exclusions with reason and reference below. If a slot later blocks, is cancelled, fails or missed early QA, keep it with the reason. Record protocol deviations. Never replace it or backfill a pre-code review.

| Slot | Work ID | Assigned time and revision | Owner and independent reviewer | Specification and QA case | Outcome and evidence |
|---|---|---|---|---|---|
| 1 | K08b | 31 December 2026, 08:57 WAT, provisional, contract `ea29a00`, on K07b `8651abd` | builder of K07b; an independent reviewer | [brief](../kernel-plan/evidence/K08b-brief.md), [cases before code](../kernel-plan/evidence/K08b-qa.md) | first review of the code, 31 December 2026, `b727678`: rejected, two faults in the program and gaps in the tests; repaired, and accepted in review at `d28109a`, 1 January 2027; the measurement follows with its evidence |
| 2 | K19a | 2 January 2027, 08:09 WAT, paper and cases `5f81382` on `main` `deece54` | a builder for the tests first; an independent technical reviewer and a separate conformity checker, neither of whom wrote code or tests | [paper](../K19a-assembly.md); cases and promises before code, 2 January 2027, 08:08 WAT, on `work/k19a` | first review of the code, 2 January 2027: corrections needed, so no first-review acceptance; accepted in its third reading at `6c14bbc`, the same day. Two full runs, the first red by five faults (D-137). Blind: 18 of 22, then 47 of 50. Defects D-137 to D-139, none escaped, none caused by a repair. From assignment to the last commit 2 hours 29 minutes; review wait, active minutes and cost: unknown. Consumer: a package from outside uses it by the wheel (A30). Follow-up until 16 January 2027. [Evidence](https://github.com/michaelayoade/dotmac_core/blob/main/docs/kernel-plan/evidence/K19a.md) |
| 3 | K19b | 2 January 2027, on `main` `a3f5360` | tests first by one builder, code by another; an independent technical reviewer and a separate conformity checker | [paper](../K19b-extension.md) | assigned |
| 4 | Vacant | — | — | — | — |
| 5 | Vacant | — | — | — | — |

Additional exclusions or deviations belong here with date, ID, reason and source. None recorded at launch. 2 January 2027, K19a: enrolled some twenty minutes after its assignment, by the coordinator, found by the daily brief; no outcome was known. The queue said Open meanwhile. 31 December 2026, K08b: its cases were written before this pilot asked for them and before the design was finished; assigned provisionally, before its predecessors were accepted again (D-073). This index links the owning queue and reports. Only the coordinator writes it. A slot never grants a work assignment.

## Measurement at handoff

Add these fields to the existing evidence report. Record actual observations, including unsuccessful work. Use `unknown` for missing measurements and `pending` for an observation window still open. Record a zero only after checking the relevant source.

```text
Slot / ID / assignment and decision timestamps with zone / candidate / observation cutoff
Peak active delegates or unknown / reason for staffing changes and observed effect / dispatch record
Ready work delayed solely for a slot, with start and end or unknown / other blockers separately
Main bottleneck / dispatch choice / review or test wait / rework / observed outcome
Pre-code QA reference and time / prediction / changes from challenge / any deviation
First candidate review result / corrective rounds / all candidate review rounds
Confirmed defect IDs / escape IDs / repair-induced IDs / overlap / evidence references
Elapsed hours / active agent minutes / recorded blocked hours and reason / time source
Measured cost, currency and metering source / separately measured tokens or other units
Consumer task and recovery result / remaining risk / review owner and next check
```

- **First review** means the first independent review of the complete implementation or decision table. A pre-code design challenge, rerun or preliminary check is separate. Count success only when acceptance required no correction at that review. Report successes over rows with a first-review decision and show how many remain unreviewed.
- **Corrections and cost** include failed attempts. Count review rounds per row and show the median with sample size. Measure elapsed time from dispatch to the technical decision, including waits. Keep direct work minutes by agent separate from elapsed time because parallel work overlaps. Use attributable tool records only. Never estimate cost from elapsed time or collect private prompts or credentials.
- **Defects** use the [existing definitions](../kernel-plan/DEFECTS.md#three-measures). Count unique confirmed IDs affecting the sample, including cross-row defects once. Report escaped and repair-induced counts separately over those IDs. A defect may be in both. Track escapes for 14 calendar days after each acceptance as a common comparison window. Keep later discoveries in the normal register. Report partial follow-up separately.
- **Experience** records whether the intended consumer completed the promised task from public guidance and recovered from misuse without reading implementation. Explain any exclusion for a purely internal change.

## Review and decision

For [delivery speed](README.md#speed-and-risk-decisions), compare elapsed time to independent technical completion and verified outcomes per comparable period. Separate queue wait, review backlog, integration and test contention. Count overlapping waits once in total elapsed time. Keep estimates separate from measurements. Show incomplete work and remaining follow-up alongside results so fast failures or deferred checks cannot look like gains.

At baseline, the register recorded 0 of 12 initially accepted rows without first-review correction, 26 escapes and 14 repair-induced defects among 72 confirmed defects. Those historical groups have different scope and observation periods. Use them for context only. Compare like work with matching observation windows where evidence allows. Prior cost and timing are unknown unless measured.

Report progress at the weekly review. At five dispositions, show all slots, deviations, unresolved risks, missing data, review rounds, time and cost. Revisit when all applicable follow-up windows close. If stalled, review blockers without substituting rows. The coordinator keeps, adjusts or stops optional pilot practices based on the observed results and records the reason. Preserve required safeguards and refer only changes outside the existing mandate to the decision owner. Favour an approach that reduces rework without weakening detection, increasing material escapes or imposing disproportionate measured cost. If comparison is inconclusive, state what remains unknown. Five observations cannot establish causation. Existing quality and security gates remain in force.
