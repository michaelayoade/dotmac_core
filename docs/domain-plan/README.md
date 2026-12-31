# Domain knowledge and specification programme

[Master roadmap](../../ROADMAP.md) · [Current assignments](WORK.md#the-next-four) · [Domain coverage](COVERAGE.md)

Start with one assigned question. Establish applicable law, standards and the choices they leave. The [completed CAL-01 pilot](WORK.md#pilot-queue) illustrates the phases.

This is a development guide for independent domain libraries. It lives beside the [Kernel plan](../kernel-plan/README.md) for discovery. Only documentation lives here. Keep business code, fixtures, release artifacts and dependencies outside the Kernel repository. This plan neither changes a K row nor resumes an application.

## What success means

A reader can explain a rule without reading old Python. A builder can implement it from the specification alone. A reviewer can derive the right answer independently and show an example that defeats a plausible wrong implementation. A second caller can use the packaged rule without installing either Kernel or any Dotmac application.

Standards drive the design. Code volume, similarity to history and number of packages are irrelevant to acceptance. A justified decision to retire a rule, leave it in a product or use an established language facility is a useful result.

| Agent | Read | Return |
|---|---|---|
| Coordinator | [Queue and dispatch](WORK.md) | One eligible assignment with scope, owner, sources and reviewer |
| Researcher | [Decision brief](BRIEF.md) | Governing sources with version and clause, permitted choices, open questions and independent examples |
| Designer | [Decision brief](BRIEF.md) | A challenged decision table and the smallest coherent typed contract |
| Builder and test author | [Acceptance](ACCEPTANCE.md) | New tests, failing evidence, implementation and independent consumer |
| Reviewer | [Acceptance](ACCEPTANCE.md) and the approved brief | A fresh counterexample, findings and a verdict on the exact revision |

## Where a rule comes from

Start by separating [customer-managed settings](SETTINGS.md) from the reusable operation. Investigate authoritative sources for the actual claim. Use local variations to discover configuration needs. Do not require a country-by-country legal survey to specify neutral arithmetic. The hierarchy below ranks sources for a jurisdiction-specific research claim. It does not supply operational defaults.

| Priority | Source |
|---|---|
| 1 | Applicable legislation and regulatory requirements |
| 2 | Applicable authoritative domain standards |
| 3 | Explicit contractual and business policies |
| 4 | Established industry practice |

A lower source never overrides a binding higher one. Where a higher source permits alternatives, the choice is an explicit, named policy. The administrator configures supported choices. A pure library receives explicit values and cannot decide which law binds the customer.

1. Check `dotmac_standards/README.md` and the relevant catalogue entries for permitted use, edition and updates. Record the work ID in each relied-on source’s `used_by` list. Establish which sources govern this operation. Many only describe terms or an exchange format. Say which text was read, in which version and clause. Never claim conformity with a text nobody read.
2. Settle terms and invariants, then the permitted variations.
3. Define atomic components, then their typed contracts.
4. Write conformance tests from the clauses and from examples worked out by hand.
5. Implement and qualify.

**Earlier Dotmac decisions and implementations have no authority here** (the owner, the same evening: "discard previous decisions and use standards only"). They are no source of a rule, a default or an expected answer, and no difference from them needs a justification. That holds for the libraries. What a running application does stays as it is until its own change is approved, and what a change would touch there belongs to that assignment.

### Sources to investigate

Candidates. Discovery establishes which of them govern.

| Domain | Standards and frameworks |
|---|---|
| Money and currencies | ISO 4217, General Decimal Arithmetic |
| Accounting | IFRS, applicable GAAP |
| Fixed assets | IAS 16, IAS 36 |
| Revenue recognition | IFRS 15 |
| Financial instruments | IFRS 9 |
| Taxation | Applicable legislation and specifications of the tax authority |
| Banking | ISO 20022, ISO 13616 |
| Payments | ISO 8583, specifications of the payment scheme |
| Calendar and time | ISO 8601, IANA Time Zone Database |
| Recurrence | RFC 5545 and what extends it |
| Networking | IETF RFCs, IEEE standards |
| Telecommunications | TM Forum, Broadband Forum, ITU-T |
| Geography | ISO 3166 |
| Units of measurement | SI, UCUM |
| Business processes | BPMN, DMN |
| Education | 1EdTech, SCORM, xAPI |

## Who owns the decision?

Follow a real request backwards. Which facts did the caller supply? Which choice changed the result? Who had the authority to make it? Where did effects occur?

| Layer | Owns | Example |
|---|---|---|
| Domain library | A deterministic operation, its values, invariants and typed refusals | Resolve a declared day in a target month using an explicit short-month rule |
| Specialised policy | A dated, named rule set for a practice, jurisdiction or industry | An authorised administrator supplies the scheme, parameters, applicability and effective dates as versioned data |
| Module | Authorised retrieval of facts, policy selection, orchestration and effects through the Kernel | Load an agreement, calculate a boundary and record the result atomically |
| Kernel | Generic mechanics shared by modules | Validate a declaration, enforce permissions, isolate data and coordinate a transaction |
| Product and adapters | Composition, interaction and presentation | Choose installed modules, translate a refusal or display a date |

A module may depend on both the Kernel and a library. Neither foundation imports the other. A specialised policy can use a general library through its public contract. The general operation must work when that policy is absent. Keep product-only conventions in the product. Test this boundary by changing one policy or caller while leaving the general rule untouched.

### Ownership of facts

These decide who owns code and facts, and never what a domain rule says. Check the confirmed global Knowledge records `dotmac-build-once-reusable-belongs-in-kernel`, `dotmac-source-monoliths-decompose-into-modules` and `dotmac-platform-kernel-product-assemblies`. One real consumer is sufficient for a coherent capability. A synthetic second caller tests portability. It does not create a second owner.

Record the authoritative module and writer for each business fact separately from the library that computes an answer. Extracting arithmetic never transfers that authority. A change to a live writer needs its own parity, adoption, cutover and retirement evidence. None is authorised here.

### Design constraints

- Start with one decision and a named caller. Split responsibilities that have different reasons to change. Keep closely related invariants together. One assignment need not become one distribution.
- Use precise immutable values, explicit units, named outcomes and stable fault codes. Give optionality, absence and defaults different meanings where applicable. Make invalid combinations unrepresentable where practicable. Document runtime checks for facts that types cannot prove.
- Supply dates, rates, rounding, scales, ordering and other material inputs explicitly. No current clock, ambient decimal behaviour, mutable globals, hidden lookups, databases, network, framework or application types. No operational I/O at import or evaluation. Put translation and side effects at the caller.
- Prefer the standard library where sufficient. Justify each additional pure dependency, inspect its transitive dependencies and test its installed boundary. Avoid cycles, common utility packages without a coherent responsibility, general rule engines built in advance and a second implementation of Kernel facilities.
- Where multiple valid policies exist, name each policy and show how outputs differ. Never infer policy from an application name. Preserve enough version and input information at the module boundary to explain a historical result.

## How to start

Use [WORK.md](WORK.md) to assign one phase. Copy [BRIEF.md](BRIEF.md) into the assigned documentation location and keep the same rule IDs through review and tests. [CAL-01.md](CAL-01.md) is an earlier worked example from history. It is kept for the record and isn't used. No domain decision or release is approved by this plan.
