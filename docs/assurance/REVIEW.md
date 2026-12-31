# P1 · Initial evidence review

[Local requirements](README.md) · [Standards register](STANDARDS.md)

**Snapshot 31 December 2026.** This is a review of existing engineering evidence and selected files. The [live Kernel queue](../kernel-plan/WORK.md), [defect register](../kernel-plan/DEFECTS.md), [domain queue](../domain-plan/WORK.md) and later candidate reports govern current status. No new qualification, external audit or certification was performed.

## Evidence sampled

| Repository and revision | Observation | Limit |
|---|---|---|
| `dotmac_core@b4076c4e0a470379345e235d9dd9699f3daf24fc` | [K11b evidence](../kernel-plan/evidence/K11b.md) records both Python versions and full statement and branch coverage on `d6cd0ce`. D-073 invalidates reliance on the original aggregate fault result. | The access proof uses a synthetic verifier. It cannot establish database tenant isolation or production identity. |
| `dotmac_domain@b10e72694ab06630605277fea21cfcbbe5e955f0` | `docs/evidence/CAL-01.md` records local qualification of `81fb63f`, 335 tests per interpreter and 363 mutations. 340 were detected by assertions and one by strict mypy. Review classified 15 as invalid and seven as equivalent. | The package uses a separate runner. Its written evidence excludes hosted operation and release. The build backend is unpinned. |
| `dotmac_standards@54d426602538347233168daecda7d65ace6cf1a1` | `python3.12 -B tools/check.py` returned `ok: 108 entries` in this review. | Catalogue integrity cannot establish the rights to use a source, the correctness of an interpretation or the currency of an edition. |

## Findings and closure tests

The roles below identify who should supply the missing evidence at each decision. Check the current register before starting work. These observations grant no assignment or exception. Formal actions need named owners and dates in Issues.

| Priority and local IDs | Finding at snapshot | Required next evidence and owner |
|---|---|---|
| Block affected acceptance · Q2 Q3 | D-073. The Kernel runner could treat collection failure as detection. Of 1,819 variants, 1,730 caused test failures and 89 stopped loading. Nine rows reopened for G4 alone. This finding concerns the check. No defect in the nine implementations follows from these counts. | Kernel check owner and independent reviewer, before reacceptance. Run the closure cases below and link the superseding result to every affected row. |
| Before next comparable review · Q2 Q3 Q4 | [Defect measures](../kernel-plan/DEFECTS.md#three-measures) record 26 escapes and 14 repair-induced issues among 70 counted defects, with overlap. None of 12 initially accepted rows passed its first review without correction. These are historical denominators. | Coordinator. Require an independent counterexample before code and a related-case search after each repair. At the next milestone compare the next cohort using the same definitions, recording sample size and unresolved issues. |
| At next source decision · Q1 A1 | No verified clause mapping or agent processing permission for the engineering standards was established here. A catalogue reference alone is insufficient. | Source owner. Verify permitted access and edition, prioritising the existing baseline and any requirement a decision relies on. Record the [verification entry](STANDARDS.md#verification-record) or keep that claim pending. |
| At next authority or data change · S1 S2 DP1 | Local access examples prove only their stated contract. Privacy and retention decisions for real records remain outside that proof. | Boundary owner. Attach the risk and data review to the specification. Demonstrate denial and unchanged state at the affected layer. Require real database isolation tests at the database gate and data approval before real data. |
| Before reproducibility or distribution claims · S3 | The [Kernel workflow](../../.github/workflows/check.yml) pins actions and the uv version, uses a locked sync and read-only permissions. CAL-01 declares an unversioned Hatchling build requirement. No complete artifact-linked inventory, advisory scan, secret scan or provenance chain was established by this sample. | Build owner. Resolve and record build dependencies, compare isolated builds and retain the inventory, dated findings, dispositions and artifact digests. Challenge with a harmless synthetic secret marker and a mismatched artifact. |
| Before hosted enforcement · S4 | No `.dotmac/standards-profile.json` was present in the three sampled checkouts. Local success and a workflow file cannot establish required hosted checks. | Repository owner. If enrolling, follow ADR 0006. Retain accepted profile, trusted source, protected branch settings, failing control demonstration and successful candidate run. Do not infer protection from local configuration. |
| Before formal assurance · A1 S1 Q3 | Agent reviews and local reports document technical work. This sample did not establish formal evidence retention, named human attestation or independent verification of control effectiveness. | Control owner. Link approved AI use, permitted data classes and scope, immutable run or digest, evidence access and retention, attestation and verification by a different named human. |
| As assemblies and operations become eligible · V1 O1 S4 | [Family test design](../product-line/TESTS.md) exists. The project has no qualified P4 assembly or P5 service in this evidence. | Assembly and service owners. Exercise supported and refused configurations, restore and authorised writes, incident response and release rollback. Preserve results per deployed selection. |

## D-073 closure cases

1. Run a passing baseline. Inject a collection-only error with the same process exit status as a failed assertion. The checker must refuse to credit a detection. Also challenge empty collection, an interrupted run and a missing report.
2. Introduce an observable wrong result. Retain the failing test ID, execution phase and intended assertion. Separate tool errors, invalid variants and equivalents from genuine detections under the applicable gate. Investigate each unclassified case.
3. Reconcile the original 89 individually. Run the corrected shared check over the affected candidate set, account for any changed variants and show that no meaningful fault survives. Keep the old totals alongside the replacement evidence. Do not infer detection from a process exit code.
4. Have an independent reviewer reproduce the discrimination and verify the affected rows against the integrated candidate. Reuse unaffected results only when their inputs and guarantees still match. Check analogous runners for the same failure mode before expanding the repair to another repository.

At this snapshot the relevant Kernel rows are K05.1b, K05.1c, K06a, K06b, K07a, K08a, K11a, K11b and K15a. The domain runner in `packages/dotmac-month-days/tools/faults.py` reads per-test records. Carry over a reproducible defect only if the same failure can be demonstrated there.
