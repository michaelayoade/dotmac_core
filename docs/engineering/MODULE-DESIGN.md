# Designing reusable modules and thin adapters

[Master roadmap](../../ROADMAP.md#module-design-and-thin-adapters) · [Production lifecycle](../product-line/LIFECYCLE.md) · [Kernel architecture](../kernel-plan/ARCHITECTURE.md) · [Capability handoffs](../capability-plan/README.md) · [Product line architecture](../product-line/README.md)

Use Software Product Line Engineering (SPLE) to decide which qualified assets and supported variations form an application. Use Ports and Adapters (Hexagonal Architecture) to protect each capability's operations from delivery and infrastructure details. These are design methods, not an ISO conformity claim. The existing Kernel, domain and capability contracts remain authoritative.

## Define the contract before the adapter

For each module assignment, record these in the existing contract or brief:

| Contract item | Required decision |
|---|---|
| Capability and ownership | Name the outcome, fact owner and sole authoritative writer. State exclusions. |
| Typed entry points | Define commands and queries, input presence, outputs and precise refusal/fault types. Own the canonical input and result schema in the capability; an adapter cannot publish a competing meaning. |
| Client and wire compatibility | For each shipped web/API/mobile caller, define versioned serialized requests and responses, supported client/server combinations and deprecation rules. Treat client-supplied identity, tenant, permissions, policy and calculated outcomes as untrusted; the server verifies context and enforces authority. Require compatibility cases for each supported pair. Scope offline queues, synchronization, conflicts, replay and local-data protection separately before claiming offline support. |
| Rules | Separate compulsory invariants from authorised customer policy/settings, including scope and effective version. |
| Context and effects | Name trusted context, required access, lifecycle and relationship guarantees, allowed writes, transaction boundary, retry and failure behaviour. |
| Dependencies | Name consumed public Kernel and domain contracts, supported versions, required providers and missing-provider behaviour. |
| Optional integrations | Identify the external effect, owned port, adapter binding and behaviour when the integration is absent. Apply the library decision gates before adoption. |

Specify only guarantees within the assigned stage and accepted dependencies. Missing authority or an unresolved prerequisite blocks the affected claim, not unrelated work.

## Ownership and dependency direction

```text
Web / API / mobile / CLI / worker / import adapter
                    |
                    v
        capability's public operations
          |                      |
          v                      v
 public Kernel and        capability-owned ports
 domain contracts                ^
                                 |
                    optional effect adapters

Host composition root selects versions, technical configuration, provider bindings and grants. Authorised customer administrators own and activate live business policy through module operations.
```

Arrows describe imports and dependencies. The capability calls the supplied port at runtime; the concrete adapter depends on that port's contract. The pure domain code and Kernel import no delivery adapter or vendor library. A capability consumes other modules through public contracts and never their internals.

| Owner | Responsibility |
|---|---|
| Domain operation | Evaluate business rules from explicit typed values and policy. Keep transport, storage and identity acquisition outside it. |
| Capability/application operation | Own the use case and coordinate its domain rules and effects through accepted public contracts. Request Kernel enforcement of authority, lifecycle, relationships and transactions; do not build a second enforcement engine. |
| Incoming adapter | Parse transport input, obtain verified context through the approved identity boundary, invoke the declared operation and map its typed result to the caller. Keep business decisions and writes out of handlers. |
| Effect adapter | Implement only the declared effect. A database adapter writes declared changes and durable intent/outbox entries within the operation’s transaction. A remote provider adapter delivers only after commit through the declared worker/publication contract. Translate vendor values and errors into the declared contract, preserving error, retry and recovery semantics. |
| Host composition root | Select modules and versions; supply technical configuration, provider bindings and grants; validate required bindings before use. It does not choose or activate live business policy, which authorised customer administrators manage through module operations. Hold resources per assembly. Add no alternate business writer. |

An incoming/delivery adapter can contain substantial transport parsing, authentication plumbing or presentation code. Its thinness is judged by the absence of business decisions and direct writes, not a line-count limit. Distinguish database writes from remote provider I/O: no external provider I/O occurs before commit. Transactional code stores durable intent/outbox entries; a post-commit worker/provider adapter delivers at least once with stable event/idempotency identity, bounded retry and reconciliation for uncertain outcomes, as the declared operation/publication contract requires. Preserve pending intent for inspection or controlled retry and reject stale acknowledgements under [T04/T06](../kernel-plan/TESTS.md); a remote effect cannot be rolled back by rolling back the database. Keep business logic in the module that owns it. Introduce a port for a genuine external or replaceable effect, not for every function or pure calculation. Reuse existing Kernel ports rather than inventing another database or permission abstraction.

Third-party packages stay in separately installable optional integrations. An application that does not select the integration must not install its dependency. Keep public capability names, types, faults and persisted contracts Dotmac-owned; translate vendor details at the adapter. Each adopted library needs the exact resolved versions, checked licences and a named update owner under the current library decisions. Core 0.1 retains its existing dependency-free release boundary.

## Acceptance evidence

At dispatch, link applicable rows below to existing acceptance claims and case IDs. At handoff, give the exact artifacts, configuration, commands, results and independent verdict. Apply the existing Kernel/domain and P4/P5 stage gates and the [production lifecycle contract](../product-line/LIFECYCLE.md); this checklist creates no implementation assignment or waiver.

| Boundary | Acceptance evidence and discriminating case |
|---|---|
| Headless contract | An independently installed consumer uses only public contracts and performs the supported operation without delivery frameworks. Use the actual published caller shape, including adapter construction/binding; tests that call only the implementation's preferred shape are insufficient. |
| Capability behaviour | Typed valid and invalid inputs, authorised and denied actions, lifecycle/relationship refusals and relevant effect failures have the specified outcomes. A refusal leaves no forbidden or partial effect. Exercise customer policy variation without changing Kernel/domain code. |
| Incoming adapter | For each shipped entry point, show faithful input/context mapping, the same operation decision and effects, preserved faults and safe output mapping. A malformed request never bypasses the operation or becomes success. For mobile/API, verify every supported client/server version pair and deprecation behavior. For mobile, prove distribution/update, retirement, lost-device response and local-data protections. Offline synchronization is tested only when explicitly in scope. Do not duplicate the capability's entire rule suite in every adapter. |
| Effect adapter | Exercise the public port with the selected real provider where its contract requires it. Prove database changes and durable intent roll back together, and no remote provider I/O happens before commit. Exercise post-commit duplicate delivery with stable event/idempotency identity, bounded retry, stale acknowledgements and uncertain-outcome reconciliation under the declared contract. A fake proves orchestration only, not database or provider behaviour. Use the dedicated server for PostgreSQL evidence. |
| Assembly and composition | Install the same module in two isolated assemblies with different approved settings and an optional integration absent/present. Prove missing required providers fail before use and one assembly's state/configuration cannot alter the other. Use supported product-line configurations and interaction/journey checks. |
| Architecture and packaging | Check import direction and installed dependency closure. Pure components load without delivery/vendor packages, optional integrations are absent from the smallest assembly, and public contracts expose no vendor classes. Prove the architecture check notices an intentional forbidden dependency. |
| Evidence reuse | Reuse qualified behaviour evidence only when the contract, artifacts, dependency lock, configuration, interpreters and case set match. Test changed mappings, bindings and assumptions; preserve mandatory integrated qualification. Reopen only affected claims when a boundary changes. |

A reviewer rejects duplicated rules, a second writer, hidden context, a required optional package, or a public contract that leaks the provider. Record concrete findings against the owning contract, CP03–CP10 and current decisions. The technical review and separate master-plan conformity check retain their existing roles. A checklist alone does not reopen accepted work.

## Source guidance

The roadmap's [SPLE reference architecture](../product-line/README.md) governs common assets, variability and reproducible product derivation. Alistair Cockburn's [Ports and Adapters](https://alistair.cockburn.us/hexagonal-architecture) describes keeping application operations independent of external actors and technologies. These sources guide the architecture; Dotmac's recorded contracts and mandatory acceptance gates determine implementation claims.
