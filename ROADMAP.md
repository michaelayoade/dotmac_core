# Dotmac master roadmap

**31 December 2026 · Start here for programme decisions.** The goal is to assemble a working application from independently qualified parts. A new capability must be able to use the public Kernel and domain contracts without changing either foundation. A second assembly must be able to use that same capability with different approved settings without affecting the first.

**Current direction.** Continue P1–P3 in parallel. P4 is a design proposal. P5 is deferred. Existing assignments and dedicated test arrangements remain in force. This document assigns no new work and authorises no publication, infrastructure changes, product migration or deployment.

[Kernel queue](docs/kernel-plan/WORK.md) · [Domain queue](docs/domain-plan/WORK.md#the-next-four) · [Domain coverage](docs/domain-plan/COVERAGE.md) · [Capability proof](docs/capability-plan/README.md) · [Defect register](docs/kernel-plan/DEFECTS.md)

## One destination, five programmes

| Programme | Owns | Evidence needed to move on |
|---|---|---|
| P1 · Standards and engineering | Source authority, permitted use, traceability, check integrity and independent review | Each claim has an applicable source or authorised choice, an owner, reproducible checks and review evidence. Continuous across all programmes. |
| P2 · Kernel | Generic typed records, relationships, access, transactions and composition | K19b proves assembly in memory. K19e qualifies the complete headless Kernel against independently built synthetic modules and PostgreSQL. |
| P3 · Domain libraries | Pure typed operations and their explicit policy options, independent of either Kernel | A separate qualification decision for each installed library, or a reviewed decision that no library is warranted. |
| P4 · Reusable capabilities | One module owns each business fact and operation. It combines policy, records, authority and effects. | The same installed module works in two isolated assemblies and survives denial, retry, failure, upgrade and restore. |
| P5 · Applications and interfaces | A selected journey, module selection, configuration, presentation and external delivery | The journey works headlessly first. Every shipped entry point preserves the operation's decisions and effects. Release and cutover require separate evidence. |

```text
P1 governs each decision and verification step
         ┌─ P2  Kernel + separate PostgreSQL adapter ─┐
         │                                            ├─ P4 capability ─ P5 assembly ─ optional callers
         └─ P3  independently installed libraries ────┘
```

P2 and P3 have no import or delivery dependency on each other. P4 consumes their public interfaces. P5 calls P4. A domain rule never moves into the Kernel just because several products need it. PostgreSQL, SQLAlchemy and Alembic belong in the adapter. Keep web frameworks out of installation, migrations, operation, upgrades and recovery.

## Product line engineering across P1–P5

Use the [product line reference architecture](docs/product-line/README.md) to turn qualified assets into repeatable assemblies. First describe the common outcome and the supported differences. Two applications can share a platform without belonging to one product family. This design runs alongside the existing queues. Kernel work never depends on a proposed product.

| When | Decision | Evidence |
|---|---|---|
| P1 and P3 | [Catalogue capabilities and features](docs/product-line/FEATURES.md). Give each business fact one owner and trace choices to approved contracts. | A shared outcome, a material variation, its scope and a counterexample. No old product supplies a business rule. |
| K19 design | [Model variability](docs/product-line/VARIABILITY.md). Decide what is mandatory, optional, alternative, required or excluded. | Explicit valid selections and rejection cases. Host tooling translates intent. K19 remains the authority for generic assembly. |
| P4 | [Plan production](docs/product-line/PRODUCTION.md) from versioned inputs. | An independent builder can resolve the same artifacts and reproduce the plan. Exercise each step only when its P4 prerequisites hold. |
| Before P5 | [Verify the family](docs/product-line/TESTS.md). Separate common evidence from configuration, interaction and journey tests. | Six proposed CAL-01 fixture configurations, deliberate refusals and isolation checks. Passing a fixture cannot qualify a product. |
| P5 | Confirm the real product family, users, journeys, choices and constraints. | Each supported release profile has its own receipt and integrated results. Changes trace to affected members and tests. |

The design uses public SPLE guidance. No ISO conformity claim, compiler implementation, application assignment or deployment follows from it.

## Principles of composability

Apply these decisions to new work and material changes. At dispatch cite only the relevant IDs in the existing brief. At review challenge each with the affected consumer or a counterexample. An agent cannot turn a convenient default, one country's practice or a prior product into a platform requirement.

| ID | Design rule | What the reviewer must challenge |
|---|---|---|
| CP01 | **Customers own policy.** An authorised customer administrator sets the applicable rules, parameters, choices and effective dates for each scope. Research informs setup. | Can the customer change a rate, date or rounding choice without a code change, new build or developer intervention? |
| CP02 | **Protect invariants.** Define supported choices as validated, typed data. Keep authorisation, isolation, integrity and audit guarantees compulsory. | Refuse an invalid combination, an unauthorised change or a setting that disables protection. Do not run customer-supplied code. |
| CP03 | **One owner per fact and operation.** Identify the authoritative writer. Other modules use its public contract. | Could a second module, report, import or handler write the same fact or recalculate a posted result? |
| CP04 | **Keep each layer independent.** Kernel mechanics remain generic. Pure domain operations accept explicit values. Capabilities own orchestration and effects. Interfaces call those operations. | Exercise the operation headlessly. Changing caller, business domain or customer must not require Kernel edits. |
| CP05 | **Make dependencies optional where possible.** Declare required contracts, version ranges and missing-provider behaviour. Add a small extension before considering a change to a shared foundation. | Install the smallest supported assembly without optional packages. Reject missing required contracts before use. |
| CP06 | **Make context explicit.** Keep tenant, entity, jurisdiction, currency, language, time zone and user authority distinct. Supply relevant facts only. | Vary one dimension. No hidden clock, shared mutable setting, country guess or cross-tenant fallback may change an unrelated decision. |
| CP07 | **No silent business defaults.** Distinguish missing, null, zero, false, exempt and unavailable where meaningful. Name the default and its authority if omission is supported. | Omit a required input or give two conflicting settings. Obtain a precise typed refusal without a partial business result. |
| CP08 | **Version decisions and preserve history.** Retain the facts, scoped configuration version, outcome and attribution needed for explanation and replay. | Edit today's configuration, then read and retry a prior transaction. No silent recomputation. Corrections follow an authorised, traceable operation. |
| CP09 | **Make effects safe.** Keep dependent writes, audit and durable events consistent. Define retry and recovery behaviour at each boundary. | Interrupt a write and repeat a request. Verify rollback, deduplication and the absence of unauthorised effects. |
| CP10 | **Prove reuse through public contracts.** Prefer the smallest useful operation. Demonstrate a materially different use or configuration. Protect existing consumers when evolving the contract. | Use an independently installed consumer. Exercise the changed assumption and identify affected versions, migration and recovery before a breaking change. |

**Boundary test.** If a difference is a supported business choice, configure it. If it requires a new algorithm, add a reviewed implementation behind an explicit contract. If it is universal to the framework, demonstrate the need independently of a product before proposing a Kernel change. Never use configurability to bypass mandatory controls.

See [customer-managed settings](docs/domain-plan/SETTINGS.md) for the tax example and [assurance checks](docs/assurance/CONFIGURATION.md) for evidence and change control. Reuse existing cases that prove the same guarantee. A new checklist alone is no reason to reopen qualified work.

## Internationalisation, tenancy and jurisdiction

Design for a tenant operating in several jurisdictions and for many tenants sharing a jurisdiction. Keep three decisions independent. Authorisation determines whose data can be used. The applicable rules depend on the entity, transaction, authority and governing event. Language, regional formats and display time zone determine how a person sees the result. Allow for several legal entities in one tenant. Proving isolation does not authorise a shared deployment. Neither tenant identity nor locale alone selects a legal rule.

| Stage | Work at the existing gate |
|---|---|
| P1–P2 · Current design | On touched contracts, keep stable machine codes and typed values separate from translated text. Use the existing K12a–d and K19 isolation and recovery proofs. Keep translations, country rules and currency conventions outside the Kernel. |
| P3 · Domain knowledge | Mark [jurisdiction and scope](docs/domain-plan/BRIEF.md#domain-and-jurisdiction). Keep neutral calculations reusable. State currency, calendar and governing time zone explicitly only where the decision needs them. |
| P4 · When a capability needs local policy | Let authorised administrators configure scoped policies, dates and versions. Resolve each transaction against that configuration and preserve the decision for replay. Prove that one tenant can use different regimes without exposing another tenant's records. |
| P5 · When a product is selected | Identify supported markets, languages, formats, time zones and currencies separately. Start with the smallest approved set. Verify localised entry, display, exports, notifications and accessibility for the selected callers. Qualify each advertised jurisdiction independently. |

Use the [internationalisation and isolation cases](docs/product-line/TESTS.md#internationalisation-and-isolation) when their triggers apply. No additional Kernel work item, translation service, country rollout or product assignment is opened here. Preserve the current critical path. Revisit an accepted contract only when a specific incompatibility is demonstrated.

## Where to start

Use the [live Kernel queue](docs/kernel-plan/WORK.md), [domain assignments](docs/domain-plan/WORK.md#the-next-four) and [source catalogue](docs/domain-plan/README.md#where-a-rule-comes-from) for current decisions. The [initial evidence review](docs/assurance/REVIEW.md) is a historical snapshot. Row counts describe decisions, not time remaining. Run the [record check](docs/assurance/CONFIGURATION.md) from Core and reconcile active branches before dispatch.

### Which file controls what?

- This roadmap sets programme boundaries and handoffs. The [Kernel queue](docs/kernel-plan/WORK.md) controls K dependencies. The [domain queue](docs/domain-plan/WORK.md) controls assignments and phase progression. The latest accepted specification and its exact evidence control each contract. A draft branch or passing check alone cannot grant acceptance.
- Use the three sibling repositories independently. `dotmac_standards/README.md` and `catalogue/<id>.toml` govern source handling. `dotmac_domain/docs/{discovery,specification,evidence}/<ID>.md` holds the domain record. `dotmac_core` holds Kernel work and the shared plans. A library build must work without these sibling checkouts.
- The old Starter separation, Books, ERP/Sub adoption, MVP and migration plans are historical. The stop record is in the shared projects workspace, outside this repository, at `../reviews/adoption-2026-12-14/STOPPED-20261230.md` relative to the main `dotmac_core` checkout. Preserve earlier artifacts. They supply no business rules, expected answers or assignments for this programme. No inherited migration chain, business tables or product compatibility requirement enters P2.
- If live status disagrees with a worktree or evidence, reconcile the specific row before dispatch. At baseline `work/k07b` and `work/k12a` contain active work despite Open labels. Do not assign a second writer. Compare drafts in `work/specs` with accepted signatures before use. For example, the [K08a registry](docs/K08a-registry.md) returns a wrapper and the descriptor is `registry[Node].doctype`.

## P1 · Evidence and engineering

Use [configuration and evidence control](docs/assurance/CONFIGURATION.md) before dispatch and at handoff. Run `python3.12 -B tools/assurance.py` for live Kernel row states and dependency impact. A clean report verifies record consistency only.

Apply the [quality and security checks](docs/assurance/README.md) at assignment, review and handoff. Use the [standards register](docs/assurance/STANDARDS.md) to distinguish the organisational baseline, engineering guidance and conditional requirements. The [initial evidence review](docs/assurance/REVIEW.md) identifies gaps, including the D-073 exception to the earlier Kernel checkpoint. Use the live queue for reacceptance. Review quality trends, security risks and action effectiveness at programme milestones.

1. **Establish authority.** Follow the [domain hierarchy](docs/domain-plan/README.md#where-a-rule-comes-from). Check the issuer, edition, applicable clauses, scope, dates, changes and source permissions. Record missing text, unsettled interpretation or licence restrictions. Stop the affected claim while independent work proceeds. Never load restricted material into an agent.
2. **Specify one guarantee.** Name its owner, typed inputs and outcomes, invariants, exclusions and strongest counterexample. Record the test impact before code. Separate compulsory behaviour from explicitly approved choices. When no rule governs, document the gap.
3. **Prove the checks.** Obtain a failing assertion or decisive negative control, implement the minimum change, then qualify the integrated candidate. Apply [Kernel gates](docs/kernel-plan/DELIVERY.md) or [domain gates](docs/domain-plan/ACCEPTANCE.md). Keep both strict type checkers, 100% statement and branch coverage, and detection of every meaningful deliberate fault. Missing tests, suppressed diagnostics, crashes and timeouts provide no evidence of detection.
4. **Review and retain.** An independent reviewer challenges the candidate and test effectiveness. The coordinator records scope, source and artifact revisions, tool versions, outcomes, open issues and verdict. A broken mandatory guarantee blocks its row. Classify defects, capture a regression first and reopen affected downstream evidence. Report escapes, repair-induced defects and first-review acceptance with their denominators.

## P2 · Critical dependencies

The arrows below summarise the main joins. The queue's **After** column lists every prerequisite. A ready branch may proceed while another waits.

| Milestone | Route | What becomes possible |
|---|---|---|
| Composition in memory | K07b + K08a → K08b → K19a → K19b | Resolve links, reject conflicting owners, compile manifests and prove extensions are isolated between assemblies. |
| Authority | K11b → K12a. K12a + K19b → K13a → K13b → K16a | Establish scope, derive rights and describe operations. Bind the [access cases](docs/K11.0-notes-for-later-rows.md) to their assigned rows. |
| Storage and concurrency | K19b → K09a. K12a enables K10a and joins K09a for K09b. K09b + K10a → K12b → K10b → K09c → K10c | Verify headless migrations, isolation, rollback, versions and concurrent writes on real PostgreSQL. K12c joins K12b, K10b and K13a for authoritative access data. K10c + K07b → K07c → K09d covers relationship integrity and recovery. |
| Effects | K16a + K10c + K12c → K16b → K16c. Join K16c with K17a for K17b and with K18a for K18b. Both writers feed K16d. | Combine authorisation, replay, audit and durable events in one transaction. K18c verifies delivery and acknowledgement separately. |
| Public operations | K16d + K07c → K14a–d, with K15a for create. K15b follows update. K07d joins delete and transitions. | Exercise authorised CRUD, controlled state changes and relationship operations. K12c + K17b + K09d → K12d for recovery. K12c + K14d → K13c for access administration. |
| Whole Kernel | K07d + K09d + K18c + K12d + K13c → K19c → K19d → K19e | Repeat the [whole-system proof](docs/kernel-plan/TESTS.md#k19d-and-k19e--whole-system-proof) from frozen artifacts. Record a local qualification verdict separately from release readiness. |

K17a can run after K11b and K06b. K18a can run after K19b. Use only the dedicated test server for PostgreSQL and Docker work. If it is unavailable, record those cases as blocked and continue eligible pure work.

## P3 · Domain delivery

State the [domain and jurisdiction](docs/domain-plan/BRIEF.md#domain-and-jurisdiction) of each rule at discovery and carry that scope through qualification. Distinguish reusable operations, local rules and comparisons. The discovery index in `dotmac_domain/README.md` records the scope of each investigation.

Run discovery → specification → tests → implementation → qualification independently for each [approved question](docs/domain-plan/WORK.md#the-next-four). Use the [coverage map](docs/domain-plan/COVERAGE.md) to find omissions and possible dependencies. A discovery may conclude that a rule belongs to a caller, an existing facility is sufficient or a required source is unavailable. Record the disposition. A blocked claim cannot count as a qualified component.

## P4 · Bring the foundations together

Use the [proposed capability proof](docs/capability-plan/README.md). Design can proceed now. If implementation is later assigned, an in-memory experiment can follow K19b and qualification of the particular library used. Do not wait for unrelated domains. Use the [production plan](docs/product-line/PRODUCTION.md) to pin assets and derive the required tests. A persistent capability needs the relevant operations and final verification against the qualified Kernel. Keep K19's synthetic proof independent of business libraries.

## P5 · Deferred application and interface plan

| Step | Begins when | Exit evidence |
|---|---|---|
| P5.1 · Select one journey | Owner chooses a product, intended users and a bounded outcome | Review the family boundary and approved member selections. Map every step, fact, denial and correction to a qualified capability or a named gap. Set measurable performance and recovery targets before implementation. |
| P5.2 · Assemble headlessly | Required P4 contracts and policies are qualified and the journey is assigned | Validate the member selection, pin the plan, install, configure, migrate, grant minimum access, execute the complete journey, verify effects, upgrade, restore and repeat. Demonstrate that an unused module can be absent. |
| P5.3 · Add callers individually | The headless journey passes and a caller has a concrete need | Web, API, import/export, worker, CLI and AI each reuse the same authorised operations where applicable. Compare values, refusals, visible fields, state, audit and events. Test retries and delivery failures. Grant no extra authority to automation. |
| P5.4 · Release decision | A specific release is requested | Verify the member receipt and family test results, protected hosted checks, artifact provenance, operational monitoring, measured targets, rollback and independent approval. Any migration needs its own reconciliation, preview, guarded switch and recovery plan. |

No product order is implied. Existing deployments and data stay untouched. A deferred caller has no acceptance claim.

## Coordinator routine

The existing coordinator acts as [executive delegate](docs/engineering/README.md#executive-delegate) for delivery within approved scope. Use the [AI engineering operating model](docs/engineering/README.md) for role selection, independent QA before code and a public consumer check. Track the [next five new Kernel assignments](docs/engineering/PILOT.md) at dispatch. Use one [daily brief](docs/engineering/REPORTS.md) with weekly planning and monthly management review preparation. Escalate material risks when discovered.

- Read live status, scoped Knowledge, predecessor evidence and applicable instructions. Claim one eligible row with its owner, reviewer, base revision and exclusive paths before editing. Keep one coordinator, at most three concurrent subagents and independent review capacity. Serialize shared mutations and dedicated-server jobs. Never use local Docker.
- Reuse verified evidence only with matching artifacts, dependency locks, configuration, interpreters and case sets. Test new boundaries and changed assumptions. Run full qualification on the integrated candidate. A changed public meaning, policy, source, enforcement rule or dependency reopens the affected cases.
- At handoff update the owning queue and link the report. Record completed guarantees, blocked IDs with reasons, remaining decisions and next eligible rows. Update this map only when direction, ownership or a programme dependency changes. Keep local qualification, hosted verification, release and deployment distinct.
