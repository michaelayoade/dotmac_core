# D-094 · `values` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_values.py`.

Faults were planted one at a time in a copy of `src/`, the worlds of the row run on it, on
Python 3.12.15 and 3.13.16. Without a fault every test passes; each fault counted as
noticed failed by an assertion.

Planted here, 5: remembered 1, combination 3, item skipped 1. The row in all: 39 planted, 39 noticed (3 survivors of the review and 36 more).

Outside the world: Classes outside the ten values; kinds that raise.
