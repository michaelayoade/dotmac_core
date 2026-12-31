# Atomic work queue

At dispatch, apply the [operating model](../engineering/README.md) and check [pilot enrolment](../engineering/PILOT.md#enrolment). Before implementation link the independent QA prediction and discriminating case in the specification. Keep this queue authoritative for state.

Use one row per assignment. `After` lists every immediate prerequisite. K05 is the accepted baseline. A row becomes eligible when all predecessors are accepted and its files are available. **Open** is unassigned. Record the other [states and evidence](DELIVERY.md) in the last column. A row's ID also identifies its test group. All rows inherit the [common gates](DELIVERY.md) and [fixture definitions](TESTS.md).

A builder delivers the contract in the third column. The next two columns are minimum executable assertions for that contract. Start by making them fail for the intended reason. Add edge cases for each exposed branch. Public names are proposals. The row owns only the named behaviour.

## A · Extend, describe and compose in memory

| ID | After | Deliverable | Must succeed | Must refuse or contain | State |
|---|---|---|---|---|---|
| K05.1a | K05 | [Field declaration contract](K05.1.md) | An external frozen Point field creates a typed record and returns its own typed fault | Unknown or mutable field, including inside Nullable, fails at declaration | [Accepted](evidence/K05.1a.md) |
| K05.1b | K05.1a | Written and runtime types | A typed pair of integers round-trips with the exact declared type in both checkers | Wrong element, arity, wider type, bool as integer at runtime and bad default | Reopened, G4 only, [D-073](DEFECTS.md); before: [accepted](evidence/K05.1b.md) |
| K05.1c | K05.1b | Consumer conformance kit and installed-package proof | Build a separate provider after freezing the wheel. Validate native, contributed and data-defined uses identically | Duplicate code, unapproved provider, unknown data kind and leakage across two assemblies | Reopened, G4 only, [D-073](DEFECTS.md); before: [accepted](evidence/K05.1c.md) |
| K06a | K05.1c | Immutable DocType descriptor | Resolve a stable qualified key and revision to the exact Record and schema with no I/O | Bad key, non-record, zero revision or mismatched schema | Reopened, G4 only, [D-073](DEFECTS.md); before: [accepted](evidence/K06a.md) |
| K06b | K06a | Typed identity and immutable snapshot | Two records with equal values may have different IDs. The same ID may have successive versions | Wrong target type in a typed call, malformed ID, client-supplied tenant or version as a record field | Reopened, G4 only, [D-073](DEFECTS.md); before: [accepted](evidence/K06b.md) |
| K06c | K06b | Single description of fields and constraints | Describe required, nullable, defaults, field sources, identity and protected metadata from one schema | A descriptor cannot silently change existing metadata or field type | [Accepted](evidence/K06c.md) |
| K07a | K06c | Typed symbolic reference and cardinality | Declare self-reference and optional and required links without resolving imports | Wrong reference type, unsupported rule or nullable required target | Reopened, G4 only, [D-073](DEFECTS.md); before: [accepted](evidence/K07a.md) |
| K07b | K07a | Ownership, sequence and hierarchy declarations | Describe ordered child rows and an acyclic parent relation. Allow an ordinary reciprocal link | Two owning parents, ambiguous order, invalid inverse and cyclic ownership definitions | Review, `work/k07b` |
| K08a | K06c | Immutable local registry | Resolve by key and record type. Iteration is stable regardless of input order | Duplicate owner, key or ambiguous class mapping, mutation after freeze and missing lookup | Reopened, G4 only, [D-073](DEFECTS.md); before: [accepted](evidence/K08a.md) |
| K08b | K08a, K07b | Two-pass reference resolution | Forward references resolve in either declaration order. Explicitly optional missing features stay inactive | Unknown required target, incompatible revision and dangling reverse path fail before publishing anything | Assigned, provisional, design accepted `ea29a00` ([DEC-010](../engineering/DECISIONS.md), DEC-020, DEC-021), `work/k08b`, [brief](evidence/K08b-brief.md) |
| K19a | K08b | Manifest, namespace and dependency compilation | Assemble empty, single and paired applications. Distinguish absent, installed and enabled | Missing required module, unsupported version and dependency cycle name all participants. Two modules can't share a migration namespace: it is the module's name, and a module is there once (DEC-021) | Open, design accepted `e0516c4` ([DEC-019](../engineering/DECISIONS.md)), `work/specs` |
| K19b | K19a | Source ownership and assembly isolation | Extend the same base differently in two assemblies without touching its original schema | Spoofed field source, duplicate binding, undeclared import, a link to a module that isn't among one's needs, whether that module is on, off or absent, and an extension leaking to a second composition | Open, design accepted `e0516c4` ([DEC-021](../engineering/DECISIONS.md)), `work/specs` |

## B · Authority and behaviour

| ID | After | Deliverable | Must succeed | Must refuse or contain | State |
|---|---|---|---|---|---|
| K11.0 | K05.1c | Separate access and tenant contract reviewed before implementation | Record trusted inputs, actor binding, bootstrap, maintenance scope, membership, own-record grants and revocation as a decision table. Independently walk T03 against it | A self-asserted principal, missing tenant or unapproved module right must have an explicit denial. Unresolved authority blocks K11a | [Accepted](evidence/K11.0.md) |
| K11a | K11.0, K06b | Verified actor port | Distinguish human and service identities and a trusted issuer in a synthetic verifier | Forged input, wrong issuer, inactive subject, missing evidence or expired authentication | Reopened, G4 only, [D-073](DEFECTS.md); before: [accepted](evidence/K11a.md) |
| K11b | K11a | Immutable execution context | Correlation, actor and limited delegation survive a nested call | Implicit administrator, changed subject or a delegated right wider than the original | Reopened, G4 only, [D-073](DEFECTS.md); before: [accepted](evidence/K11b.md) |
| K12a | K11b | Tenant membership and scope | One authorised actor can choose either of two memberships, with distinct bound contexts | Missing membership, revoked membership, user-supplied tenant override or ambient context bleed | Review, `work/k12a` |
| K13a | K12a, K19b | Capability request and grant compiler | Resolve effective permissions from declared requests intersected with approved grants | Unknown resource, missing decision, newly requested permission and self-grant give no authority | Open |
| K13b | K13a | Row scope, field projection and protected writes | Same owner, other owner and delegated actor receive exactly the approved projection | Hidden-field filter or sort, owner reassignment, mass assignment and missing ownership link | Open |
| K13c | K12c, K14d | Administration of access data on the common command path | An administrator adjusts roles, assignments and memberships. A super administrator also subjects, identities and approvals. A person adjusts their own delegations | Self-grant, and giving more than the editor held before, judged on the old and the new state. Removing the last active super administrator with an identity, also by two changes at once. Every general operation on access data, before it is looked up | Open |
| K15a | K06c | Lifecycle definition and pure transition evaluator | A declared start and valid edge produce a typed next state. Types may explicitly have no lifecycle | Unknown state, conflicting edges, absent start, blocked precondition and illegal move | Reopened, G4 only, [D-073](DEFECTS.md); before: [accepted](evidence/K15a.md) |
| K16a | K13b | Typed operation descriptors and dispatcher | One handler per operation with typed request, result and faults, including service callers | Duplicate operation, unknown effect, unauthorised caller and bad input fail before invoking the handler | Open |

## C · Prove the storage boundary

The proposed adapter package has a separate installation and test environment. **PG** cases require the dedicated test server. These are internal proofs until K14.

| ID | After | Deliverable | Must succeed | Must refuse or contain | State |
|---|---|---|---|---|---|
| K09a | K19b | Typed storage mapping and codec contracts | Encode and decode every K01 kind, null, source and one external kind with no precision or timezone loss | Unknown codec, unsupported schema revision or invalid stored value never silently coerces | Open |
| K10a | K12a | Transaction port and deterministic failure harness | One owner commits after the body, disposes resources and discards staged work on refusal | Nested commit, use after exit and exception escaping without rollback | Open, design accepted `33e4a39`, wording `61c74ee`, `work/specs` |
| K09b | K09a, K12a | PG adapter, schema generation and migration runner | Install, select modules and migrate empty and composed databases without web. A second run is a no-op | Missing lineage, incompatible revision and undeclared table fail before serving requests | Open |
| K12b | K09b, K10a | PG restricted role and tenant policies | Two tenants use identical local IDs. Each sees only its rows under a reused connection | No context, cross-tenant read, write, link, aggregate or stale pool binding | Open |
| K12c | K12b, K10b, K13a | PG storage of access data and its reader | Keep tenants with their active status, subjects, identities, memberships, roles, assignments, approvals and delegations. Find a subject's memberships before a tenant is bound. Read rights anew after the lock is held, and hold it until commit or rollback | Stale or unavailable access data, waiting or holding without a limit, giving an issuer and outside ID to a second subject, also after withdrawal, a withdrawal kept waiting by later commands, a lock raised on the way and access data reached by another road | Open |
| K12d | K12c, K17b, K09d | Maintenance program for access: first administrator, recovery and confirmation after a restore | One audited super administrator, once per installation. After a verified lockout, an authorised maintenance operator under a separate role names a person, with a reason. Operator, person, reason and change are recorded in one commit. The bootstrap mark survives a restore. An older backup opens after its access data are confirmed | A second bootstrap, also after a restore, recovery without a record, a call from the application and access that can't be shown to be still valid | Open |
| K10b | K12b | Real atomic unit of work | Two writes commit together, or neither survives a forced failure in either position | A refused child, exception, aborted transaction or lost session leaves no partial change | Open |
| K09c | K10b | Internal PG repository and version checks | Load, save, update and remove a scoped snapshot. Find the one whose [ordered field](../capability-plan/CONTRACT.md#for-the-coordinator) is greatest up to a typed value, or least above it, or learn that there is none. A fresh session reads the same typed data | Stale write, duplicate key, a tie, wrong tenant and corrupted payload produce explicit failures | Open |
| K10c | K09c | Concurrent access, lock order and retry classification | With a barrier and two sessions exactly one same-version writer wins. Opposite input order acquires the same locks | No lost update, partial retry, unbounded wait or retry of a permanent refusal | Open |
| K07c | K10c, K07b | PG integrity and graph operations | Link, unlink, reorder and move a subtree transactionally. Only declared owned rows follow a permitted delete | Orphan, cross-tenant target, deletion of referenced data, cycle and competing parent changes | Open |
| K09d | K07c | PG upgrade, backup and restore of records and links | Prior fixture revision with synthetic rows upgrades, restores cleanly and permits another internal write. K19d repeats T07 on all stores | Invalid backfill, partial migration or incompatible backup cannot silently start an application | Open |

## D · One transaction for all effects

| ID | After | Deliverable | Must succeed | Must refuse or contain | State |
|---|---|---|---|---|---|
| K17a | K11b, K06b, K12a | Audit entry and redaction contract | Persistable actor attribution, target, revision, operation, correlation and safe changed fields survive actor removal | Missing attribution, raw secrets or unapproved field contents in history, exceptions or logs | Assigned, design accepted `9a810fe`, corrected for [D-077](DEFECTS.md), `work/k17a`; its code uses K12a and starts when that is accepted |
| K18a | K19b | Owned event types and typed envelope | A producer declares a name, schema version, stable event ID, correlation and payload | Undeclared producer, duplicate owner, invalid or incompatible payload | Open |
| K16b | K16a, K10c, K12c | Command transaction coordinator, still internal | Authorise before invocation, recheck after lock, let the handler load and find, and execute one effect in one unit of work | Revocation between check and lock, undeclared write, failed handler or second commit rolls back | Open |
| K16c | K16b | Durable replay and concurrency | Simultaneous identical requests produce one effect and the same authorised result, including after reconnect | Reused key with changed request, stale version and replay after revocation | Open |
| K17b | K17a, K16c | PG append-only audit writer and protected reader | Exactly one committed change entry per fixture mutation, readable only by an approved auditor | Audit insert failure rolls back the change. No runtime edit, delete or cross-tenant history | Open |
| K18b | K18a, K16c | PG durable outbox | Successful command leaves pending event rows even with no worker. A second session sees them only after commit | Fault after staging, failed insert or retry cannot leave an orphan or duplicate | Open |
| K18c | K18b | At-least-once publication and durable acknowledgement | Publish to a recording sink, crash before acknowledgement and retry with the same event ID. A valid acknowledgement survives restart | Wrong or expired claimant cannot acknowledge. An unavailable sink never discards committed events | Open |
| K16d | K17b, K18b | Mandatory effect wiring | Trace one synthetic write through the entire transaction and fail it at each boundary. The host's choice of entry, gate and place gate (K11a, K11b, K12a) is bound here | Any missing mandatory binding, one of these three included, prevents activation. A transaction failure leaves all four stores unchanged | Open |

## E · Deliver record operations

| ID | After | Deliverable | Must succeed | Must refuse or contain | State |
|---|---|---|---|---|---|
| K14a | K16d, K07c | Authorised get, list and count | Exact visible IDs, projection and stable cursor using a typed, bounded query | Foreign record is indistinguishable from absent. Hidden columns, fabricated cursor scope and forbidden filters yield no leak | Open |
| K14b | K14a, K15a | Create | Authorised input produces a new ID, initial version, the declared start state where applicable, validated defaults, audit and declared events | Client-selected state, missing required field, foreign link, impersonated owner, duplicate key and unexpected extension field | Open |
| K14c | K14b | Partial update and replacement | Omission preserves on patch, explicit null clears nullable data, replacement validates a whole record. Original snapshot stays unchanged | Clearing a mandatory field, stale version, protected state or unapproved contributed field | Open |
| K14d | K14c | Delete | Remove an allowed unreferenced record through its declared policy. Preserve history and replay response | Restrict an inbound reference, stale delete, disallowed status or undeclared cascade | Open |
| K15b | K15a, K14c | Authorised transition command | Valid edge changes state and version once. Separate correction links original action and reason | Direct status edit, skipped guard, replay with changed reason or racing conflicting transitions | Open |
| K07d | K14d, K15b | Public relationship operations | Authorised link, unlink, move and reorder use the same command engine and return fresh aggregate versions | A caller missing rights at either endpoint cannot link, infer a target, reparent or partially delete | Open |

## F · Prove an independently composed Kernel

| ID | After | Deliverable | Must succeed | Must refuse or contain | State |
|---|---|---|---|---|---|
| K19c | K07d, K09d, K18c, K12d, K13c | Enable and disable through an authorised operation using a Kernel-owned activation DocType | Disabled module disappears from operations. Stored rows and pending work survive restart and re-enable. Audit each change | Unmet dependants, concurrent request after disable, stale grant, failed switch and invalid binding cannot expose a partial graph | Open |
| K19d | K19c | Empty and independently composed installations | Run the [system proof](TESTS.md) on frozen wheels. Add a capability without Kernel edits. Upgrade and restore records, links, replay results, audit and pending events together | Any business dependency, unrelated policy interference, web dependency or missing owner fails qualification | Open |
| K19e | K19d | Reproducible qualification dossier | Independent reviewer repeats the whole-system proof at the exact candidate and reconciles every requirement with evidence | Stale evidence, skipped tests, mutable artifacts, unresolved in-scope findings or an untested upgrade block qualification | Open |

## Interpreting completion

A declaration can be accepted before execution exists. K07 closes at K07d, K09 at K09d and K19 at K19e. Every other unit closes when every one of its rows is accepted. A passing internal component does not authorise rollout. Count an item once even when multiple tests or consumers exercise it. Product migration, live deployment and external publishing require separate decisions.
