# PL5 · Production application lifecycle

[Master roadmap](../../ROADMAP.md) · [Production plan](PRODUCTION.md) · [Module design](../engineering/MODULE-DESIGN.md) · [Capability proof](../capability-plan/README.md) · [Release controls](../engineering/GIT.md#release-recovery-and-learning)

This contract connects qualified components to an operable application. It defines decisions and evidence for future P4/P5 work, introduces no executable host or commands, assigns no queue work and grants no deployment authority. Apply requirements at their existing Kernel, P4 or P5 gate. A document or synthetic rehearsal does not establish production readiness.

## Lifecycle profile

The assembly owner links one profile to the existing production receipt and contracts. Record selected modules/callers, artifact digests and lock, schema/migration revisions, environment class, providers and configuration references. Name service, deployment, maintenance, recovery, provider-delivery, observability and data owners with their authorised tools. Declare supported app, worker, schema, event and client versions, permitted coexistence during changes and when downgrade becomes unsafe.

Set service targets, recovery point/time objectives (RPO/RTO), admission and alert criteria, retry/time/resource limits and their observations before the affected qualification. Declare pending-work policy, backup scope/order, reconciliation, retention, export and retirement requirements. Omitted values remain unresolved; this guide selects no product defaults. Offline clients and rolling deployment require explicit support contracts and cases under the [caller contract](../engineering/MODULE-DESIGN.md).

When a mobile caller is selected, the profile also names its client artifact identity, integrity/signing evidence and approved distribution channel; supported client/server versions and deprecation/revocation policy; and lost-device and local-data handling, including session revocation and removal or protection of retained data. Assign client release and data owners. Demonstrate these requirements for the selected mobile profile even when it is online-only; this condition does not require offline support.

Customer administrators own policy records and effective dates through authorised capability operations. Hosts select installed mechanisms, providers and grants; they cannot replace customer policy or rewrite prior outcomes. Follow the [capability ownership contract](../capability-plan/CONTRACT.md#1-who-owns-which-fact) and [settings principles](../domain-plan/SETTINGS.md).

## Transition evidence

For each supported transition record source/target state, role, exact public operation/tool, baseline/target receipts, preconditions, observed result, failure/recovery path and independent evidence. Actual command names belong to implementation.

| Transition and owner | Preconditions and successful state | Failure/recovery proof |
|---|---|---|
| Plan/build · assembly/build owner | Approved selection, qualified inputs and permitted milestone produce deterministic plan and matching artifact receipts | Refuse invalid combinations, missing artifacts and drift without mutation under [production](PRODUCTION.md) and [variability](VARIABILITY.md) rules. |
| Install/bootstrap · maintenance operator | Approved role, ownership and lineage establish storage and first administrator through audited maintenance; graph matches receipt | Exercise missing lineage, partial migration and repeat bootstrap under K09b/K12d. Runtime receives no maintenance credentials. |
| Admit/activate · assembly/service owner | Observed artifacts, schema/configuration and bindings match receipt; compatible app/worker/providers and current grants demonstrate readiness using actual restricted runtime role | Missing bindings, excess runtime privilege, incompatible schema, stale configuration or failed mandatory provider prevent admission. Preserve diagnostics and other-assembly isolation. |
| Serve/observe · service owner | Accepted readiness/profile demonstrate supported journeys and worker progress within limits | Exercise incident, containment and recovery; declare stale/missing monitoring handling. Process liveness alone cannot prove readiness. |
| Deploy/switch · deployment owner | Authorised immutable release, compatibility plan, preflight receipt, recovery point and stop criteria; drain/switch order and postflight prove protected journey | Refuse drift/unsupported mixed versions; rehearse failed admission/postflight and approved revert, restore or forward repair. Package downgrade alone cannot recover data. |
| Upgrade/migrate · maintenance/module owners | Supported baseline, immutable module lineage, valid backfill and tested recovery yield target schema/data, readback, replay and new authorised write | Exercise interruption, invalid backfill, repeated migration and unsupported revision under [T07](../kernel-plan/TESTS.md). Preserve released migrations. |
| Disable/drain/pause · authorised module/service owner | Valid activation operation and explicit in-flight/pending policy; disabled operations unavailable, records/pending work preserved | Exercise concurrent calls, worker claims, retry, restart and dependants. Disable cannot discard committed work or grant publisher authority. |
| Re-enable/resume · authorised module/service owner | Recheck graph, providers, grants, schema and pending policy before resuming operations/publication | Refuse stale bindings/incompatible event versions; duplicate delivery respects consumer idempotency. |
| Back up/restore · recovery owner | Complete bundle, consistency method, protected-material access and agreed RPO/RTO; reconciliation, access confirmation, replay and new protected operation pass before admission | Rehearse missing/corrupt items, incompatible backup and interruption. Retain unknown remote outcomes without inventing facts. |
| Retire/offboard · data owner/operator | Approved retention/export/disposal and dependant/pending assessment; stop new work, verify export/retained data, retire bindings/resources in order | Refuse removal losing required data, dependants, pending effects or evidence. Verify isolation and completion through supported tool. |

Module switching uses K19c and common authority/audit. Maintenance stays a separate program/role under [K11.0](../K11.0-access.md#2-maintenance). Lifecycle tools cannot become alternate business writers or implicit administrators. [Kernel architecture](../kernel-plan/ARCHITECTURE.md) owns storage, transaction and access invariants.

## Readiness and operator journeys

Define app and worker readiness separately. Name unavailable providers that block admission, allow declared degraded mode or are irrelevant to the profile. Evidence uses actual identity/tenant bindings, grants, runtime role, schema/configuration revisions and required providers/publication. Privileged maintenance checks or generic HTTP success cannot substitute. Checks must avoid uncontrolled business effects.

Declare applicable journey latency/failure, saturation, worker progress/pending age, provider errors, backup freshness and isolation/security signals. Each names meaning, threshold/target, freshness, owner and runbook. Correlate assembly/version/operation with redaction and tenant isolation. Use established observability ownership/export under [assurance O1, S2 and DP1](../assurance/README.md#local-requirements-and-evidence).

P5 proves authorised operator journeys to inspect pending/failed work, determine recorded uncertain outcomes, retry through declared idempotency/reconciliation and resume after recovery. Stored rows or internal functions alone cannot qualify the journey.

## Committed work and providers

[T04/T06](../kernel-plan/TESTS.md) remain authoritative: database changes, audit, replay and durable intent commit together; remote business effects occur after commit. Publication has at-least-once semantics with stable event identity, bounded retry, stale-acknowledgement rejection and inspectable unresolved work. Required duplicate proof uses an idempotent consumer; no general exactly-once effect is promised.

Provider contracts declare duplicate handling, idempotency identity, acknowledgement meaning and uncertain-outcome reconciliation. Database rollback cannot reverse a remote effect. Recovery/retirement account for effects already applied remotely.

Before disable/re-enable declare whether pending committed work drains, is held or continues under its permitted publication contract and how it resumes. Preserve K19c and service/delegation authority; exercise leases, event versions, availability and recovery. The [P4 fixture](../capability-plan/CONTRACT.md#6-failure-and-recovery) retains its delivery behaviour; this guide chooses no universal policy.

## Recovery bundle

The recovery owner links this inventory to a recovery point and composition receipt. Selected modules/adapters declare authoritative state and responsibility; unused integrations add no store.

| Inventory | Required record |
|---|---|
| Durable stores | Records, links, access, replay, audit, pending events, files/object stores and other authoritative state; owners, formats, revisions and integrity |
| Artifacts/configuration | Recoverable digests/lock, schema/migration history, policy versions and configuration/provider-binding references needed to interpret state |
| Protected material | Logical key/secret references and versions, custody/access owner and proof authorised recovery can access them; never secret values in receipts |
| Outside-database state | Restore incarnation/series, surviving replay evidence and capability-specific metadata |
| External effects | Provider identifiers/evidence distinguishing applied, pending, failed and unknown effects, with authorised reconciliation |
| Procedure | Cross-store consistency, backup/retention, restore order, admission fence, access confirmation, validation and measured RPO/RTO |

Where atomic snapshots are unavailable, declare consistency relationships and reconciliation needed for the promised result. PostgreSQL restoration alone cannot qualify an incomplete bundle. Fence new work until access confirmation, required metadata changes and reconciliation pass. Apply [P4 after-restore rules](../capability-plan/CONTRACT.md#7-after-a-restore); identities/outcomes come from surviving evidence and unknown results stay unknown. Replay must not create a second effect.

Measure recovery targets and prove typed readback, denied access, pending work, historical replay and a new authorised write. Rehearse with disposable synthetic data on the dedicated test server. Rehearsal grants no live restore/deployment authority.

## Due gates and reuse

| Gate | Required handoff |
|---|---|
| P4.1 | Applicable transitions, owners, effects, supported changes and recovery requirements. |
| P4.4–P4.5 | Rehearse transitions and qualify final pinned composition under existing prerequisites. |
| P5.1 | Real profile/callers, service/recovery targets, operational owners and product policies. For selected mobile callers, declare client distribution/signing, version/deprecation/revocation and lost-device/local-data requirements. |
| P5.2–P5.3 | Headless journey, installation/recovery, then callers and wire/version or optional offline requirements. For mobile, prove supported client/server combinations and lost-device/session-revocation/local-data behaviour. |
| P5.4 | Exact release/environment admission, compatibility, postflight, monitoring, operator and recovery evidence before separately authorised release/deployment. A selected mobile release also needs evidence of the exact client artifact's integrity/signing and approved distribution channel. |
| Operating changes/retirement | Reassess affected contracts, receipts, authority and recovery before transition. |

Record demonstrated, failed, unverified or out-of-scope claims with reasons in the existing handoff. Missing decisions block the affected transition while unrelated work continues. Reuse matching evidence under [configuration control](../assurance/CONFIGURATION.md), then exercise changed bindings/transitions and required integrated checks. This guide alone neither reopens accepted Core 0.1 nor qualifies an application.
