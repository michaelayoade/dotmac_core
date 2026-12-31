# D-094 · `same` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_same.py`.

Faults were planted one at a time in a copy of `src/`, the worlds of the row run on it, on
Python 3.12.15 and 3.13.16. Without a fault every test passes; each fault counted as
noticed failed by an assertion.

Planted here, 7: item skipped 4, combination 2, remembered 1. The row in all: 39 planted, 39 noticed (3 survivors of the review and 36 more).

Outside the world: Cycles other than a data class holding itself; values deeper than three; types other than int, str, bytes and two classes of one name inside brackets; `Annotated` and other notes.
