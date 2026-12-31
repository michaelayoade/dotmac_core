# D-094 · `doctype` (K06a)

World and size: the paper of the row. Test: `tests/units/test_world_doctype.py`.

Faults were planted one at a time in a copy of `src/`, the worlds of the row run on it, on
Python 3.12.15 and 3.13.16. Without a fault every test passes; each fault counted as
noticed failed by an assertion.

Planted here, 21: item skipped 5, combination 11, two authors 2, remembered 3. The row in all: 21 planted, 21 noticed (4 survivors and 17 more).

Outside the world: Which of two broken rules is told first: `doctype.py:149`, a change of which of two errors comes first, passes. No paper names that order. Also forged classes and `copy.replace`.
