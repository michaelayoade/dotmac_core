# D-094, `snapshot.py` (K06b): the small world against planted faults

The world is in the paper of K06b; the test is `tests/units/test_world_snapshot.py`. It runs
in under 0.05 seconds. Each fault was planted alone in a copy of `src/`, and only the
world was run. A fault counts as noticed when the test fails by an assertion in its
call. Without a fault it passes. Python 3.12.15 and 3.13.16 gave the same result.

| Kind | Planted | Noticed |
|---|---:|---:|
| Named in the review | 4 | 4 |
| One item of several | 2 | 2 |
| Combined kinds | 10 | 10 |
| Kept from a call before | 4 | 4 |
| A single rule | 2 | 2 |

Tried: the four of the review (the all-zero ID, the owner, the record advanced, the middle value), values of one end only, a key that only begins alike, the version or revision left out of a comparison, a record or version kept from an earlier call.

Outside the world: values of other field kinds.
