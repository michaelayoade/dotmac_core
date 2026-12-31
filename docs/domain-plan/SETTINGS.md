# Customer-managed settings

[Master principles](../../ROADMAP.md#principles-of-composability) · [Decision brief](BRIEF.md) · [Qualification](ACCEPTANCE.md)

**The customer decides which supported policy to use and when it applies.** An authorised administrator configures it for a defined scope. The software validates the configuration, applies it consistently and preserves evidence. A transaction operator cannot silently change it. Neither the software nor an agent determines when a law starts, guarantees legal compliance or treats a research finding as customer approval.

## Keep the responsibilities separate

| Responsibility | Owner and evidence |
|---|---|
| Research | Label the jurisdiction, sources and uncertainty of any local example. Use differences to find necessary inputs and counterexamples. A neutral calculation need not discover every country's law. A disputed local interpretation blocks only claims that depend on it. |
| Supported behaviours | A capability defines the typed choices it understands and their constraints. Applications select compatible versions. The pure library takes only the explicit inputs it needs. Keep country lists, statutory dates, tax rates and seeded legal defaults out of reusable code and test oracles. |
| Setup | The authorised customer administrator selects the relevant scope, supported policy, values, event or date basis, effective period and applicable rounding rules. A customer decides applicability with its advisers. Explicitly review any optional imported template before activation. |
| Configuration lifecycle | The owning capability validates permissions, tenant and entity scope, required values, compatible choices, interval boundaries and conflicts. Preview affected examples. Record who activated each version and when. Preserve used versions. A change creates a new version. Prohibit untrusted code and rule text execution. |
| Execution | Resolve authorised facts against the customer's configuration for the relevant event. Require an unambiguous result for each required component. Where combinations are supported, define composition and ordering explicitly. Do not silently apply a different tenant, rate, jurisdiction, server date or prior version. |
| History | Retain the original facts, scoped identifiers, configuration versions, applied components, rounding and outcomes with appropriate access controls. Consumers use the recorded determination. Reprints and retries preserve it. Late changes require a separately authorised correction with an audit trail. |

Missing configuration, explicit exemption and a configured zero rate are distinct. Refuse a decision when required scope, event or settings are missing, ambiguous or unsupported. A customer cannot configure away identity, access control, audit, balanced invariants or transaction safety. Unsupported new behaviour needs a reviewed extension. Do not design a universal rules engine.

## Tax example for future acceptance

These are invented test settings. They describe a possible consumer, with no assignment to build a tax module or a dated lookup library. Use this division of work even if one product handles all three steps.

1. Customer setup supplies an effective schedule and event basis. The configuration owner resolves a version against the supplied event and scope. It never looks up statutory commencement.
2. A pure operation receives the resolved parameters, including the base and rounding choices it actually uses. It does not receive a country, tenant or date merely to calculate a percentage.
3. The owning capability records the determination once. An invoice, API, export or report reuses it without computing another answer.

For this fixture only, use one exclusive percentage on a base of 1,000 units. The interval includes the start and excludes the end. Both tenants use the same synthetic scope and currency.

| Case | Input | Required observation |
|---|---|---|
| A | Tenant A sets version P1 to 8% from 1 April 2030 until 1 May. Event on 30 April. | 80 units, citing A and P1. |
| B | Event on 1 May with no successor configured. | Explicit missing-policy result. No posting and no statutory or last-known fallback. |
| C | A activates P2 at 11% beginning 1 May. Repeat a new transaction on 1 May. | 110 units on the same software build. A retry of the original April posting still uses its recorded 80. |
| D | Tenant B sets a different policy at 5% for the same event and scope. | 50 units under B. A's settings and results never enter B's decision. |
| E | Insert an overlapping version of the same exclusive policy or attempt a rate override without authority. | Refuse the change. Preserve the active version and recorded results. |
| F | Change only the interface language, or send the same request through another caller. | Identical determination, authority checks and effect count. |

An independent reviewer should change a date and a rate without changing a package, then try a wrong implementation using a built-in rate or the previous version after expiry. The tests must reject both. Apply the same distinction to calendars, asset valuation, payroll, fees, approvals and network allocation.
