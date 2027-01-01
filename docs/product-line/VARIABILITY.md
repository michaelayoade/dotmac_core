# PL2 · Variability and configuration validation

[Catalogue](FEATURES.md) · [Production plan](PRODUCTION.md) · [Family tests](TESTS.md)

This is a contract for a future host tool. The examples are synthetic selections, never executable commands or deployment authorisations.

## What is bound when?

| Time | Decision | Boundary |
|---|---|---|
| Family design | Stable features, allowed combinations, owners and supported contract ranges | The family owner versions the catalogue. No product-specific branches in shared code. |
| Build | Requested features, inventory revision and exact compatible artifacts | The resolver produces a reviewable immutable plan. No network lookup of a moving latest version. |
| Assembly | Supported policy contracts, trusted providers and host grants | Bind per assembly. Reconcile the selection with actual installed declarations through K19a/b. |
| Customer setup | An authorised administrator supplies scoped, versioned business parameters and effective dates | Validate choices within installed contracts. A supported settings change needs no rebuild. |
| Runtime | Requested operation, authenticated actor, tenant or installation scope and current authority | Recheck live permissions on the authorised path. Only K19c may perform a supported activation change. |

For [internationalised products](../../ROADMAP.md#internationalisation-tenancy-and-jurisdiction), bind the supported policy mechanisms at assembly. At runtime, the capability resolves the applicable rule or combination from authorised facts and [customer-managed settings](../domain-plan/SETTINGS.md). Keep user language and regional presentation preferences separate. They confer no permission and never select a tax regime. A capability with one supported policy mechanism may keep that mechanism fixed; its customer administrator still owns scoped business values and effective periods. Assembly never activates a customer's live business-policy choice.

**Three distinct states.** A package may be absent, installed but disabled, or enabled. A feature requests a target configuration. The actual graph and access checks determine availability. A fresh minimal build excludes unselected optional assets. A disable operation may retain installed code, data and pending work. It must not be simulated by deleting a configuration key.

## Proposed typed selection

The fixed selections below are reproducible test fixtures. At P4.2, `missingDay` is an immutable declaration/test descriptor only; it creates no policy record and invokes no activation operation. At P4.3 and later, it names the policy that the synthetic customer administrator activates through module operations. It is not a host assignment of live business policy. The selections grant no production policy authority.

Closed record, revision 1. Require all five keys exactly once. `family` is the literal `calendar.v1`. `member` is a non-empty, stable identifier unique within this build. `decision` and `tag` are exact booleans. `missingDay` is a closed enum. This selection expresses fixture intent. An independent, approved inventory identifies the supported mechanism and the fixture-policy version and effective period used by synthetic administrator setup. Resolving the selection neither writes policy records nor authorises their activation.

A · minimal assembly

```json
{"family":"calendar.v1","member":"A","decision":true,"missingDay":"BACKWARD","tag":false}
```

B · extended assembly

```json
{"family":"calendar.v1","member":"B","decision":true,"missingDay":"OMIT","tag":true}
```

Resolve by declared choices. Changing the member ID alone cannot alter the selected behaviour. Never supply arbitrary imports, policy code, credentials, permission grants, user identity or tenant identity in a selection.

## Validation order and diagnostics

Stop at the first failing stage. Within a stage, report independent failures in stable rule-ID and field-path order. A refusal identifies a rule, path and safe cause. Produce no installable plan or partial activation on failure.

| Rule | Check | Example refusal |
|---|---|---|
| V1 · Structure | Reject duplicate keys before parsing into a map, missing or unknown keys, malformed values, wrong primitive types and duplicate member IDs. Require text for the family, member and policy fields. | `tag: 1`, a supplied `admin` key or absent `missingDay` |
| V2 · Alternatives | Match the exact family revision and permitted enum. The three choices exclude each other. Never coerce, merge or default them. | Unknown family or `missingDay: "AUTO"`. An array of alternatives already fails V1. |
| V3 · Constraints | F1 must be true. F3 requires F1. Report a missing mandatory feature and a violated dependency separately where both occur. | `decision: false` with `tag: true` violates both rules. |
| V4 · Binding | Resolve F1, F2 and selected F3 to approved artifacts and supported mechanisms in the pinned inventory. At P4.2 resolve immutable fixture descriptors; at P4.3 and later include referenced fixture-policy records. Validate contract ranges, exact hashes, applicable effective periods and single ownership. Live policy comes from authorised customer-administrator activation; resolving a plan cannot create or change it. | Missing dependency, ambiguous active policy where applicable, incompatible version or mismatched artifact |
| V5 · Assembly | Delegate declaration and extension validation to K19a/b. Require positive evidence for each binding. An unknown state cannot establish absence. Check that the actual graph corresponds exactly to the selected capabilities and approved technical dependencies. | Duplicate owner, cycle, namespace conflict, incompatible contribution or missing binding |
| V6 · Transition | Compare the target with the installed baseline. Require an authorised transition, valid dependency order and a safe data plan before applying any change. | Disabling F1 while F3 is active, silently dropping retained data or a stale baseline |

V1–V3 are selection checks. V4–V5 require actual candidate artifacts. V6 applies to changes of an existing installation. A structurally valid selection may still be unavailable, unqualified or refused at runtime.

## Change rules

- A new catalogue revision includes an impact report. Check satisfiability, unreachable choices and unintended changes to old valid and invalid selections. Never infer a new feature from an old omission.
- Treat a different meaning or newly required field as a compatibility decision. A policy revision applies prospectively under explicit authority. Preserve saved outcomes and their original policy identity on replay.
- Keep the family selection distinct from the package lock, trusted host configuration and live state. Reject drift before activation. Report any newly required grant for explicit approval. Never widen an existing grant automatically.
