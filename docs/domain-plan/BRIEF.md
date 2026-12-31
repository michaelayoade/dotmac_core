# Decision brief template

Copy once per coherent rule. Keep it short enough for a domain owner to challenge. A reader should be able to implement and test the decision without opening the previous implementation. Mark gaps explicitly. Delete prompts once answered.

## 1. Question and consequences

- ID, revision, date, researcher, independent reviewer and decision authority.
- In one sentence, which decision changes a real outcome? Who relies on it? Give a concrete failure and its consequences.
- Define the vocabulary, units, relevant dates, actors and distinctions that matter. State what is outside the decision.

### Domain and jurisdiction

Put a short scope line under the discovery title and in the domain index at `dotmac_domain/README.md`. Give the business domain, decision and jurisdiction. If a paper mixes scopes, label each rule or group of rules separately. Carry the same scope reference into the specification, cases and handoff.

| Scope | What to record |
|---|---|
| Jurisdiction-independent | Name the exact operation and assumptions. Identify any local choice left to the caller. This makes no claim of worldwide legal validity. |
| Jurisdiction-specific | Give a stable jurisdiction code, country and applicable level or subdivision, issuing authority, subject, affected parties or transactions, applicability conditions, governing event and effective period. Link the provision and applicable policy version. For local evidence record the repository, revision, path and expected title or key. |
| Comparison only | Name the other jurisdiction or framework and why it was examined. Keep it out of local requirements and expected results unless separately established as applicable. |
| Unresolved | State the missing fact, source, date or authority and who can resolve it. Discovery may close with a gap. Block only the dependent claim. |

A source's `legal_force_where` in the catalogue informs the inquiry. Explain why it applies to this decision. Separate the research date from the effective period. For overlapping regimes, identify each applicable rule and how conflicts are resolved, or leave that decision open. Never infer jurisdiction from currency, language, user location or a deployment default. Keep local policy selection outside generic calculations.

### Invariants and settings

Apply the [master principles](../../ROADMAP.md#principles-of-composability) and [customer settings boundary](SETTINGS.md). List the fixed invariant, supported choice, authorised setter, scope, validation, versioning and missing-value behaviour. Give two configurations that change the answer without changing code. If the operation is fully invariant, say why. Keep statutory examples out of generic inputs and defaults. Identify separately what would require a new algorithm.

## 2. Sources that govern

Use the [order of authority](README.md#where-a-rule-comes-from). Link the primary text. Record jurisdiction, effective dates, amendments and adopted profile. Explain why the clause applies to this operation. Separate representation or interchange rules from business behaviour.

| Source | Version and clause | Binding, standard or practice | What was read: text, preview, or another's account | What it requires | What it leaves open |
|---|---|---|---|---|---|
| S1 | … | … | … | … | … |

- Give every mandatory requirement a clause ID. Distinguish recommendations and examples from obligations. Justify exclusions from the claimed scope.
- For an uncovered choice record the sources checked and the gap. Identify each supported policy by ID, version, owner, rationale, approval status and effective dates. Never infer a default from an old application.
- Identify the affected clauses, policy versions, consumers and cases to revisit when a source changes. Preserve enough information to explain earlier results.
- Classify each claim as **required**, **permitted**, **practice**, **inferred** or **unresolved**. An inference is ours, and says so. Record a source that couldn't be read. A legal reading is for a qualified person.
- No in-house code, test or earlier decision is evidence for a rule.

## 3. Challenge and disposition

| Rule ID | Facts and scope | Expected outcome or alternatives | Why this outcome matters | Evidence IDs | Decision and owner |
|---|---|---|---|---|---|
| R1 | … | … | … | … | … |

- Derive a counterexample that distinguishes two plausible interpretations. Show the exact consequences of each. Include a case in which the proposed generalisation fails.
- Classify each rule as a general operation, explicit policy, module orchestration, product convention or obsolete behaviour. Explain the boundary. Decide to keep, revise, separate, retire or leave open. Record the reason even when preserving behaviour.
- Where claims conflict, first test for different dates, jurisdictions or callers. If unresolved, state the narrow question, options, consequences, affected IDs and authority needed. Bring material policy choices to the owner. Never resolve them by implementation convenience.
- **Discovery exit.** Another reader can locate the sources, explain the disagreement and name what remains unknown. A discovery report can recommend no library.

## 4. Proposed public contract

Give the exact typed signature, a valid caller and a refused caller. Define the domain of each input, immutable result types, typed failure variants, stable codes, precedence for simultaneous errors, units and boundaries. Document what the caller must supply and what the library guarantees. Distinguish omission, null, zero and invalid data where relevant.

List all invariants, dependencies and exclusions. Describe the choice of precision, rounding stage, ordering, calendar and timezone only where applicable. Identify the smallest usable operation. Demonstrate a second independent use or a credible policy variation. Explain why the boundary survives it.

## 5. Derive the cases

| Case ID | Rule ID | Inputs and policy version | Exact value or typed refusal | Independent derivation | Wrong behaviour caught |
|---|---|---|---|---|---|
| C1 | R1 | … | … | … | … |

Separate conformance cases from policy cases. Link every mandatory provision in scope to an executable check. Cover every decision branch and every typed fault. Include limits on both sides, a new adversarial case and a property across inputs. State how to verify that a refusal has no effects. Derive expectations by reasoning, a worked calculation or an independent reference. Never import the old implementation to generate expected answers.

## 6. Decision and change impact

- List the consumers, what the standards leave them to choose, and what each permitted policy means for them. Record independent review of any revised expectation before implementation.
- State the effect on previously recorded results, compatibility, replay, versioning and rollback. No silent recalculation or data changes. Separate code version from policy identity and effective dates.
- Link each rule to its evidence, test IDs and eventual qualification report. Include decision date, authority, reviewer, objections, resolution and superseded IDs. Preserve previous versions.
- **Specification exit.** No unresolved choice can alter a promised output. An independent reviewer can derive the case table and reject a plausible incorrect design. Record approval for the bounded specification or return it for clarification. This does not certify code.
