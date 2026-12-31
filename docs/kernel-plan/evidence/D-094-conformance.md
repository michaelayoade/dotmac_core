# D-094 · `conformance` (K05.1c)

World and size: the paper of the row. Test: `tests/units/test_world_conformance.py`.

Faults were planted one at a time in a copy of `src/`, the worlds of the row run on it, on
Python 3.12.15 and 3.13.16. Without a fault every test passes; each fault counted as
noticed failed by an assertion.

Planted here, 10: item skipped 7, remembered 1, combination 2. The row in all: 24 planted, 24 noticed (3 survivors and 21 more).

Outside the world: Values nested deeper than one part, sets and tuples as value types (`test_conformance.py`); the order of the lines.
