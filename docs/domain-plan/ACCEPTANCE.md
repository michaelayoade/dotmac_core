# Acceptance for an independent domain library

Use this after the [decision brief](BRIEF.md). Match the rigour of the [Kernel workflow](../kernel-plan/DELIVERY.md) while keeping the library's checks, evidence and versioning independent. No Kernel installation, repository checkout or running service may be needed to build, type-check or exercise the library. This is a specification for future checks. The Kernel runner does not enforce them.

Select applicable [P1 quality and security checks](../assurance/README.md) before implementation. Put the risk, source permissions, exclusions and results in the existing domain record. A discovery-only decision needs its source and review evidence. Package and release checks apply when those decisions are due. Keep the library and its runner independent of this checkout.

## T · Prove the tests can reject a mistake

For configurable choices, demonstrate two administrator-approved settings on the same build, an unauthorised edit, a missing setting and historical replay at the owning boundary. Use [synthetic settings](SETTINGS.md#tax-example-for-future-acceptance). A pure calculation test requires only the explicit values it consumes. A generic answer must survive a change in the jurisdiction example while its actual inputs stay fixed.

Verify the [declared jurisdiction](BRIEF.md#domain-and-jurisdiction) at the boundary that selects policy. Hold the transaction fixed and change only the applicable jurisdiction or effective date. Check the correct policy identity on both sides of a change, even if the numbers coincide. For example, a request scoped to the UK with only a Nigerian federal policy available must produce no tax decision. Refuse missing, ambiguous, mismatched or unsupported scope without applying a fallback. Include a deliberate fallback to the wrong rule and prove the test detects it. Keep jurisdiction-independent operations free of unnecessary geographic inputs.

1. Before implementation, map the approved provisions and named policies to observable outcomes and typed refusals. Derive fresh tests from primary sources and hand calculations. Include an independently derived boundary case beyond the published examples. Keep earlier application code, tests, fixtures and outputs out of the exercise.
2. Record the command, test ID, expected failure and actual assertion on the baseline or minimal typed stub. If behaviour already exists, demonstrate a passing baseline and a deliberate wrong variant caught by the intended assertion. An import error, crash, missing tool, timeout or empty collection proves nothing.
3. Reproduce applicable published test vectors faithfully and cite the edition and clause. Distinguish informative examples from mandatory requirements. Where no vectors exist, derive cases independently from each applicable provision. Test policy options separately and verify that changing policy preserves all shared invariants. An unexplained conflict with a governing requirement blocks acceptance.
4. Have the reviewer challenge at least one expected result before seeing the implementation. Do not derive the expected value from the same helper, algorithm or fixture generator as production.

## I · Build and iterate

Implement the smallest contract in the assigned domain workspace. During edits run affected tests, both strict type checkers and boundary checks. Expand to affected consumers when a public contract changes. Never weaken a gate, exclude a difficult path or bless a new expected result because the code produced it. Full coverage is a qualification requirement. Keep feedback focused during iteration.

## Q · Qualify the integrated candidate

The package must supply a locked, reproducible check command and executable negative controls. The coordinator records the exact commands for that workspace before the first build. Verify the following for the candidate. A missing runner or required suite blocks qualification.

| Gate | Required demonstration | Deliberate failure to detect |
|---|---|---|
| Q1 · Decision | Every promised outcome and fault has an approved rule, an independent example and a test. Each rule names its source, version and clause, or says that it lies outside every standard. Conformance examples of the standards pass; a permitted variation is a named policy. Nothing claims conformity with a text that nobody read. Review decisions hidden in defaults and branches. | Swap two policies or change a tie-break. The discriminating case fails. |
| Q2 · Types | Strict mypy and Pyright over public and internal code and a separately installed consumer. Ship `py.typed`. Assert exact inferred success and fault types, exhaustive handling and expected diagnostics for each invalid call. No untyped escapes or suppressions. | Supply a wrong unit or policy type and omit a required argument. Both checkers reject each statically expressible mistake for the expected reason. |
| Q3 · Behaviour | Boundaries, invalid inputs, error precedence, deterministic replay, immutability, invariant and regression cases. Reject invalid data through the agreed typed contract. Document programmer errors separately. | Exercise an off-by-one limit, wrong sign, accidental input mutation or loss of the original anchor. Verify no partial result escapes. |
| Q4 · Independence | Inspect wheel contents, metadata, transitive dependencies, import graph including initialisers and runtime calls. Install in a fresh environment outside the checkout without either Kernel, apps, web stack, workers or database. Run a consumer with no path injection. | Introduce a forbidden import through another file or a hidden dependency on local state. Show the check fails. Vary relevant ambient settings and call order, with identical explicit inputs. |
| Q5 · Enforcement | Format, lint, full collection, all applicable source statements and branches covered at 100%, every meaningful deliberate fault detected. Exercise rule-specific mutations and verify that missing tests or a disabled generator fail the gate. | A surviving mutation, missing test ID, empty fault set, unexpected skip, suppression or reduced threshold fails qualification. |
| Q6 · Independent use and review | Test the built wheel on each supported Python version, initially 3.12 and 3.13. Two distinct calling contexts use only public names. The second can be synthetic. Verify the first still works unchanged. Independent review of the exact candidate and unresolved findings. | A caller needs a private helper, another caller's configuration leaks or a source checkout masks a missing wheel file. |

Record generated, detected, surviving, invalid and equivalent mutations separately. Only a relevant assertion or specified diagnostic counts as detection. Require a written justification and independent verification for any excluded equivalent or invalid mutation. Never count a broken run as a kill. Use focused property tests for material invariants, with reproducible seeds and minimal failing inputs. Examples include conservation of allocated units, reversibility where promised and preservation of a declared anchor.

### Findings and changes

Apply the [severity and review rules](../kernel-plan/DELIVERY.md#classify-findings-before-repair). Record a confirmed finding immediately. Separate rule ambiguity, implementation defect, incorrect expectation, type failure, boundary leak and infrastructure failure. Severity sets urgency. Any broken compulsory guarantee blocks its row.

- For a decision conflict, return the disputed rule to the decision authority. For code defects, reproduce first, repair and verify independently. For a bad test, document the correct expectation and have it independently checked. For infrastructure failure, restore the check and rerun it.
- Reopen any invalidated acceptance and only the downstream guarantees that rely on it. Track whether the fault escaped acceptance or came from a repair. Escalate repeated review failures after three rounds. Keep unrelated work moving.
- Reuse qualifying evidence only for identical revisions, artifacts, locks, interpreters, configuration and applicable case sets. Run full qualification once on the integrated candidate. Subsequent module work tests mapping, policy selection, permissions, state and effects at its boundary without duplicating internal proofs.
- Treat changed meaning, rounding, effective dates and fault semantics as contract changes even when signatures are unchanged. Record version impact, replay of earlier results and consumer changes. Release, migration and product integration require their own decisions.

## Handoff record

Follow the [P1 knowledge workflow](../engineering/KNOWLEDGE.md) in this handoff. A pending Knowledge update alone does not change the technical verdict. Missing required evidence still blocks the affected claim.

Use the [operating model](../engineering/README.md#when-to-involve-specialists) for public usability. Include the pre-code prediction and challenge reference. When qualifying a public change, record whether the independent consumer could complete the task, observe a misuse diagnostic and recover using public guidance.

Keep a versioned evidence report and a defect register in the assigned domain workspace. Link both from the queue. Use this minimum record.

```text
ID / phase / approved brief revision / decision authority / reviewer
Roadmap principles / invariant versus customer choice / effect of a settings change
P1 IDs / risks and exclusions / evidence references / status and next trigger
Source and candidate revisions / lock and wheel hashes / supported versions
Source, edition and clause or approved policy ID -> rule -> case -> test -> result
Domain / rule scope / jurisdiction and authority where applicable / governing event and effective period
Comparisons, justified exclusions, unresolved applicability and independent verification
Red command and intended failure / green commands and actual results
Strict checker diagnostics / boundary controls / isolated consumer results
Collected tests / statements and branches / mutations by outcome and exclusions
Finding ID / class / severity / blocked guarantees / original or repair-induced
Reproduction / fix revision / regression / reviewer verification / status
Fresh counterexample / dissent and resolution / evidence reused and why
Reusable lesson applied or captured / saved slug and version or pending update owner / next comparable check
Verdict, scope and date / affected consumers / reopen conditions / next owner
```

Qualification requires every applicable gate, independent sign-off and zero open blocking issues. Distinguish locally qualified, hosted checks verified, release authorised and integrated into a module. None implies the next.
