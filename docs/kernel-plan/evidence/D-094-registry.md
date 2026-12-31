# D-094, `registry.py` (K08a): the small world against planted faults

The world is in the paper of K08a; the test is `tests/units/test_world_registry.py`. It runs
in under 0.05 seconds. Each fault was planted alone in a copy of `src/`, and only the
world was run. A fault counts as noticed when the test fails by an assertion in its
call. Without a fault it passes. Python 3.12.15 and 3.13.16 gave the same result.

| Kind | Planted | Noticed |
|---|---:|---:|
| Named in the review | 2 | 2 |
| One item of several | 7 | 7 |
| Kept from a call before | 4 | 4 |
| Combined kinds | 6 | 6 |
| A single rule | 2 | 2 |

Tried: the two of the review (the middle owner unchecked, the classes forgotten at an empty owner), only some items or owners judged, a class or key kept between calls or registries, a doubled key or class let through in one combination.

Outside the world: two faults of one owner and key, whose order the paper doesn't name.
