# Configuration and evidence control

[Roadmap](../../ROADMAP.md#principles-of-composability) · [Queue](../kernel-plan/WORK.md) · [Existing gates](../kernel-plan/DELIVERY.md) · [Review boundaries](STANDARDS.md#authority-and-scope)

## Before dispatch and at handoff

Use `python3.12 -B tools/assurance.py` from Core. This read-only local check is also part of `tools/check.py`. The same command reads the working checkout in a branch or CI. Record its Git revision and whether it is dirty before relying on the result. No sibling checkout, credentials or running service are required.

- The Kernel queue owns each current state after K05. Keep the root README and roadmap linked to the live queue. Retain dated historical evidence. Do not copy a second live status table into either entry point.
- The tool checks queue shape and identity, prerequisite closure through K19e, state syntax, explicit defect references and holds, and local acceptance report headers. Accepted uses the label `Accepted` linked to `evidence/ID.md`. Reopened names the linked defect and links to the historical report with the label `accepted`. Keep each defect ID unique and each row in the nine-column register intact. Other states use the names in [tracking](../kernel-plan/DELIVERY.md#tracking) followed by an optional comma and detail.
- Start an acceptance report with `# ID · Evidence` and table fields for an accepted candidate or accepted text with a backticked revision, an independent reviewer and the local decision. Record all [handoff details](../kernel-plan/DELIVERY.md#evidence-template) including later reassessments. Structural checks cannot tell whether a candidate ran, an interpretation was correct or a reviewer was independent.
- For a defect invalidating an accepted gate, add an explicit line in [DEFECTS.md](../kernel-plan/DEFECTS.md) of the form `Hold D-123: K06a, K06b` and reopen the affected rows together. Keep the hold outside the historical defect narrative. Remove only the independently reverified IDs when recording replacement evidence and updating their states. Never erase the original finding.
- The tool also compares imports between Core modules with the queue's `After` column. It cannot see a need in a design that has no code yet, or one from a function added later to an older module; for those the reviewer derives the inputs from the specification ([Learning from implementation gaps](../engineering/README.md#learning-from-implementation-gaps)).
- A clean consistency result allows work planning. It cannot qualify a package or grant approval. Reopened ancestors appear under unresolved prerequisites. Do not count them as currently accepted because their old reports exist. A dependent keeps its own recorded state until the coordinator reviews the impact. Investigate the affected guarantee and preserve unrelated results. Eligibility checks prerequisites only. Check additional restrictions, worktrees, ownership and capacity manually.
- On a record error, reconcile the contradiction against the authoritative evidence. Never change a verdict simply to satisfy the tool. Keep independent work moving. Report missing evidence explicitly.

## Plan the checks and verify reuse

Run these from the delivery checkout. Set QUEUE_ROOT to the authoritative queue checkout and BASE_SHA to the integration base. Record both revisions and any pending changes.

```sh
python3.12 -B -m tools.readiness --root "$QUEUE_ROOT"
python3.12 -B -m tools.impact recommend --base "$BASE_SHA"
```

The [readiness view](../engineering/READINESS.md) identifies open contracts for coordinator review. Confirm amendments, transitive holds and exclusive ownership in the live register and worktrees. The [impact view](../engineering/IMPACT.md) proposes initial feedback scope. Missing inputs require investigation and broader checks. Neither tool grants a verdict or changes CI.

Before proposing reuse, obtain the expected identity independently from the current candidate and the evidence digest from a trusted source. Run the [comparison](../engineering/IMPACT.md#compare-evidence) against a clean checkout. Record the source, scope, decision and any checks still owed. Discard a proposed match if the base, configuration, tests, tools, environment, artifacts or required guarantee change. A match alone proves neither provenance nor independent reproduction. Missing, contradictory or inconclusive evidence leaves the affected work unverified.

## Baseline for a reusable component

Use the existing evidence handoff as the baseline. Capture the following at the decision, with immutable references. The coordinator reconciles it after integration. No separate per-component database or new review meeting is needed.

| At the decision | Evidence to retain |
|---|---|
| Design | Work and principle IDs, requirement, authoritative source or decision, owner, risk, fixed invariants and customer settings. For each material quality risk specify workload, environment, measure, agreed limit and boundary counterexample before observing results. |
| Verification | Requirement → specification and case ID → test or review → expected and actual result → exact candidate and decision. Link the pre-code prediction, independent challenge, exclusions and defect IDs. For a changed check include valid, deliberately wrong and unavailable or broken evidence cases. |
| Integration | Repository and full revision, clean or pending state, relevant source and policy revisions, lock and tool versions, built artifacts and digests, exact suites and execution references. List transitive consumers and identify what can be reused or must be rerun. The local report covers Kernel queue relationships only. |
| Qualifying a profile | Follow the [production receipt](../product-line/PRODUCTION.md#build-receipt). Distinguish shipped implementations from mutable customer settings. Record the versions used by the scenario without copying customer data or credentials. |
| Distribution and support | Before release, identify compatible versions, support owner and period, upgrade path, deprecation notice and rollback. Check dependencies, licences, inventory, provenance and vulnerability handling under S3 and S4. Name the private reporting route, triage owner, remediation target and verification process. Retain release evidence separately. |

For a changed domain paper or source after acceptance, keep the previously reviewed revision and link the new one. Identify affected claims, justify no impact or obtain independent re-review before relying on a changed answer. Record the scope of any superseding decision in the [domain queue](../domain-plan/WORK.md). A newer file on disk cannot silently inherit an older verdict.

Review pilot costs, agent errors, missed findings and the effectiveness of corrective actions through the [existing reviews](../engineering/REPORTS.md). Use [ISO 10007](https://www.iso.org/standard/10007) and [ISO/IEC 26563](https://www.iso.org/standard/43122.html) as configuration management references. The [secure development framework](https://csrc.nist.gov/pubs/sp/800/218/final), [ISO/IEC 30111](https://www.iso.org/standard/69725.html) and [maintenance guidance](https://www.iso.org/standard/80710.html) inform later release decisions. Local checks do not certify conformity or activate hosted controls.
