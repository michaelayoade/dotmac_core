# CAL-01 · What happens when a month has no 31st?

**Archived example.** This records a previous research approach. It is excluded from domain research, specification, tests and qualification. All proposed examples, tasks and signatures below are inactive. Use the [current assignment](WORK.md#first-assignment).

## Follow one decision

An agreement names the 31st. February 2026 has only 28 days. A caller needs to place the requested day in February and then March. Carrying February's shortened day forward can shift every later period. The caller also has to decide what an impossible date means for its operation.

| ID | Historical evidence | What it can tell us |
|---|---|---|
| E1 | Sub `c7707880232c` · `app/services/billing/cadence.py` · `_add_months`, `_align_start`, `_nth_interval` | The anniversary calculation deliberately refers back to the original anchor. Fixed-day alignment also has a separate previous-month calculation. |
| E2 | Same Sub revision · `tests/test_billing_cadence.py` · lines 96–117 | The anniversary examples expect 28 February and then 31 March. The strict example expects a refusal. |
| E3 | Starter `83cf190081df` · `packages/dotmac-subscriptions/src/dotmac_subscriptions/cadence.py` · `_anchor_date`, `_align_start`, `_nth_interval` | The port names Sub `27c76aaeebb7` as its source. It computes the previous fixed anchor from the declared day. |
| E4 | Same Starter revision · `tests/unit/test_subscriptions_cadence.py` · lines 92–115 and 301–319 | The anniversary tests share an origin with Sub. An additional fixed-day example expects the interval from 31 January to 28 February. |

Retrieve the scoped Knowledge record `sub-s4-cadence-census-2026-08-29` for historical context. Establish applicability and find the decision owner before assigning authority. Test names and enum labels alone do not establish intent.

## Counterexample for the reviewer

Take a local reference date of **15 February 2026**, fixed day **31**, monthly cadence and a policy that clamps to the month's last day. February's boundary is still ahead. Which January date starts the current period?

| Path read | Derivation | Predicted start |
|---|---|---|
| Sub E1 | Clamp to 28 February, then move that day back a month | 28 January |
| Starter E3 | Resolve the original 31 separately in January | 31 January |

Both algorithms can pass the ordinary anniversary example. Only the fixed-day example separates these paths. Ask whether the contract preserves the nominated day across short months in both directions. Identify the affected agreements and any intentional historical difference. Do not assume that the newer outcome wins or change any existing dates.

## A possible smaller operation

**Proposed**, subject to decision review. Given one target calendar month, the nominated day and an explicit policy, return a calendar date or a typed reason that no such date can be placed. The input day is the original declaration. The caller supplies each target month. The calculation has no knowledge of agreements, invoices, periods, time zones or money.

```python
def place_day(
    year: int, month: int, requested_day: int, policy: ShortMonthPolicy
) -> date | DayFault: ...
```

This sketch leaves exact fault types, validation order and supported bounds for specification review. Distinguish invalid input from a valid day that is absent in a particular month.

| Case | Proposed inputs | Candidate answer and independent reason |
|---|---|---|
| C1 | January 2026, day 31, clamp | 31 January. That day exists. |
| C2 | February 2026, day 31, clamp | 28 February. This is a common year. |
| C3 | March 2026, day 31, clamp, after C2 | 31 March. Resolving another month cannot change the input day. |
| C4 | February 2028, day 31, clamp | 29 February. The leap year changes the final day. |
| C5 | February 2026, day 31, strict | A typed missing-day outcome. The caller decides whether to refuse, skip or reschedule. |
| C6 | January 2026, day 0 or 32, either policy | Invalid requested day. Clamping must never repair an invalid declaration. |

Challenge C4 with 2100 and 2000. Challenge C3 by reordering calls. Check a valid 28th under both policies. For any success the date belongs to the requested month and a valid existing day is unchanged.

**Boundary test.** The strict setting in the old code includes the word “skip”, yet the tested anniversary operation refuses the request. The pure operation can report a missing day without choosing what the caller does next. A module test must separately verify that the caller passes the original day, maps the outcome correctly and takes no unintended action. A pure function passing C1–C6 cannot establish those guarantees.
