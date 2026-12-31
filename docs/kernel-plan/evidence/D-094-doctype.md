# D-094 · `doctype` (K06a)

World and size: the paper of the row. Test: `tests/units/test_world_doctype.py`.

Faults were planted one at a time in a copy of `src/`, the worlds of the row run on it, on
Python 3.12.15 and 3.13.16. Without a fault every test passes; each fault counted as
noticed failed by an assertion.

Planted here, 21: item skipped 5, combination 11, two authors 2, remembered 3. The row in all: 21 planted, 21 noticed (4 survivors and 17 more).

Which of two broken rules of one definition is told first isn't promised (CP07). So the
review's change at `doctype.py:149`, which only swaps that order, is no fault.

Outside the world: forged classes and `copy.replace`.
