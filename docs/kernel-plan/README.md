# Dotmac Kernel delivery plan

[Master roadmap](../../ROADMAP.md) · [Live queue](WORK.md) · [Agent workflow](DELIVERY.md)

**Next work items — K07b and K12a in review, K17a in design, then K08b. First the repair of the fault tool, [D-073](DEFECTS.md).** K05.1a, K06c and K11.0 are accepted. K05.1b to K06b, K07a, K08a, K11a, K11b and K15a were, and are reopened for one part of their evidence. The contracts of fields, schemas and records are [frozen](evidence/K05.1c.md#freeze). The acceptance test for the entire Kernel is an independently installed application made from synthetic modules, running on PostgreSQL with no changes to the Kernel.

The initial baseline was `7aa60f4`. Use the queue and linked acceptance evidence for current contracts. Future rows are proposals until accepted. A row does not authorise deployment or product migration.

## How to use this directory

| Reader | Start here | Result |
|---|---|---|
| Coordinator | [Work queue](WORK.md) and [agent workflow](DELIVERY.md) | Choose one eligible row, assign files and an independent reviewer, record evidence |
| Completed example | [K05.1 brief](K05.1.md) and [acceptance](evidence/K05.1c.md) | See how an outside consumer proved the extension boundary |
| Builders | [Architecture](ARCHITECTURE.md) and the assigned row | Know which decisions the component owns and which it must delegate |
| Test author | [Test catalogue](TESTS.md) | Reuse fixtures and expected outcomes across components |
| Reviewer | [Acceptance and handoff](DELIVERY.md) and [trust decision](../TRUST.md) | Report a reproducible gap or sign the exact revision |

## Preserve the work already accepted

| Unit | Existing contract and evidence to retain |
|---|---|
| K00 · Engineering | [Local check command](../../tools/check.py), [architecture rules](../../tools/architecture.py), [negative controls](../../tests/test_enforcement.py) and [workflow](../../.github/workflows/check.yml). Local enforcement is recorded. Hosted enforcement remains unverified. |
| K01 · Fields | [Text](../K01.1-text-field.md), [integer](../K01.2-integer-field.md), [decimal](../K01.3-decimal-field.md), [boolean](../K01.4-boolean-field.md), [date](../K01.5-date-field.md), [UTC datetime](../K01.6-datetime-field.md), [UUID](../K01.7-uuid-field.md), [choice](../K01.8-choice-field.md), [nullable](../K01.9-null.md) |
| K02 · Constraints | Owned by each K01 field. Keep valid limit, invalid definition and boundary cases. Omission belongs to the declaration. |
| K03 · Validation | [Field answers](../../src/dotmac_core/fields.py) and exact fault tests in [units](../../tests/units). Keep one validator per kind. |
| K04 · Schema | [Definition, validation, extension](../K04-schema.md). Keep native, contributed and data-defined parity. |
| K05 · Record | [Construction and access](../K05-record.md). Preserve typed, immutable values and supplied/default provenance. K05 supersedes the pre-K05 construction restriction in K04. |

The [repository ledger](../../README.md) records K01.8, K04 and K05 as accepted at this baseline. K02 and K03 are already delivered through K01. Do not manufacture extra packages or count their tests twice.

## Build in this order

1. **Extend a frozen Kernel.** K05.1 proves an external field. K06–K08 describe, link and resolve types. K19a and K19b prove composition in memory early, before storage hardens the design.
2. **Establish authority.** K11–K13 define the caller, tenant and permissions. K15 can describe transitions independently. Neither path exposes a write operation.
3. **Prove storage.** K09 and K10 use real PostgreSQL and a restricted role. Prove isolation, atomicity, migration and restore before allowing consumers to mutate data.
4. **Give every operation one owner.** K16 opens the command boundary. K17 and K18 join that transaction. K14 exposes authorised reads and writes. K15 and K07 add transition and relationship behaviour.
5. **Prove the assembled system.** K19 removes, reinstalls and upgrades independent modules, then repeats the proof from built artifacts. No ERP, Sub, Books, web, API, CLI, AI or worker implementation is required.

Unit numbers identify responsibilities. The **After** column of the queue governs order. Until a unit's final proof passes, report the completed rows only. Acceptance of the Kernel requires K19 and the whole-system evidence in the test catalogue.
