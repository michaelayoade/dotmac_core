# P1 · Standards register

[Local requirements](README.md) · [Evidence review](REVIEW.md) · Checked 31 December 2026

## Authority and scope

- [Governance ADR 0001](https://github.com/michaelayoade/dotmac_governance/blob/b93142dac39715f7bfc8f003ddb5f89ab51e8f86/docs/adr/0001-governance-authority-model.md) sets the information security and AI management baseline, software lifecycle references and the decision to defer ISO 9001 certification until justified by a customer, procurement or company-wide quality need.
- [Governance ADR 0006](https://github.com/michaelayoade/dotmac_governance/blob/b93142dac39715f7bfc8f003ddb5f89ab51e8f86/docs/adr/0006-cross-repository-engineering-conformance.md) owns cross-repository engineering enforcement. Check for a valid `.dotmac/standards-profile.json`, approved pinned Governance revision, required mode, product CI results and actual branch protection before claiming activation. Use the shared `standards_control` engine for enrolment. Keep it outside runtime code.
- [Governance ADR 0002](https://github.com/michaelayoade/dotmac_governance/blob/b93142dac39715f7bfc8f003ddb5f89ab51e8f86/docs/adr/0002-standards-based-development-model.md) was proposed at this snapshot. It supplies no approval. Recheck the accepted Governance revision before a formal decision.

The table connects public catalogue descriptions to candidate local checks. **Every external clause and formal control mapping is pending verification.** “Baseline” records an existing organisational decision. “Reference” identifies an existing engineering reference. “Guide” is a project selection. “Conditional” names a future or data-dependent trigger. None indicates conformity. The development team can enforce its own documented rules now.

## Sources and applicability

| Standard and edition | Use and boundary | Local IDs |
|---|---|---|
| [ISO 30401:2018](https://www.iso.org/standard/68683.html) | Guide for maintaining, reviewing and improving [engineering knowledge](../engineering/KNOWLEDGE.md). Check applicable amendments before any formal mapping. | Q1 Q3 |
| [ISO 9001:2026](https://www.iso.org/standard/9001) | Guide for process ownership, objectives, feedback, corrective action and management review. Certification deferred. | Q1 Q2 Q3 Q4 |
| [ISO/IEC/IEEE 90003:2018](https://www.iso.org/standard/74348.html) | Guide for applying ISO 9001:2015 to software. Check differences before reusing any interpretation for 2026. | Q1 Q2 Q3 |
| [ISO/IEC 27001:2022](https://www.iso.org/standard/27001) and [Amd 1:2024](https://www.iso.org/standard/88435.html) | Baseline for information security management. Verify amendment applicability separately. Governance owns scope, risk decisions, treatment and the Statement of Applicability. | S1 S2 S3 S4 O1 |
| [ISO/IEC 27002:2022](https://www.iso.org/standard/75652.html) and [27005:2022](https://www.iso.org/standard/80585.html) | Guides for selecting safeguards and assessing risks. Record threats, likelihood, impact, response, remaining risk and owner. | S1 S2 S3 S4 |
| [ISO/IEC 27034-1:2011](https://www.iso.org/standard/44378.html) and [27036-3:2023](https://www.iso.org/standard/82890.html) | Guides for application security and technology supply chains. Review both runtime and build inputs. | S2 S3 |
| [ISO/IEC 42001:2023](https://www.iso.org/standard/42001) | Baseline for AI management. Apply to engineering agents now. Assess any future AI-enabled product separately. | A1 S1 Q3 |
| [ISO/IEC/IEEE 12207:2026](https://www.iso.org/standard/90219.html) and [15289:2019](https://www.iso.org/standard/74909.html) | References for lifecycle processes and associated records. Check edition compatibility before relying on a cross-reference. | Q1 Q2 Q3 S4 O1 |
| [ISO/IEC/IEEE 29148:2018](https://www.iso.org/standard/72089.html) and [42010:2022](https://www.iso.org/standard/74393.html) | Guides for traceable requirements, architecture decisions, stakeholders and boundaries. | Q1 Q4 S2 V1 |
| [ISO/IEC 25010:2023](https://www.iso.org/standard/25010) | Guide for product quality. Choose measurable characteristics for the contract and intended use. | Q2 Q4 S2 |
| [ISO/IEC/IEEE 29119-2:2021](https://www.iso.org/standard/79428.html) | Guide for test processes, selection, execution, anomaly reporting and completion decisions. | Q2 Q3 V1 |
| [ISO/IEC 26550:2015](https://www.iso.org/standard/69529.html), [26552:2019](https://www.iso.org/standard/43111.html), [26559:2017](https://www.iso.org/standard/43118.html), [26580:2021](https://www.iso.org/standard/43139.html) | Guides for product line architecture, variability, traceability and feature-based engineering. Apply as shared assets and selections are designed. | Q1 Q4 V1 |
| [ISO/IEC 26554:2018](https://www.iso.org/standard/43113.html), [26560:2019](https://www.iso.org/standard/43119.html), [26564:2022](https://www.iso.org/standard/43123.html) | Guides for family testing, product management and measurement as assemblies are qualified. | Q2 Q3 V1 |
| [ISO/IEC 27701:2025](https://www.iso.org/standard/27701) | Conditional on processing personal information, including in development tools and evidence. | DP1 S1 A1 |
| [ISO/IEC 27035-1:2023](https://www.iso.org/standard/78973.html) | Guide for incident management, including suspected disclosure during development. | S1 O1 Q3 |
| [ISO 22301:2019](https://www.iso.org/standard/22301) and [ISO/IEC 20000-1:2018](https://www.iso.org/standard/70636.html) | Conditional on continuity and service commitments. Start recovery evidence when state becomes durable. | O1 S4 |

## Verification record

For each proposed reliance on an external requirement, allocate a separate row per provision in the authorised record system. Link its ID from the work evidence. Reuse the checked mapping across consumers while scope, version and evidence remain valid.

```text
Standard / edition / amendments / clause ID / issuer link / date checked
Authorised access reference / permitted uses / human reviewer / AI permission checked separately
Applicable scope or exclusion with reason / local ID / approved Governance control and revision
Dotmac requirement in our own words / enforcement point / pass condition / negative case
Candidate and immutable evidence reference / owner / attestation / different human verifier
Status / gap or Issue / action owner / due date / decision authority / review or expiry trigger
```

Start with **metadata only**. Move to **source reviewed** after authorised inspection and scope review, then **mapped** after approval of the interpretation. Record effectiveness separately for the specific candidate and period as verified, failed or unverified. Record exclusions with justification and authority. Reassess on changes to the source, risk, consumer, tool, scope or evidence validity.

Consult [ISO copyright](https://www.iso.org/copyright.html) and the [applicable licence](https://www.iso.org/terms-conditions-licence-agreement.html). A catalogue page establishes identity only. Check existing access first. Human reading rights alone do not authorise agent processing. Keep restricted text out of prompts, Git, logs and Knowledge. Store permitted identifiers and original interpretations only.

Governance Git owns approved controls and mappings. Controlled systems hold immutable execution and approval records. Knowledge points to those records. Issues own formal corrective actions. Michael approves organisational policy, risk acceptance and exceptions. The control owner attests and a different named human verifies effectiveness. Agents can prepare evidence and challenge code. Agent reviews cannot grant approval, accept risk or establish compliance.
