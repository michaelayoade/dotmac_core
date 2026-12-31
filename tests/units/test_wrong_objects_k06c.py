"""What ``test_wrong_objects.py`` asks that needs K06c: a description."""

from dataclasses import dataclass
from operator import eq

import pytest
from fixed import gives
from test_wrong_objects import Plain, Slotted, gone, holding

from dotmac_core.description import Constraint


@pytest.mark.parametrize("kind", [Plain, Slotted])
def test_something_gone_on_the_class_of_a_setting_is_not_looked_at(
    kind: type[object],
) -> None:
    value = holding(kind)()
    claim = gives(Constraint, "a", value).value
    assert claim is value


def test_something_gone_on_a_base_with_slots_is_not_looked_at() -> None:
    class Base:
        __slots__ = ("kept",)

    Base.extra = gone()

    @dataclass(frozen=True)
    class Value(Base):
        part: int = 1

    claim = gives(eq, gives(Constraint, "a", Value()).value, Value())
    assert claim
