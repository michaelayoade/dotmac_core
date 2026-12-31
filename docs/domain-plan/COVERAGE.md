# Domain coverage and dependencies

[Master roadmap](../../ROADMAP.md) · [Assignments](WORK.md#the-next-four) · [Governing sources](README.md#sources-to-investigate) · [Decision brief](BRIEF.md) · [Qualification](ACCEPTANCE.md)

Use this map to decide what question to investigate next. Only the work queue assigns agents. Each row below describes a question or a family of questions. It does not imply a new package, approval to implement or a claim of conformance. Never derive an answer from a previous application.

## Authorised scope at the planning baseline

| Question | Smallest decision to isolate | What to keep separate | Handoff |
|---|---|---|---|
| CAL-01 · Month arithmetic | Month length, moving between months and placing a day under an explicit policy | Recurrence expansion, payment policy, holidays and scheduling | Locally qualified. Use the exact report in `dotmac_domain/docs/evidence/CAL-01.md`. A caller must select and explain its policy. |
| AMT-01 · Amounts | Which facts determine precision, scale and rounding, and at what stage? | A currency code list does not choose a settlement or tax policy. Distinguish representation, arithmetic and timing. | Show a case where totals differ by rounding stage. Identify the contract other calculations would need. |
| NET-01 · Addressing | Which facts about an address, prefix and family determine membership? | Operator policy, role eligibility, inventory, reservations and device configuration | Demonstrate boundary addresses, incompatible families and the same address in different roles. Check the standard library before proposing another implementation. |
| TAX-01 · Tax calculation | Which arithmetic is invariant under a change of rate or effective period? | Jurisdiction, legal interpretation, reporting and payment | Record authorities and effective dates. Refer disputed applicability to a qualified person. Verify any arithmetic dependency on AMT-01 before binding it. |
| AST-01 · Asset values | Which prior facts affect the allocation of a loss or recovery? | Reporting framework, adopted method, ledger entries and the asset register | Check permitted access first. Record an access block where needed. Do not infer requirements from a title or a secondary account. |

All four new discoveries may progress independently. TAX-01 and AST-01 do not have to wait for an amount implementation to research their rules. If either needs a particular scale or rounding contract, name that dependency in its specification and qualify against the exact version used. Do not import a sibling's private code.

## Candidate investigations beyond the queue

These families cover the current [reference list](README.md#sources-to-investigate) and likely combinations. Read the list as prompts. Require a named consumer, a material decision and a distinct failure case before adding a row. Prefer an existing verified facility when it already answers the question.

| Family | First discriminating question | Potential dependencies to verify | Caller or module responsibility |
|---|---|---|---|
| Calendar, time and recurrence | What happens to a generated occurrence at a missing local time? | Calendar operation, recurrence profile, explicit time-zone data version | Scheduling, reminders and business-day selection |
| Units, measurement and geography | Which conversions preserve dimensions? When is a code valid in a dated code set? | Declared units, exact arithmetic, code-set edition | Location ownership, addresses and data updates |
| Banking and payments | Which inputs are malformed under a chosen message profile? Which amount precision applies? | Format edition, currency data, AMT-01 if needed | Credentials, provider calls, reconciliation state and settlement |
| Accounting and reporting | Which input facts suffice to check balance or translate an amount under a specified policy? | Approved framework, currency and rounding contracts | Authorised posting, accounts, period locks and reports |
| Revenue, asset methods and financial instruments | Which dates, allocations and earlier balances affect the result under the selected framework? | Authorised texts, calendar, amount and allocation rules as needed | Agreements, valuation books, journals and approvals |
| Usage, subscriptions and rating | What does a stated unit and interval imply when there is a partial period? | Units, time basis, price and rounding policies | Plan selection, usage collection and invoicing |
| Networks and telecommunications | Which identifiers and topology combinations are valid for a specified technology profile? | NET-01 where applicable, technology-specific standards | Allocation, inventory, provisioning and observation |
| Processes and decisions | Does an interchange format specify execution semantics or only a representation? | Adopted profile and explicit decision table | Permissions, lifecycle enforcement and orchestration stay with their established owners |
| Education | Which response is valid under the selected assessment profile? | Edition, profile and conformance examples | Enrolment, attempts, grading authority and publication |

## Rules for expanding the map

1. State the outcome and the smallest example where two plausible answers differ. Verify scope and permitted access in `dotmac_standards`. Add missing catalogue entries and the `used_by` link for relied-on sources. Distinguish inspected candidates from provisions used in a claim.
2. Give the question one stable ID in the queue. List research dependencies separately from required implementation artifacts. Design a directed graph of public contracts. A cycle calls for a review of ownership and input facts.
3. Complete discovery with a reviewed disposition. Build a pure library, use an existing facility, leave a choice to a caller, retire the proposal or record the precise blocker. Keep unresolved work visible without manufacturing implementation rows.
4. For a library, proceed through S, T, I and Q. Attach the exact proof to its ID. For a later consumer, test how it supplies facts and handles each answer. Repeat internal proofs only for invalidated evidence.
5. Treat each new edition or semantic change as an impact review. Use the catalogue's affected list and the requirements-to-tests map. Preserve prior version decisions and identify the consumers that must be requalified.
