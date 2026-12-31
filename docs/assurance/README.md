# P1 · Quality, security and engineering assurance

[Master roadmap](../../ROADMAP.md) · [Standards register](STANDARDS.md) · [Configuration and evidence](CONFIGURATION.md) · [Initial evidence review](REVIEW.md)

**Use from the next assignment.** This is the project’s manual review procedure. Existing executable gates remain in force. Record the applicable checks in the existing specification and handoff. Link the same evidence wherever it applies. No separate suite, runtime dependency, ISO certification or organisation-wide policy change follows from this procedure.

## How to decide

1. **At assignment**, name the change, owner, affected promises, applicable IDs below and the next decision (discovery, local acceptance, hosted enforcement, release or operation). Always consider Q1, S1 and A1. Use A1 when agents participate. Add other rows by trigger. Group exclusions under a short reason. A discovery that recommends no library can finish without a build.
2. **Before implementation**, specify the observable result and strongest counterexample. For a changed trust boundary, identify the actor, asset, crossing, abuse case, consequence and planned control. State what must remain unchanged on refusal. Select measurable targets before observing results.
3. **At review**, use the existing [Kernel](../kernel-plan/DELIVERY.md) or [domain](../domain-plan/ACCEPTANCE.md) gates. Follow one requirement through the implementation to an actual result and challenge one assumption independently. Verify the identity of the tested candidate. Reuse unchanged evidence only within its original scope and validity.
4. **Decide per claim.** Mark each applicable row demonstrated, failed, unverified or out of scope with reason. A failed or unverified requirement due at this decision blocks that claim and its dependants. A future trigger stays pending. Continue independent work. A missing ISO clause blocks reliance on that clause. A separately justified local rule can still be tested. A missing governing domain rule cannot be replaced with an invented default.
5. **On change**, follow affected consumers, configurations and prior results. Reopen only the dependent claims. Recheck a shared tool once on the affected set and link the result from each row. Preserve the original evidence and record what supersedes it.

## Local requirements and evidence

These IDs are local review prompts. Formal control IDs and approved mappings belong to Governance. The named role supplies the evidence. The existing independent technical reviewer checks it.

| ID | Trigger and owner | Required evidence by the indicated decision |
|---|---|---|
| Q1 | Every decision · author | Source and permitted use or authorised choice, scope, requirement, example, counterexample and trace to verdict. For a rejection or research gap, record why and the condition for reconsideration. |
| Q2 | Code or check changes · builder | At local acceptance, record red and green results, both strict checkers, coverage, collection, deliberate faults by outcome and installed consumer where applicable. Demonstrate that a broken check cannot report success. Use the existing thresholds. |
| Q3 | Defect, suspect evidence or recurrence · coordinator | Before closure, classify severity and scope, reproduce, identify cause, repair, retain regression, independently verify and check related occurrences. For repeated escapes record a prevention action and measure its effect on the next comparable change. |
| Q4 | New or changed capability, boundary or quality target · designer | Before acceptance, select relevant characteristics such as correctness, reliability, performance, interoperability and maintainability. Give each a workload or scenario, pass condition and observed result. Include rejected compositions and compatibility impact where relevant. |
| S1 | Every change · author | At review, classify inputs, outputs and evidence. Use synthetic examples, minimise retained data, restrict evidence access and check the diff and logs for disclosures. Stop and escalate suspected exposure through the authorised incident route. Never paste the material into a finding. |
| S2 | Identity, tenant, privilege, untrusted input or side effect · designer and builder | Before accepting that boundary, trace the threat to a safeguard and a failing abuse case. Prove the permitted path and the refused outcome, including absence of unauthorised reads, writes or effects. Apply the actual contract and [trust scope](../TRUST.md). |
| S3 | Dependency, tool, build or workflow changes · build owner | At change review record origin, resolved versions, integrity, permissions, advisory and secret review, and disposition. Before distribution require a component inventory, dated scan results, reproducible build inputs and provenance tying the tested artifact digest to the shipped one. |
| S4 | Hosted enforcement or release · repository owner | Before claiming protection, verify required checks, protected branch, trusted source, clean run for the exact candidate and a negative demonstration. For release, retain artifact identity, independent approval, rollback plan and response owner. |
| A1 | AI-assisted work · coordinator | Before sharing, verify the permitted use, tool, data class and access boundary. At handoff identify the agent’s role, input categories, reviewed changes, independent validation and accountable human. Exclude credentials, restricted sources and unnecessary prompt contents. |
| DP1 | Personal data, including telemetry or test records · data owner | Before processing, document purpose, fields, access, retention, disposal and applicable obligations. Test isolation, redaction and deletion or authorised retention. Escalate unresolved privacy decisions before using real records. |
| O1 | Durable state, recovery or live service · service owner | Before qualifying recovery, exercise failed change, restore, readback, authorised write and replay against agreed recovery targets. Before live service, demonstrate monitoring, incident triage, containment, communications, recovery and follow-up with owners and times. |
| V1 | Common asset or supported variation · product line owner | At the relevant assembly gate trace feature to approved variants, dependencies, conflicts, tests, affected members and [build receipt](../product-line/PRODUCTION.md#build-receipt). Prove valid and refused combinations and separation of members. |

## One record in the existing handoff

Use one line per distinct decision or group of checks with the same outcome. Link existing fields instead of duplicating them. For example, an access contract can demonstrate a refusal using a synthetic verifier while database tenant isolation remains pending until the database gate.

```text
Work ID / decision due / candidate or document revision / owner / date
Local IDs / applicable source and version or authorised decision / exclusions and reason
Guarantee or risk / test or review ID / expected and actual result / status
Evidence reference and scope / reviewer / affected consumers / next trigger
Blocking finding or Issue / action owner / due gate / independent closure evidence
```

When a formal mapping is needed, use the [standards record](STANDARDS.md#verification-record). Keep formal approval, risk acceptance and certification separate from technical results.

## Risk decisions

For a material risk, use the existing handoff to name the asset, actor or failure, consequence, likelihood and impact with reasons. Record the safeguard, test, remaining exposure, responsible owner and review trigger. Escalate decisions beyond the contract to the accountable human. A technical reviewer can report a remaining risk. Only the authorised decision maker can accept it. Reference the controlled risk record for organisational decisions.

**Example at the [D-073 snapshot](REVIEW.md#d-073-closure-cases).** Q2 and Q3 protect the reliability of Kernel acceptance. A collection failure can give the same exit status as an assertion failure. Recurrence is confirmed on that candidate by 89 variants. The impact is high for confidence in every row relying on that runner. There is no measured production failure in this evidence. The check owner must distinguish test phases, demonstrate a collection-only refusal and reconcile the affected results. Until independent review, the nine affected G4 decisions remain open. Unrelated domain discovery can continue. A change to the runner or test framework triggers another check of this distinction.

**Example for a new tenant boundary.** S1 and S2 protect another tenant’s records. A caller who supplies a valid record ID from outside their scope could read or change restricted data. Assess likelihood from the reachable entry points and authority checks. Treat unresolved cross-tenant access as blocking. Use synthetic tenants with distinct records, exercise a permitted operation and a refused one, then inspect stored data, events and audit output against the contract. A passing in-memory refusal leaves database isolation unverified until exercised through the actual adapter.

## Management review

Follow the [engineering report cadence](../engineering/REPORTS.md) and include [pilot observations](../engineering/PILOT.md) while the pilot is running. The coordinator prepares the evidence. The human owner chairs, decides and signs the management review.

At each programme milestone and after a serious escape, the coordinator prepares a short review for the accountable owner. Use [defect definitions](../kernel-plan/DEFECTS.md), consistent time windows and explicit denominators. Compare escapes, repair-induced defects, first-review acceptance, invalidated checks, open security risks and overdue corrective actions against the previous period. Record missing data as unknown. Include feedback from consumers and results of prior actions.

The owner records decisions on priorities, resources, training, process changes and the next effectiveness check. For a repeated failure, choose a change to the process and compare the next comparable sample. Track formal corrective action in Issues with a named owner, due date and closure verification. A local defect ID can link to the Issue. Commission a separate independent assessment before claiming management-system effectiveness.
