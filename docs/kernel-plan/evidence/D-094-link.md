# D-094, `link.py` (K07a): the small world against planted faults

The world is in the paper of K07a; the test is `tests/units/test_world_link.py`. It runs
in under 0.05 seconds. Each fault was planted alone in a copy of `src/`, and only the
world was run. A fault counts as noticed when the test fails by an assertion in its
call. Without a fault it passes. Python 3.12.15 and 3.13.16 gave the same result.

| Kind | Planted | Noticed |
|---|---:|---:|
| Named in the review | 4 | 4 |
| Combined kinds | 10 | 10 |
| Kept from a call before | 6 | 6 |
| A single rule | 4 | 4 |

Tried: the four of the review (a rule for `legacy.node`, the optional parent hidden or said required, the earlier reference returned), answers kept by name or target, another owner or the same owner taken, a form that lets another target or rule through.

Outside the world: declarations on a class, values through a record, kinds from outside.
