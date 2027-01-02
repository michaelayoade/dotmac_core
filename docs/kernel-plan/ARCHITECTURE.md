# Kernel architecture and invariants

## The boundary

A Kernel release should still be useful if every existing business product disappears. It must validate and enforce a declaration without knowing the business that wrote it. A package that supplies a policy may never grant itself access simply by being installed.

| Location | Owns | Prohibited dependency or decision |
|---|---|---|
| `dotmac_core`, existing pure wheel | Values, schema, records, DocTypes, symbolic links, registries, policy evaluation, commands, transaction interfaces, audit and event contracts | DB drivers, ORM models, framework requests, network I/O, business names or tables |
| Proposed `dotmac_core_postgres`, a separate distribution | PostgreSQL adapter, SQLAlchemy mappings, Alembic environment, migrations and database conformance tests | Web assembly, product imports, worker, a second permission or validation engine |
| Independent module wheel | Its types, field kinds, relations, constraints, grants requested, actions, state graph, effects and migration lineage | Editing the Kernel, importing another module's internals, granting its own requests, committing shared transactions |
| Assembly supplied by host | Select installed versions, bind approved providers and grants, supply configuration, construct the immutable graph | Reimplementing operation logic, registering arbitrary Python from data |
| Future adapters | Authenticate at the boundary, parse transport input, call the same operation, present its typed result | Direct writes or independent business checks |

Keep SQLAlchemy, PostgreSQL and Alembic for the running system. A sibling distribution preserves the existing zero-dependency wheel and install checks. Keep adapter source outside the pure wheel's `src` and give it equivalent gates. Start with one database implementation. No second database abstraction project is needed.

### Direction of dependencies

```text
host assembly ───► independently installed modules ───► public Kernel contracts
       │
       ├─────────► PostgreSQL adapter ────────────────► public Kernel contracts
       └─────────► compiled application
                         │
        authenticated context + operation
                         │
            authorisation and validation
                         │
           one transaction per command
              ├── records and links
              ├── replay result and audit
              └── durable events
```

Arrows describe imports at the top and execution below the compiled application. The pure package never imports the adapter or customer modules. A factory in the host binds the ports once. Hold the resulting registries on this application. Two different compositions must coexist in one interpreter, including during tests and upgrades.

## Objects and ownership

Names below describe contracts, not prescribed Python signatures. Every task specifies its final public types and fault variants before coding.

| Contract | Invariant |
|---|---|
| `FieldType[T, F]` / `Declared[T]` | Value and error families stay typed. One validation rule for defaults, supplied and contributed values. `Nullable` permits null. Only a default permits omission. |
| `Schema` / `Record` | Keep K04/K05. Records contain validated values. Input presence is per operation. An update patch distinguishes absent, explicitly null and set. Reading a row must never silently reapply a later default to an old value. |
| `DocType[R]` | Immutable owner-qualified key, schema revision and exact record class. A declaration references the accepted schema. It carries no session, transport or tenant data. Rename a Python class without changing persisted identity. |
| `Ref[R]` / `Relation` | Typed stable record ID, target DocType key and declared cardinality. Metadata is resolved after all definitions load. Ordinary references restrict deletion. Owned rows belong to exactly one parent, preserve order and follow the parent's transaction. Hierarchy acyclicity applies only to declared hierarchies. |
| `Snapshot[R]` | Server-owned tenant, identity, version, resolved schema revision and immutable record. Clients cannot self-assign metadata. An update returns a new snapshot. |
| `Module` / `Assembly` | Name, version, needs, what it brings and adds, and whether it stores. Its name is its migration namespace. Refuse one module twice and an unmet need before the application is there. Added names stand under their source, so strangers don't collide. An optional reference can be null. |
| `Context` / `Decision` | Verified principal (human or service), tenant membership, correlation ID, effective rights and policy revision. One authorisation owner. Unknown policy, action, resource, field or missing context denies access. |
| `Operation[I, O]` | One typed request, result and fault family. Separate query and command paths. The operation declares allowed effects, required access, target and version preconditions. Callers never choose which checks to skip. |
| `UnitOfWork` | One database transaction for the complete write. Core coordinates. Adapter supplies commit, rollback, safe binding and locking. Child operations cannot commit. |
| `AuditEntry` / `Event` | Audit explains who changed what. Events carry a versioned, minimal payload for others. Separate records, one commit. No transport is required. |

Dynamic definitions enter through one checked conversion from data. Resolve allowed field codes without importing paths from input. Newly stored kinds need an explicit typed storage codec from an installed provider. Without it, reject the persistent composition before serving requests. Keep a transient schema usable without a database.

## Execution rules

**Reads.** Verify the principal, active module and tenant. Authorise the operation and calculate a row scope and field projection. Apply scope before filtering, counting, sorting or pagination. Require access to referenced fields even when used only to sort or filter. A concealed identifier and a missing one give the same public response. A projection with hidden fields has its own type. It cannot be passed off as a complete record.

**Writes.** Establish context and check operation access before exposing record details. Start one scoped transaction. Recheck membership, grants, active configuration and record access against authoritative state. Resolve the request key, lock affected rows in a stable order and check expected versions. For a matching completed request, reauthorise before returning the stored result, without re-running a stale transition. For a new request, merge permitted changes, validate once through K04/K05 and enforce links and transitions. Persist the change, audit, event intents and replay outcome together. Return success only after commit. Roll back on every refusal or unexpected failure. A failed commit with uncertain outcome is resolved by retrying the same key.

**Replay.** Scope keys by tenant, principal, operation and caller-supplied request ID. Bind them to a canonical typed request, including target, expected version and presence flags. Same key with a different request is a conflict. A different key acting on a stale version is a stale-write fault. No replay may reveal data after revocation. Version checks and idempotency solve different problems.

**Lifecycle.** An action changes state only through its declared transition. Direct edits to status, owner, tenant, version and other protected attributes are refused even through generic changes. Corrections are distinct authorised actions with reasons and references to earlier operations. They cannot disable mandatory tenant, permission, validation or audit checks. No named reversal, payment or approval exceptions in generic engines.

**Deletion and history.** Start with explicit restrict-on-reference. Deleting an aggregate removes owned rows atomically when the declared rule allows it. Preserve audit independently. Archive, restore and legal retention policy are additional declarations where needed. Deactivation alone never destroys stored data or changes migration history.

## Tenant and access contract

[TRUST.md](../TRUST.md) governs data, declarations and accidental changes. It explicitly reserves tenant and rights decisions. Before K11 implementation, publish and review a separate access contract covering the following proposed guarantees.

- Authentication is supplied by a trusted binding. The Kernel establishes the effective actor using verified evidence. An input dictionary, a tenant header or a freely constructed ID is insufficient. Handle delegated service calls explicitly.
- Use an approved set of rights bounded by the module request and the host grant. Check own-record scope against an approved ownership link using authoritative values. Refuse attempts to assign ownership via a patch. A changed declaration cannot widen effective access without approval.
- Include tenant identity in every tenant-owned key, unique constraint and foreign key. Apply PostgreSQL row-level security with a transaction-local tenant, a restricted runtime role and separation from maintenance privileges. Verify policies under the runtime role and after connection reuse. The app must fail closed with no tenant binding.
- Preserve a consistent public refusal without leaking protected names, field values or row existence. Keep operational diagnostics private. Record refused attempts separately where required. Never present a failed operation as a committed change.
- Module code is trusted installed code subject to review. Loading arbitrary Python is outside the custom-field contract. Do not promise sandboxing of in-process Python.

## Change boundaries

K06–K08 describe capabilities, K19 assembles them. K09–K10 have no public write entry point. K14 owns public CRUD semantics and delegates mutations to K16, which owns execution. K17 and K18 join that execution. K15 owns transition rules, K07 owns link rules. Do not introduce a general plugin bus, a second record implementation or a product-specific compatibility shim.

A fresh installation contains only necessary platform metadata plus the selected modules' storage. Keep the old Starter migration history untouched. Any existing-app conversion needs its own plan. New business modules and future interfaces are outside this programme.
