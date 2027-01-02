# Usable delivery sets

These cumulative internal qualification targets implement the [master roadmap](../../ROADMAP.md#deliver-usable-sets). [DEC-036](../engineering/DECISIONS.md) owns the allocation. This table guides verification. Earlier targets remain independently reusable. Target numbers grant no feature entitlement or publication approval.

[WORK.md](WORK.md) remains the sole status ledger. Rows below name new work once, in dependency order within each target. Follow its `After` edges. Each target requires accepted rows and an independent installed consumer using public names only.

| Target | Newly included work | Standalone consumer outcome |
|---|---|---|
| Core 0.1 · typed values | K01, K02, K03, K04, K05 baseline, K05.1a, K05.1b, K05.1c | An independent package supplies a frozen Point or integer-pair field. An application constructs and validates typed records, defaults, nullable values and contributions without changing Core. |
| Core 0.2 · declarations | K06a, K06b, K06c, K07a, K07b, K08a, K08b, K15a | A schema tool resolves immutable descriptions, identities, relationships and lifecycle rules and rejects an invalid graph. |
| Core 0.3 · composition | K19a, K19b, K19.1 | An independent host composes two modules and extends one base differently in two isolated assemblies without Core edits. |
| Core 0.4 · authority | K11.0, K11a, K11b, K12a, K13a, K13b | A headless host binds an actor to an authorised tenant and compiles row and field access, rejecting self-grants. Database enforcement begins at 0.5. |
| Core 0.5 · internal storage | K09a, K10a, K09b, K12b, K10b, K09c, K10c, K12c, K07c, K09d | A separately installed adapter consumer migrates, upgrades and restores a synthetic composed database without web services, then verifies another internal write with tenant isolation and rollback. |
| Core 0.6 · internal durable effects | K16a, K17a, K18a, K16b, K16c, K17b, K18b, K16d, K18c | An independent recording sink consumes committed outbox events through the worker boundary, survives a crash before acknowledgement and observes the same event ID on retry with durable acknowledgement. |
| Core 0.7 · public record operations | K14a, K14b, K14c, K14d, K15b, K07d, K13c, K12d | A headless application creates, queries, updates, transitions and deletes authorised records and relationships, administers access and demonstrates audited bootstrap and recovery. |
| Core 1.0 · composed Kernel | K19c, K19d, K19e | An independent host installs an empty Kernel, adds a capability, disables and re-enables it, then upgrades and restores all stores from frozen artifacts. |

Durable effects precede CRUD because mandatory effect wiring precedes reads and writes. Core 0.6 seeds its worker demonstration through a synthetic qualification harness, exposing no internal commands. For 0.5 and 0.6, absent a supported public consumer boundary, keep the target unqualified and reconsider combining it with the next set. Never bypass internal interfaces or widen APIs to pass.

Each target is proved by its own tests: its new modules' generated faults are noticed by test cases that need nothing beyond the target ([DEC-038](../engineering/DECISIONS.md)). A fault whose first failing case is one of these counts from the record of the full run; every other one is judged again without the later parts (DEC-080).

## Qualify Core 0.1 first

The [Core 0.1 definition](../releases/0.1.md) owns the exact boundary and seven mandatory qualification criteria. Build one `dotmac-core` 0.1.0 wheel containing only the package root and its 18 listed modules, metadata, typing marker and licence. Provide the required start page as the metadata long description, with no additional wheel file beyond the section 4 allow-list. The existing all-module 0.0.1 wheel and [outside runner](../../tools/outside.py) provide baseline evidence only. Shipping later unqualified modules with a warning cannot satisfy 0.1.

Install that same frozen wheel away from repository sources on Python 3.12 and 3.13. Run `points`, `pairs` and the independent `walks` consumer against those bytes. Demonstrate typed valid records, external fields, contributions, defaults and nulls, with exact result and fault types. Refuse wrong pair elements or arity, invalid defaults and bool as integer at runtime. Include malformed external data shapes or keys (D-103) and an external kind returning `Accepted(None)` for a nonnullable integer (D-104).

Require strict mypy and Pyright acceptance and exact negative diagnostics, plus declaration checks. Record candidate, lock, tools, wheel and installed-tree hashes, commands, test IDs and outcomes for both interpreters. Require the seven criteria, applicable [G1–G6 gates](DELIVERY.md), full statement and branch coverage, all meaningful generated faults detected and independent review. D-101's inconclusive full run proves no qualification.

Core 0.1 excludes persistence, identity, access, lifecycle execution, commands, events and public CRUD. Later targets qualify only their stated contracts. Real PostgreSQL proof uses the dedicated test server. Missing evidence blocks the affected target. Stage D release controls, publication and deployment require separate authorisation.

Core 0.1 and [0.2](../releases/0.2-evidence.md) are qualified internally. What may start now is in the [roadmap](../../ROADMAP.md#work-authorised-now). Preserve DEC-035's sample limits, stricter access rule and stated qualifications. Target completion never clears an unresolved prerequisite.
