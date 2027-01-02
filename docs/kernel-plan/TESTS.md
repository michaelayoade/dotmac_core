# Executable test specifications

These are scenarios for the implementation agents to turn into tests with their assigned rows. They have **not** run against future code. The [work queue](WORK.md) gives each row its minimum positive and negative assertions. Use the same examples across typed contracts, runtime validation and persistence, adding only the assertions that a new boundary owns.

## Build a small independent fixture

All fixture names and policies belong in test packages. No conditional in production code may depend on them.

| Input | Definition |
|---|---|
| `sample` module v1 | `sample.node` has required text `name` of length 1–20, `note` nullable with no default, `active` default true, optional `parent` default null and server-managed state. `sample.item` has an owning node, an ordinal and an exact decimal value with two fractional digits. `sample.tag` has an ordinary optional reference to a node. |
| Sample behaviour | New → Ready by `ready` with a nonempty item list. A separate `correct` action returns Ready → New, requires a reason and references the prior action. A Ready node cannot be deleted. Names and action codes stay in the fixture. |
| `measure` module | Requires `sample`. Contributes `measure.point` using an independently packaged field. Requests one additional action. It has a migration namespace distinct from sample. |
| `separate` module | Independent type with a setting that can refuse its own action. It cannot alter sample's command, list or bulk eligibility. |
| Data contribution | `custom.shade`, a nullable text field up to 8 characters with null default. Reject a data declaration claiming the source `measure`. Test the same local field name under two permitted sources. |
| Tenants and actors | Tenants A and B use the same local ID 7. A owns node 7 and node 8 through different actors. Owner can read and edit only their node. Reader sees names only. Auditor can read permitted history. Service can run a single declared action. Outsider has no membership. |
| Persistence | Volume fixture contains the eight field kinds, Unicode, exact decimal boundaries, declared enum identities, UTC instants, nulls, defaults and ordered children. Use deterministic IDs, an injected clock and synthetic data. |

Keep a minimal fixture per row. For example, use one record for K06 and add links only for K07. The full application is assembled in K19. Match the platform's established audit actor vocabulary when selecting the typed actor kinds.

## Mandatory scenarios

### T01 · Schema and record parity — K05.1, K06, K09

Use the same four combinations for every field provider. Compare constructor, `record_from` and resolved schema outcomes. At the storage boundary check persisted value and schema revision. Preserve the original presence information wherever the contract promises it.

| Declaration | Omitted | Explicit null | Valid value | Invalid value |
|---|---|---|---|---|
| Plain | IsMissing | IsNull | given | typed fault |
| Nullable | IsMissing | given null | given | typed fault |
| Default | default, given false | IsNull | given even if equal to default | typed fault |
| Nullable with default | default, given false | given null | given | typed fault |

For an update, omit `note` to keep it, supply null to clear it, and send a wrong type to reject the whole patch. A complete replacement omitting `note` fails. A supplied default is distinguishable from omission in the command. Test unknown names, simultaneous faults in deterministic order and input mutation after acceptance. Test bad defaults when defining the schema.

### T02 · Installation and ownership — K08, K19

| Composition | Expected result |
|---|---|
| Empty | Starts with only platform metadata. No business table, registration or web dependency. |
| Sample only | Works alone. An input for `measure.point` is refused as unknown. |
| Measure only | Required dependency missing. No partly activated module. |
| Sample + measure, in either input order | Same resolved graph, type keys and schema order under the declared ordering rule; from K13a on the same rights. |
| Two applications simultaneously | A contribution, right, disabled switch or pending event in one cannot modify the other. |
| Sample + separate | Refusing the separate action leaves sample's read, update and list results identical. Run the same scenario for a multi-record action if implemented. |
| One module twice, one source that adds twice to one DocType, bad version, dependency cycle; from K16a on a missing handler | Name all that have a part and fail before serving operations. Existing active graph stays usable. |
| The same field name from `measure` and from `custom`, and a later own field of that name | Right: each stands under its source, `measure.shade`, `custom.shade` and `shade`. Nobody is refused for a stranger's choice. |
| Migration namespaces | Each is the name of its module, so two modules can't share one. Two modules of one name are one module twice: refused. |
| Disable measure, restart, enable again | Fields and operations become inaccessible while disabled. Re-enabling restores stored values. Declared pending work is retained safely. |
| Disable sample while measure depends on it | Refused with the dependency identified. No partial state change. |

### T03 · Authority — K11–K14, K16–K19

Run each entry point against allowed actor, same tenant wrong owner, tenant B actor with a matching local ID, revoked actor, service with limited grant and missing context. Reuse this matrix for get, list, count, create, replace, patch, delete, link, unlink, transition, history, replay and module switching. Grant exactly the action under test to the positive actor.

- Assert visible field values and row IDs, count, sort and next cursor. No hidden row can affect an observable count. Paged traversal over a stable dataset has neither duplicates nor gaps. Reuse a cursor under a different tenant or filter and expect refusal.
- Put tenant, owner, version, state or protected extension values into a submitted record. Expect a typed refusal and zero writes. Test approved actor changes through a dedicated operation only.
- Repeat storage tests under a restricted PostgreSQL role. Use two sessions and deliberately reuse one connection for A, then no tenant, then B. Repeat after rollback. No session inherits the previous scope. Cross-tenant references fail at the database as well as at the operation boundary.
- Revoke a grant after the preliminary authorisation and before execution. The locked operation sees the revocation. Anonymous denials and concealed identifiers disclose no record contents or existence.

### T04 · Atomicity and replay — K09, K10, K14–K18

Use a fixture command that changes one node, writes one audit entry, completes one replay record and emits one event. Measure committed state from a fresh connection. Compare full business snapshots and counts, not only response codes.

| Case | Row version delta | Audit delta | Completed keys delta | Outbox delta |
|---|---:|---:|---:|---:|
| Success | 1 | 1 | 1 | 1 |
| Same authorised request again, including after restart | 0 | 0 | 0 | 0 |
| Same key with changed target, body, presence or expected version | 0 | 0 | 0 | 0 |
| Revoked replay, stale version, validation, permission or transition refusal | 0 | 0 | 0 | 0 |
| Failure at each write boundary before commit | 0 | 0 | 0 | 0 |
| Two simultaneous identical requests, combined result | 1 | 1 | 1 | 1 |
| Two valid requests with distinct keys at the same expected version, combined result | 1 | 1 | 1 | 1 |

Inject failures after the record write, after child writes, before and after the audit and event inserts, during replay completion and immediately before commit. Check committed audit separately from any denied-attempt telemetry. Simulate a lost response after a successful commit. Retry must recover the prior result and the same identifiers.

The concurrent cases use barriers, independent sessions, a bounded wait and a deterministic release. Never use timing sleeps as proof. Check both callers' results and the database. A serialization retry reruns the complete unit of work under current authorisation. No external I/O may occur before commit.

### T05 · Links and workflow — K07, K14, K15

Create root → child → grandchild. Refuse a move of root below grandchild. Race two opposing moves and prove the final graph remains acyclic. Load ordered children after insert, reorder and restart. Roll back a reorder midway and compare the original order and versions. A tag referencing a node restricts deletion. Remove the tag link and verify only the node's owned rows follow an allowed delete.

Try `ready` without children, with the wrong actor, through a status patch, with stale version, then once with a valid child and right. Only the last succeeds. Correct it with the prior action and a reason. Attempt to correct an unrelated action and verify no change. Check the source, target and aggregate versions under concurrent edits.

### T06 · Durable publication — K18

Before commit, the publisher's independent session sees nothing. With no publisher, committed events remain pending across restart. Claim one, send to a recording sink, fail before acknowledgement and retry after lease expiry. Delivery may occur twice. Both attempts carry the same event ID. An idempotent test consumer applies one effect. A stale acknowledgement cannot dismiss a newer lease. Fail a sink, bound retries and preserve the event for inspection or controlled retry.

### T07 · Upgrade and recovery — K09, K19

Run only on the dedicated test server using disposable, namespaced databases. Build a real v1 fixture, then a v2 fixture adding a required field with an explicit backfill. Refuse a missing or invalid backfill. At K09d compare fresh v2 with equivalent seeded data, upgraded v1 and restored v2 by schema, tenant row counts, typed values, child order and versions. At K19d repeat with rights, replay outcomes, audit and pending events. A replay of the saved request after restore must leave all counts unchanged. Ensure a migration applied twice is harmless. Simulate interruption, recover using the documented path, then run another authorised write. Do not edit an already released migration.

## K19d and K19e · Whole-system proof

The independent reviewer repeats this sequence against pinned, built distributions on an empty environment. Preserve the manifest, versions, commands, outputs, artifact digests and expected-versus-actual results.

1. Install the pure wheel alone and import every declared module. Add the PostgreSQL adapter and migration tools. Keep web libraries, templates from web packages, CLI adapters and worker packages absent throughout.
2. Start empty, inspect table ownership, then compose sample and migrate. Prove that a missing runtime dependency prevents activation. Confirm no framework is imported even while upgrading or restoring.
3. Create, read, list, update, link, transition, correct and delete through the public API in process. Execute T03–T06 using both an allowed and a refused path.
4. Freeze the Kernel artifacts. An independent builder adds measure and separate using public contracts only. Run T01 and T02. Confirm the Kernel digests have not changed.
5. Disable, restart, re-enable, upgrade, back up and restore. Run T07 and repeat the protected operation and a replay. No data or authority crosses a tenant or assembly boundary.
6. Verify a Kernel-owned operation, such as an approved module activation change, uses the same command, permission, audit and transaction path. Use the DocType path for an ordinary platform record. Document which internal coordination tables must remain inaccessible via CRUD and why.
7. Trace every exposed operation to exactly one owner. When an interface is added later, run the same case IDs and compare value, refusal, state, history and event outcomes. A future interface cannot be marked verified today.

A synthetic application proves the extension mechanism. It does not certify the correctness of a future business module or authorise its deployment.

## Requirement index for the reviewer

Attach the exact result for each line to K19e. These are the thirteen foundation requirements plus the two proposed checks for a fresh Kernel. An unimplemented interface has no parity evidence. Record its scope as deferred and require the relevant proofs when it ships.

| # | Requirement | Evidence and a control that must fail |
|---|---|---|
| 1 | Headless independence | Run the full sequence without web, worker or CLI packages. Reject startup that calls one implicitly. |
| 2 | Physical separation | Inspect built wheel contents and import closure. A planted web import, even inside a function, must fail G4. |
| 3 | Database lifecycle without web | K09b, K09d, T07. A migration that loads the web assembly must fail. |
| 4 | Typed contracts | F03, F06 and exact consumer diagnostics on both checkers. A wrong return or widened type must fail. |
| 5 | Strict internals | Run G2 and G4 on every delivered package. Inject an untyped path and weakened configuration. Each must fail independently. |
| 6 | Typed DocTypes | K06, K14, K15 and K16. Refuse a wrong record type, untyped action argument and undeclared field. |
| 7 | Thin interfaces | Inspect each available caller. A direct persistence write outside its owner or duplicated permission decision must fail review. |
| 8 | One owner per operation | K16a and K16d. Compare the public operation inventory to actual handlers. Fail on zero, duplicate or bypassed owners. |
| 9 | Module independence | K19a–d and T02. Install each fixture with only declared dependencies and remove each required binding in turn. |
| 10 | Equivalent outcomes | Compare existing typed and data paths in T01 and replay T03–T06 through each shipped caller. Fail on a changed refusal, write or side effect. |
| 11 | Checks resist weakening | G4. Remove a required fixture or gate, lower a threshold and insert a suppression in disposable copies. Require explicit detection. |
| 12 | Kernel uses its own framework | K19c and whole-system step 6. Fail if a platform operation bypasses its DocType or shared command path. |
| 13 | Business-domain independence | T02 plus a manual review of policies in general engines. Reject a module-name branch, implicit money rule or unrelated switch affecting sample. |
| 14 | Clean installation | Compare the empty database catalogue with the platform ownership inventory. An unexplained domain table fails. |
| 15 | Independent extensibility | F11 and K19d. Rebuild only the outside module and assembly. Any required change to frozen Kernel artifacts fails. |
