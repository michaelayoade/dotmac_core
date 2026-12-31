# PL4 · Product family testing strategy

[Feature catalogue](FEATURES.md) · [Selection rules](VARIABILITY.md) · [Production plan](PRODUCTION.md) · [P4 cases A–H](../capability-plan/README.md#minimum-acceptance-cases)

**Expected cases only.** This is the test design for a proposed capability. No runtime result is claimed. Accept the two foundations on their own evidence. Prove the connections and every supported member separately.

## Small family · enumerate every valid choice

For `calendar.v1` the decision is mandatory. Three policy alternatives times two tag states yield six selections. Each row has a unique test ID. In every row submit the integer inputs year 2026, month 2, day 31. Then repeat with month 3 and day 31. The second result must always be exact on 31 March. Check field visibility and write permission separately. The IDs C1–C6 in this table are local to PL4. Use the prefix `PL4.` in receipts to distinguish them from CAL-01 example IDs.

| ID | Policy | Tag | February outcome | Role |
|---|---|---|---|---|
| C1 | BACKWARD | absent | Moved to 28 February | A |
| C2 | BACKWARD | present | Moved to 28 February | Isolate extension effect |
| C3 | OMIT | absent | Omitted, no date | Isolate policy effect |
| C4 | OMIT | present | Omitted, no date | B |
| C5 | FORWARD | absent | Moved to 1 March | Forward boundary |
| C6 | FORWARD | present | Moved to 1 March | Forward with extension |

- **P4.2.** Resolve all six graphs. Compare C1/C2, C3/C4 and C5/C6 for extension isolation. Load C1 and C4 in both orders and interleave them in one interpreter. Test missing and duplicate owners. No durability result is inferred.
- **P4.3.** Verify all six outcomes and readbacks through the authorised operation. Every member must refuse day zero, unknown fields, fabricated outcomes, wrong-tenant access and unapproved overrides. Where the tag is enabled, verify allowed, omitted and forbidden writes. Interleave C1 and C4 calls through their separate contexts. Include P4 D and E for authority and atomicity.
- **P4.4–5.** Run P4 F–H, including disable and re-enable with stored data, an upgrade, restore and replay under a later policy. Repeat the complete supported matrix against the final pinned artifacts. The original six rows remain mandatory even when the catalogue grows.

## Refusal and change cases

Start from C1 unless stated. Change one condition at a time. Assert the diagnostic rule, safe path and absence of an installable result or unwanted effects.

| ID | Changed condition | Expected check |
|---|---|---|
| N1 | Missing policy, repeated key, numeric tag flag, multiple policies in an array, unknown grant field or duplicate member ID | V1 rejects each malformed input |
| N2 | Unknown catalogue revision or unsupported policy string | V2 rejects each choice |
| N3 | Decision false, with tag absent and then present | V3 identifies the mandatory feature and, when present, the dependent extension |
| N4 | Missing, incompatible or substituted artifact, or two matching policy versions | V4 refuses each resolution |
| N5 | Conflicting owners, cycle, extra contribution or grant outside the plan | V5 refuses the candidate before activation |
| N6 | Stale baseline or disable a required module while its extension remains enabled | V6 refuses the transition and the existing installation remains usable |
| N7 | Delete a mandatory case, alter the expected graph or reuse evidence after changing a pinned input | The qualification check rejects incomplete or stale proof |

## Internationalisation and isolation

Use the [roadmap boundaries](../../ROADMAP.md#internationalisation-tenancy-and-jurisdiction) for the first applicable capability or caller. A and B below are synthetic tenants. J1 and J2 are synthetic policy scopes, with no claim about a real country. These cases add no legal or translation dependencies to the six calendar fixtures.

| Case and trigger | Change one condition | Required observation |
|---|---|---|
| I1 · Tenant-bound capability | A and B use the same local ID, language, currency and J1 with different permitted policy versions. Interleave requests and retry with the other tenant's identifier. | Each authorised context sees only its own data. No cross-tenant lookup, cached answer, replay, aggregate or effect leaks. Reuse applicable K12 and P4 evidence. |
| I2 · Jurisdiction-dependent policy | Keep A, currency and locale fixed. Use two eligible transactions within A, one governed by J1 and the other by J2. Try missing scope, a caller-supplied override and an unsupported scope. | Authoritative facts select the expected policy IDs and versions even when amounts match. Reject an unauthorised override or unresolved applicability without committing a business result. No fallback to J1. |
| I3 · Effective-date change | Place an event at a policy boundary where display and governing dates differ. Replay after a policy or display-zone change. | The governing event and its defined clock select the rule. Retain the original facts, applicable jurisdictions, policy versions and outcome. Replay preserves the decision and cannot duplicate effects. |
| I4 · Localised caller | Present the same typed transaction in two locales or use a test locale. Exercise translated messages, plural forms, non-ASCII text, decimal and date input, and missing translations. | Display may change. Permissions, stable codes, stored values, transaction currency, precision and governing rules stay the same. Refuse ambiguous input without silent reinterpretation. An approved display fallback cannot change policy. |
| I5 · Supported product profile | Exercise selected pages, generated documents, imports, exports and messages, including right-to-left layouts where supported. | Check readable labels, keyboard and assistive use, layout and round trips. Machine contracts remain stable. Record exactly which profiles and callers passed. |

Use synthetic cases to challenge the design before expanding the supported matrix. A new locale reuses unaffected rule evidence. A new jurisdiction requires its own source review, dated cases and affected journey checks. Follow the release and change rules below.

## Avoid duplicate work without losing coverage

| Change | Reuse when unaffected | Repeat |
|---|---|---|
| Library calculation or contract | Unrelated libraries and members | Changed library qualification and affected consumer mappings, boundaries and journeys |
| Extension only | Identical foundation evidence | Extension checks, enabled profiles, absent-profile isolation and activation transitions |
| Policy or catalogue revision | Unchanged library internals | Affected options, rejected combinations, effective-date boundaries and historical replay |
| Kernel, assembly tool or check definition | Evidence outside the affected dependency graph | Requalify changed guarantees and affected graphs. If impact is uncertain, rerun the full affected family. |
| New interface | Verified calculations | Entry-point parity including refusals, permissions, state, effects, idempotency and delivery failures |

Match evidence by exact inputs under the [master roadmap](../../ROADMAP.md#coordinator-routine). Never count unavailable, skipped, uncollected or stale cases as passing. Always exercise each release candidate's integrated checks.

## Larger families

Enumerate small spaces. For larger spaces, list supported profiles and constraints before selecting tests. Exercise each supported release profile, every option, each refusal rule and every valid pair of interacting choices. Add higher-order cases where interactions affect money, access, isolation, migrations or recovery. Preserve discovered regressions. Report uncovered combinations and why. Pairwise coverage cannot establish exhaustive correctness.

**Decision record.** Report valid profiles proved versus supported, invalid controls detected versus attempted, requirements without cases, repeat-build differences, escaped defects by shared asset and elapsed qualification time. Trace each failure back to the selection, rule, owner and affected members. Keep the existing component coverage and meaningful fault-detection thresholds. An aggregate score cannot waive a failed mandatory profile.
