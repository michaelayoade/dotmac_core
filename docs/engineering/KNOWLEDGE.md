# Knowledge management and continuous learning

[Master roadmap](../../ROADMAP.md) · [Operating model](README.md) · [Current authority](DECISIONS.md#current-authority) · [Weekly review](REPORTS.md#weekly-planning-and-retrospective)

P1 uses Knowledge MCP to carry verified lessons between agents, repositories and sessions. Git owns specifications, engineering decisions, queues and local evidence. Governance and controlled systems retain policy, approvals and execution evidence. Issues own formal corrective actions. A memory can point to any of these sources. It cannot grant permission, establish acceptance or change a customer setting.

## Before dispatch

Search with an explicit project scope such as `project:dotmac_core`, `project:dotmac_domain` or `project:dotmac_standards`. Use `global` for shared questions. Retrieve the relevant canonical records. Check the scope returned, including global matches, against the target repository, current instructions, source revision and evidence.

Carry applicable record IDs, limits and a relevant counterexample into the existing brief. Verify an old claim that work is blocked or finished before acting on it. When current evidence disproves a premise, correct the brief before dispatch, trace affected claims and reconcile the memory. Pause only decisions that require unresolved facts.

## At handoff

During authorised delivery, builders and reviewers identify what another team could reuse. The coordinator checks the owning source, then updates the canonical record after substantial work. Capture a verified constraint, decision and rationale, rejected approach and reconsideration trigger, or failure and tested correction. Keep routine progress, raw logs and test output in their owning records. Link the slug and version from the handoff.

Use the narrowest applicable scope. Keep one record per lesson and preserve its history. Include these details in the body where the service has no dedicated field.

```text
Lesson / scope and exclusions / owner / source and exact revision / evidence pointer
What was observed / confidence and limits / action next time / review date or trigger
Superseded guidance / independent check / prevention outcome or pending observation
```

## Reconcile and verify

- Use the advertised contract and only statuses permitted for the writer. A proposal is a `candidate`. Use `confirmed` for verified facts, `approved` only to reference an actual authorised decision, `resolved` for a closed issue and `superseded` for replaced guidance. Preserve links between old and new records. Never infer approval from a label.
- For a dispute, mark the uncertainty in the body, link competing evidence and suspend reliance on the disputed claim. Mark archived context as historical in the body and identify any successor. Neither disputed nor archived is a separate service status.
- Read before writing. Create with `expected_version=0`, update with the retrieved version and reread on conflict. Reconcile concurrent changes. Supplying `links` or `evidence_refs` replaces the entire list, so retain valid entries. Read back the saved scope, slug, status, version and source.
- Store only permitted summaries and references. Exclude credentials, personal or customer data, restricted text and private prompts. Report access failures and scope denials. Never broaden scope to evade a refusal.
- If a read or write fails, record the missing lookup or pending update, source and owner in the existing handoff. Continue safe independent work. Retry and reconcile when access returns. A failed write remains pending.

## Verify learning

Follow the [implementation feedback loop](README.md#learning-from-implementation-gaps). At the next comparable assignment, an independent reviewer checks the expected signal. Keep effectiveness pending until observed. If the failure recurs, reopen the action, search for related cases and revise the prevention. Weekly reports flag missing, stale and conflicting records and compare observed outcomes. Reporting runs remain read-only.

**Example from [DEC-009](DECISIONS.md).** A regression protected the K17a dependency on K12a. A later review found K11a missing its dependency on K06b. One edge test could not catch the second omission. The team added an import-to-queue check and retained independent review of designs without code. A future agent should use both checks and consult DEC-009 for follow-up evidence before claiming the prevention worked.
