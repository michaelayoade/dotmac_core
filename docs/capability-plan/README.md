# P4 · Proving one reusable capability

[Master roadmap](../../ROADMAP.md) · [Kernel dependencies](../kernel-plan/WORK.md) · [Domain qualification](../domain-plan/ACCEPTANCE.md)

**[DEC-008](../engineering/DECISIONS.md#subsequent-direction) authorises P4.1 design now.** The coordinator assigns P4.2–P4.5 as their entry conditions hold. GitHub publication, release and deployment remain reserved. The first proof should answer one question. Can two independently configured applications install exactly the same capability and obtain the right authorised result, without either foundation knowing which application is running?

## Candidate proof · record a calendar decision

Use the qualified CAL-01 package to isolate the integration risk. The synthetic module records how an explicitly selected policy placed a nominated day in one target month. This tests a useful boundary without choosing a product, interpreting payment terms, computing money, scheduling a job or adopting a default policy. A real capability will require its own approved specification.

| Owner | Single responsibility |
|---|---|
| Host assembly | Select installed versions and supported policy mechanisms, bind identity and storage providers, approve grants and supply trusted context. No live business-policy choice, formula or alternate writer. |
| Customer administrator | At P4.3 and later, activate scoped, versioned policy records and effective periods through the module's authorised operations. Synthetic persistent test setup acts as this administrator. P4.2 uses immutable fixture descriptors only. |
| Capability module | Own a typed declaration and operation, map authorised facts to CAL-01, interpret the result and request one durable change with declared effects. Only the module owns the meaning of the recorded decision. |
| Domain library | Evaluate `place_day(year=…, month=…, day=…, missing=…)` through the public `dotmac_month_days` contract. Return an exact, moved or omitted outcome or the defined fault. Supply no state or authority. |
| Kernel and PostgreSQL adapter | Enforce record contracts, authority, tenancy, concurrency, replay, audit, event durability and transactions. Never interpret missing-day policy. |
| Test caller | Submit an operation and observe the typed answer and authorised readback. No direct table changes or embedded policy logic. |

**Proposed input, P4.3 and later.** An authorised request names the target year, month and nominated day. The module resolves the applicable policy version from records activated by the customer's administrator for the bound scope and event. The host binds supported mechanisms and supplies trusted context; it cannot choose or activate live business policy. The module must not accept a policy override through an ordinary record patch. The trusted context supplies the actor and bound scope. The command path handles the replay key. Never accept a caller-supplied result as proof of calculation. The module invokes the library itself. At P4.2, policy choices are immutable declaration/test descriptors only; no policy record or authorised activation operation is claimed.

**Proposed result.** Preserve the request facts, policy identifier and version, library version and tagged outcome. An exact or moved answer carries a date. An omitted answer carries no date and is a successful decision in this fixture. A domain fault refuses the operation. Never silently convert an invalid input to an omission. The Kernel owns protected metadata. A direct update cannot rewrite the outcome. Specify any correction path separately.

## Product line handoff

Use [the fixture catalogue](../product-line/FEATURES.md) to vary the policy and optional extension independently. Review [selection and rejection rules](../product-line/VARIABILITY.md) at P4.1. At each assigned implementation step use the [production plan](../product-line/PRODUCTION.md) and [family tests](../product-line/TESTS.md) for that step. Keep the original A–H checks below. The additional combinations distinguish a policy defect from extension interference. The fixture creates no new K prerequisite.

## Atomic handoffs

The following labels are local to this proposal. They do not add prerequisites to the Kernel queue. Respect the exact accepted API and the existing access contract when a row is assigned.

| Step | Earliest entry | Evidence for exit |
|---|---|---|
| P4.1 · Contract | Design only, before code | Named fact owner, typed operation, input trust boundary, grants, field requirements, error mapping, allowed reads and writes, policy provenance, failure and recovery table. Obtain independent review. |
| P4.2 · Assembly experiment | P4.1 reviewed, relevant domain Q, K19b accepted and coordinator dispatch under DEC-008 | Install the same independent module wheel into two headless assemblies. Resolve its declarations using public contracts. Vary immutable policy-fixture descriptors and an optional extension. The base declaration and other assembly are unchanged. No persistence, policy-record activation or authorised-operation claim. |
| P4.3 · Authorised operation | P4.2 plus accepted authority, storage and command rows, including K16d and K14a–b for this fixture | Prove the public operation and authorised readback on restricted PostgreSQL. Include denials, replay, forced rollback and concurrent duplicate requests. Require later K rows before claiming their features. |
| P4.4 · Operational lifecycle | P4.3, K19c and relevant recovery and publication guarantees | Disable, restart, re-enable, migrate, back up, restore, revalidate access, replay and execute again. Prove another assembly remains unaffected. |
| P4.5 · Independent qualification | P4.4 and K19e, with qualified versions of every consumed library | Rebuild outside the source checkout and repeat the proof on the final pinned artifacts with an independent reviewer. No edits to the Kernel or domain library. Identify precisely which operations and configurations passed. |

**State, 31 December 2026.** P4.1 is reviewed: [the contract](CONTRACT.md) at `6d1fce6`, by an independent reader (Codex) in three rounds, with [DEC-011](../engineering/DECISIONS.md) for what they left open. Its one proposal for the Kernel queue, a bounded search in K09c and K16b, is accepted in [DEC-012](../engineering/DECISIONS.md). P4.2 waits for K19b and the qualified library.

The coordinator records the module, workspace, owner, reviewer and entry evidence for each eligible P4 step. Keep every module, migration, fixture and consumer outside the two foundations. K19d/e continue to use the Kernel's synthetic fixtures. P4 is downstream and never a dependency of K19. If a capability exposes a missing universal mechanism, return a minimal domain-free example to the Kernel queue. Return a new domain rule to P3 discovery.

## Minimum acceptance cases

The expected dates below exercise the approved CAL-01 interface. Verify against `dotmac_domain/docs/specification/CAL-01.md` and the exact package before implementation. These fixture settings grant no authority to choose policy for any product.

| Case | Exercise | Required observation |
|---|---|---|
| A · Independent policies | At P4.2, use immutable BACKWARD and OMIT fixture descriptors for A and B. At P4.3 and later, synthetic administrator setup activates those policies through the module's authorised operations. Request 31 February 2026 as separate integer fields. Interleave calls in the same interpreter at the applicable stage. | A produces a moved date of 28 February; B produces an omission with no date. At the persistent stage each is recorded. Switching call order changes neither answer. |
| B · Exact and forward | Request 31 March 2026 under both settings. In a separately configured fixture request day 31 in February 2026 with FORWARD. | Both March results are exact. FORWARD produces 1 March with a moved tag. Each decision identifies the source month. |
| C · Refusal | Omit a mandatory input, submit day zero, supply a fabricated result or unapproved policy override or start without a required binding. | The correct boundary refuses each case. No business change, success audit, success event or completed success replay. Follow the separate refusal-record policy. |
| D · Authority | Exercise a missing grant, revoked delegation, cross-tenant read and same local identifiers in different tenants. | No leaked fields, counts or record existence. Recheck rights on replay. No decision is created by a denied call. |
| E · Atomicity | Interrupt after persistence, audit or event staging. Submit identical requests concurrently. Change the request under the same replay key. | A failed transaction leaves no partial effects. Identical authorised retries yield one committed decision. A changed request is refused. |
| F · Composition | Install without the optional extension. Add it in only one host. Remove a required dependency and try a duplicate owner. | Valid installations work. Invalid graphs fail before activation. The other assembly's records, schema and rights are unchanged. |
| G · Recovery | Commit without a worker. Disable and restart. Re-enable, upgrade, restore and retry. Change policy prospectively. | Pending work survives. Restoring or retrying never recomputes an old decision under the new policy. Future requests use the new policy. |
| H · Boundaries | Compare dependency graphs, installed files and artifact hashes. Introduce a forbidden transitive import and a duplicate calculation in a disposable negative control. | Checks or independent review identify each violation. Headless operation and database tooling need no web, CLI, worker or product dependency. |

## Handoff to an application

Record the approved module contract, policy fixture revisions, module and foundation hashes, environment and lock, source and case IDs, collected results, negative controls, dedicated-server job, recovery evidence, findings and independent verdict. Test the exact minimum supported dependency versions as well as the selected integration set before claiming compatibility. Apply the [engineering workflow](../kernel-plan/DELIVERY.md) to the module's own checks. Reuse exact prior evidence for calculation internals. Prove mapping, authority, effects and isolation at this boundary.

A pass shows that the tested composition works. Repeat the relevant proof for the first real capability, including its actual policy, lifecycle, relationship, performance and upgrade requirements. A synthetic decision cannot certify an application, a financial policy or a production release.
