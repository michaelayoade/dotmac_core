"""After each refusal of a graph, the application's graphs are made again as before.

K08b: a graph is there in whole or not at all, and the registry and the structures stay
what they were. `app.py` shows that an earlier graph stays and that the corrected
declaration is accepted; this shows that the application's own declarations still give
the same graphs. Written down before the first run: 8 links and nothing inactive with
every feature there; 7 links and 1 inactive without the one that is left out.

Run `python recovery.py` from this folder, as `app.py`.
"""

from collections.abc import Callable

import refusals
from common import STRUCTURES, contents, expect
from dotmac_core.graph import Graph
from dotmac_core.registry import Registry
from outside_catalogue.assembly import HERE

# The refusals that `Graph` makes: all but `conflicting-moves` and `twice-there`.
REFUSALS: tuple[tuple[str, Callable[[Graph], None]], ...] = (
    ("two-owners", refusals.refuse_two_owners),
    ("owner-circle", refusals.refuse_owner_circle),
    ("unknown-target", refusals.refuse_unknown_target),
    ("wrong-revision", refusals.refuse_wrong_revision),
    ("not-there", refusals.refuse_not_there),
    ("other-class", refusals.refuse_other_class),
    ("dangling-way-back", refusals.refuse_dangling_way_back),
    ("required-left-out", refusals.refuse_required_left_out),
    ("default-left-out", refusals.refuse_default_left_out),
    ("same-way-back", refusals.refuse_same_way_back),
    ("two-ways-back", refusals.refuse_two_ways_back),
    ("way-back-is-field", refusals.refuse_way_back_is_field),
    ("hidden-reference", refusals.refuse_hidden_reference),
)


def full() -> Graph:
    return Graph(HERE, STRUCTURES)


def without() -> Graph:
    return Graph(Registry(refusals.WITHOUT), STRUCTURES, may_be_absent=refusals.ABSENT)


def main() -> None:
    first, first_without = full(), without()
    expect((len(first.links), len(first.inactive)), (8, 0))
    expect((len(first_without.links), len(first_without.inactive)), (7, 1))
    for word, refuse in REFUSALS:
        refuse(first)
        for before, again in ((first, full()), (first_without, without())):
            expect(again, before)
            expect(contents(again), contents(before))
        print(f"recovered {word}")


if __name__ == "__main__":
    main()
