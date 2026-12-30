# Decision brief template

Copy once per coherent rule. Keep it short enough for a domain owner to challenge. A reader should be able to implement and test the decision without opening the previous implementation. Mark gaps explicitly. Delete prompts once answered.

## 1. Question and consequences

- ID, revision, date, researcher, independent reviewer and decision authority.
- In one sentence, which decision changes a real outcome? Who relies on it? Give a concrete failure and its consequences.
- Define the vocabulary, units, relevant dates, actors and distinctions that matter. State what is outside the decision.

## 2. Sources that govern

Before any history. One row per source, in the [order of authority](README.md#where-a-rule-comes-from).

| Source | Version and clause | Binding, standard or practice | What was read: text, preview, or another's account | What it requires | What it leaves open |
|---|---|---|---|---|---|
| S1 | … | … | … | … | … |

- Mandatory requirements, each with its clause. Permitted variations, named as the source names them.
- Decisions outside every source. They need an explicit policy and an owner.
- What happens when a source changes: which policy version keeps earlier results explainable.

## 2b. Evidence and history

A separate paper by a separate person, opened at the comparison.

Search scoped Knowledge and retrieve relevant canonical decisions. Trace representative calls from the original request through validation, calculation, persistence, corrections and failure paths where relevant. Read specifications, ADRs, review outcomes, commit history, tests and implementations across the affected products. Include a conflicting or superseded source where one exists.

| Source ID | Repository + revision + path/symbol or record + version/date | Scope and effective period | What it establishes | What it leaves open |
|---|---|---|---|---|
| E1 | … | … | … | … |

Classify each claim as **authorised**, **observed**, **inferred**, **proposed** or **unresolved**. Name the authority and reason for an authorised claim. If the reason was lost, say so. Separate an inference about intent from an observed outcome. A copied test and the original test share one origin. A passing example, a newer commit or majority behaviour cannot settle a disputed policy.

For an externally governed rule, verify the applicable primary authority, edition, jurisdiction and effective period. Flag any unresolved applicability for a qualified decision. Record missing access or a failed lookup. Never invent a historical rationale or include private customer data.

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

Cover every decision branch and every typed fault. Include limits on both sides, a new adversarial case and a property across inputs. State how to verify that a refusal has no effects. Derive expectations by reasoning, a worked calculation or an independent reference. Never import the old implementation to generate expected answers.

## 6. Decision and change impact

- List affected consumers, prior tests and fixtures, missing protections, known differences and the reason to preserve or change each outcome. Record independent review of any revised expectation before implementation.
- State the effect on previously recorded results, compatibility, replay, versioning and rollback. No silent recalculation or data changes. Separate code version from policy identity and effective dates.
- Link each rule to its evidence, test IDs and eventual qualification report. Include decision date, authority, reviewer, objections, resolution and superseded IDs. Preserve previous versions.
- **Specification exit.** No unresolved choice can alter a promised output. An independent reviewer can derive the case table and reject a plausible incorrect design. Record approval for the bounded specification or return it for clarification. This does not certify code.
