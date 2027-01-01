# PL1 · Capability and feature catalogue

[Reference architecture](README.md) · [Selection contract](VARIABILITY.md) · [Expected outcomes](TESTS.md)

A capability is behaviour with a named owner. A feature is a choice visible to a product family. A package delivers code. One feature may need several packages and several features may use the same package. Keep a single source for each fact.

## First family · calendar decision fixture

**Scope.** A headless caller requests a nominated day in a specific month. At P4.2, policy selection uses an immutable synthetic descriptor only, with no policy records or activation claim. At P4.3 and later, synthetic administrator setup activates the fixture policy through the module's authorised policy operations. The host selects supported mechanisms and supplies trusted context. At the persistent stage, the capability records the resulting decision with versioned provenance. The same module must serve callers who need a date and callers who allow omission. No scheduling, payment terms, holidays, recurrence engine, billing or real customer configuration.

**Starting assets.** CAL-01 is locally qualified in `dotmac_domain/docs/evidence/CAL-01.md`. Its public contract is in `dotmac_domain/docs/specification/CAL-01.md`. The P4 module and extension are proposed fixtures. The names below are logical IDs for this design, with no corresponding release claim.

| Stable ID | Family choice | Authority and delivery | Variation and proof |
|---|---|---|---|
| F1 · `decision` | Required in every member | `fixture.decision` owns the record and command. It calls `dotmac_month_days.place_day`. | Exact, moved and omitted results retain their meaning. Invalid input causes a typed refusal. P4 A–E. |
| F2 · `missingDay` | Exactly one of `BACKWARD`, `OMIT`, `FORWARD` | P4.2 uses immutable synthetic descriptors only. At P4.3 and later, the synthetic customer administrator activates a scoped fixture-policy version through authorised module operations; the module resolves it. CAL-01 supplies the calculation. The module owns how a successful outcome is stored at the persistent stage. | Supply the immutable descriptor at P4.2; activate the fixture policy explicitly during administrator setup at P4.3 and later. Test a short and a full month. P4 A–C and G. |
| F3 · `tag` | Optional extension, explicitly selected or excluded | `fixture.tag` owns a namespaced, optional text contribution to the decision and requires F1. It owns no decision writer. | When absent, a supplied tag is unknown. When present, authorised users may supply it at creation. It never changes the date. P4 D and F. |

Shared technical prerequisites include Kernel contracts, a trusted host binding and strict checks. Persistence and effect delivery enter at the corresponding [P4 steps](../capability-plan/README.md#atomic-handoffs). They are obligations of the selected operation. A member cannot switch off isolation, checks, audit or transaction guarantees to become a smaller product.

## What differs between members?

| Member | F1 | F2 | F3 | Reason to exercise |
|---|---|---|---|---|
| A | Required | BACKWARD | Absent | Demonstrate an unchanged, minimal schema and a moved date. |
| B | Required | OMIT | Present | Demonstrate an omitted result and an isolated extension. |
| Additional test configurations | Required | All three | Both values | Separate a policy change from a schema change. Six total combinations include A and B. |

**Shared change test.** Change the decision module's mapping of an exact date in a disposable faulty candidate. Every affected member should detect it. Then introduce a tag-only fault. A member built without the extension must retain the original schema, outcome and permissions. No application name is an input to domain logic.

## Catalogue entry for a real proposal

Record one entry per material choice. Keep identifiers stable across renames. Retire an identifier rather than reusing it with a different meaning.

| Field | Evidence required |
|---|---|
| Identity and need | Family ID and revision, feature ID, named consumer, journey and concrete consequence of omission |
| Ownership | Decision authority, authoritative contract and version, public operation, module and single writer for each business fact |
| Choice | Mandatory, optional or alternative, cardinality, when bound, permitted values, required and excluded features, supported combinations |
| Inputs | Approved policy, applicability and dates, P3 contracts, compatible versions, public providers and requested permissions |
| Proof | Source or policy ID → rule → feature → member → package and configuration → positive and negative case → result |
| Change | Compatibility, deprecation, persisted-data effect, migration and recovery owner, affected members and evidence to reopen |

Before adding a feature, show two meaningful outcomes or a mandatory common requirement. Prefer a typed parameter for a local policy choice. Use a separate capability when ownership or effects differ. A suggested feature from a new product remains a proposal until its scope and evidence are reviewed.
