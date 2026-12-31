"""The signature questions that are asked of every row's table of public calls."""

from importlib import import_module
from operator import eq
from types import ModuleType

import pytest
import row_k11a
import row_k11b
from fixed import gives
from rows import how, public

#: A row adds its table here.
ROWS = (row_k11a, row_k11b)


@pytest.mark.parametrize("row", ROWS)
def test_the_public_names(row: ModuleType) -> None:
    got = gives(public, gives(import_module, row.MODULE))
    assert got == row.MEMBERS


@pytest.mark.parametrize("row", ROWS)
def test_how_each_is_called(row: ModuleType) -> None:
    calls = gives(row.right, gives(row.world))
    got = {name: gives(how, call) for name, (call, _) in calls.items()}
    assert got == row.HOW


@pytest.mark.parametrize("row", ROWS)
def test_by_name_by_place_and_with_the_least(row: ModuleType) -> None:
    for name, (call, right) in gives(row.right, gives(row.world)).items():
        written = row.HOW[name].split()
        assert len(written) == len(right), name
        by_place = [one for one in right if f"*{one}" not in row.HOW[name]]
        by_name = {key: one for key, one in right.items() if key not in by_place}
        least = {
            key: one
            for key, one in right.items()
            if not any(part.strip("*/") == f"{key}=" for part in written)
        }
        whole = gives(call, **right)
        again = gives(call, *(right[key] for key in by_place), **by_name)
        same = gives(eq, again, whole)
        assert same, name
        gives(call, **least)
