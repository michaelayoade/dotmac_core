# D-094, `lifecycle.py` (K15a): the small world against planted faults

The world is in the paper of K15a; the test is `tests/units/test_world_lifecycle.py`. It runs
in under 0.05 seconds. Each fault was planted alone in a copy of `src/`, and only the
world was run. A fault counts as noticed when the test fails by an assertion in its
call. Without a fault it passes. Python 3.12.15 and 3.13.16 gave the same result.

| Kind | Planted | Noticed |
|---|---:|---:|
| Named in the review | 2 | 2 |
| One item of several | 7 | 7 |
| Kept from a call before | 3 | 3 |
| Combined kinds | 8 | 8 |
| A single rule | 5 | 5 |

Tried: a move to itself that needs nothing and the missing needs sorted (both of the review), only some needs or moves judged, needs or answers remembered, a code that leaves twice, one end unjudged, a wrong start or state field.

Outside the world: a class built on `Lifecycle`.
