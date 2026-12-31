# D-094 · `declared` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_declared.py`.

Faults were planted one at a time in a copy of `src/`, the worlds of the row run on it, on
Python 3.12.15 and 3.13.16. Without a fault every test passes; each fault counted as
noticed failed by an assertion.

Planted here, 3: combination 1, item skipped 1, remembered 1. The row in all: 39 planted, 39 noticed (3 survivors of the review and 36 more).

Outside the world: Frames of other Python implementations; a declaration reused by running a class statement again (covered by `test_first_use.py`).
