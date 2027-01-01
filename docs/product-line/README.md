# Product line engineering for Dotmac

[Master roadmap](../../ROADMAP.md) · [Feature catalogue](FEATURES.md) · [Configuration rules](VARIABILITY.md) · [Production plan](PRODUCTION.md) · [Family tests](TESTS.md)

**Design baseline · 31 December 2026.** Software Product Line Engineering (SPLE) connects P1–P5. It answers three questions for each family. What must every member do? Which differences are supported? How can another engineer reproduce a specific member and its evidence?

The first example uses two synthetic consumers of the [calendar capability proposal](../capability-plan/README.md). Everything in this directory describes intended behaviour. No product portfolio, executable configurator, new Kernel dependency, release or implementation assignment is implied.

## Reference architecture

```text
Family scope and choices       Asset contracts and evidence
           │                              │
           └──────► Feature catalogue ◄───┘
                            │
Member selection ──────────►│◄──────── Approved inventory
                            ▼
                 Host composition tooling
                     validate choices
                            │
             ┌──────────────┴──────────────┐
             ▼                             ▼
     Locked assembly plan             Evidence plan
     artifacts and bindings       shared and member tests
             └──────────────┬──────────────┘
                            ▼
                   Verified family member
```

**Keep ownership explicit.** The family owner names the intended users, outcomes, exclusions and supported combinations. The feature catalogue points to the contract for each capability. A module owns business meaning, state, operations, migrations and requests for access. A domain library owns its pure calculation. The host supplies approved technical configuration and provider bindings; it cannot choose or activate live business policy. Under DEC-001, the authorised customer administrator owns scoped business policy and effective dates and activates them through capability operations when persistence is in scope at P4.3 and later. P4.2 uses immutable declaration/test descriptors only, with no policy records or activation claim. The Kernel sees generic declarations only.

A future host tool translates a product selection into inputs for existing contracts. It may reject an unsupported family combination. It delegates module resolution and extension isolation to K19a/b, access to K11–K13 and authorised activation to K19c. No second registry, permission engine, policy interpreter or migration runner. Feature selection never grants a right.

## Decide whether the products form a family

Start with two contrasting use cases and one change that both should absorb. Identify the stable behaviour, intentional differences and the first incompatible case. If they share only infrastructure, keep separate families on the same platform. A useful standalone library still qualifies on its own. There is no obligation to create a feature switch or another product.

For a proposed real family, record its decision owner, customer outcome, supported members, excluded variants, common capabilities, real examples of variation, expected benefit and maintenance cost. Identify the smallest journey that could disprove the design. A reviewed decision to share a library without a shared product model is a valid result. Revisit the boundary when the second caller requires incompatible contracts or repeated special cases.

## Handoffs into the roadmap

| ID | Timing and owner | Deliverable and acceptance question |
|---|---|---|
| PL1 | P1 and P3 · family designer | [Catalogue](FEATURES.md). Can a reviewer trace an outcome to one owner and identify which variation actually needs support? |
| PL2 | Alongside K19a/b design · assembly designer | [Variation rules](VARIABILITY.md). Can every declared choice be resolved or refused with a precise explanation? Keep the Kernel queue independent. |
| PL3 | P4.1 · module and assembly owners | [Production plan](PRODUCTION.md). Can a second builder identify every input, output, check and rollback action without knowing the original builder's environment? |
| PL4 | P4.2–P4.5 · test owner and independent reviewer | [Family tests](TESTS.md). Prove isolated assemblies, negative cases and reproducibility on exactly the supported artifacts. Respect the prerequisites of each P4 step. |
| PL5 | P5.1–P5.4 · product and release owners | Replace fixtures with an approved family, enumerate supported real profiles and verify each claim. No synthetic case counts as product acceptance. |

These handoffs follow the entry conditions of their P4 or P5 step. P1–P3 continue under their existing queues. The coordinator dispatches eligible P4 work under [DEC-008](../engineering/DECISIONS.md#subsequent-direction). Choosing a product, its users and its journey stays with the owner at P5.1. Standalone tooling outside that mandate still needs a separate assignment. Keep product assets, tooling and configuration outside both the Kernel and domain wheels. Instantiate database and transaction resources separately for each application. No shared session, credentials, tenant context or implicit changes to other installations.

## Standards and scope

This is an SPLE-informed design. The public summaries of [ISO/IEC 26550](https://www.iso.org/standard/69529.html) and [ISO/IEC 26580](https://www.iso.org/standard/43139.html) distinguish the general reference model from the feature-based approach. Use [variability traceability](https://www.iso.org/standard/43118.html), [product line testing](https://www.iso.org/standard/43113.html) and [measurement](https://www.iso.org/standard/43123.html) as investigation leads. SEI provides practical guidance on [managing variations](https://www.sei.cmu.edu/library/variability-in-software-product-lines/) and [production planning](https://www.sei.cmu.edu/library/guidelines-for-developing-a-product-line-production-plan/).

The fixture rules and gates are Dotmac design proposals. No clause-level ISO conformance is claimed. Before adopting a normative requirement, check the source permissions, edition, applicable clauses and amendments under P1. Record the evidence in the standards catalogue.
