"""The questions that are asked of every row's table of public calls."""

from importlib import import_module
from operator import eq
from pkgutil import iter_modules
from types import ModuleType

import pytest
import row_k05_conformance
import row_k05_data
import row_k05_kinds
from fixed import gives
from rows import how, public

import dotmac_core

#: A row adds its table here.
ROWS = (row_k05_conformance, row_k05_kinds, *row_k05_data.ROWS)


#: Modules of rows whose tables are not joined here yet. The list only gets shorter.
WAITING = frozenset(
    {
        "actor",
        "context",
        "description",
        "doctype",
        "lifecycle",
        "link",
        "registry",
        "snapshot",
    }
)


def test_no_public_module_is_without_a_table() -> None:
    modules = {
        one.name
        for one in iter_modules(dotmac_core.__path__)
        if not one.name.startswith("_")
    }
    tabled = {row.MODULE.removeprefix("dotmac_core.") for row in ROWS}
    without = modules - tabled
    assert without == WAITING


@pytest.mark.parametrize("row", ROWS)
def test_the_public_names(row: ModuleType) -> None:
    assert public(import_module(row.MODULE)) == row.MEMBERS


@pytest.mark.parametrize("row", ROWS)
def test_how_each_is_called(row: ModuleType) -> None:
    calls = row.right(row.world())
    assert {name: how(call) for name, (call, _) in calls.items()} == row.HOW


@pytest.mark.parametrize("row", ROWS)
def test_by_name_by_place_and_with_the_least(row: ModuleType) -> None:
    for name, (call, right) in row.right(row.world()).items():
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
        answer = gives(call, *(right[key] for key in by_place), **by_name)
        same = gives(eq, answer, whole)
        assert same, name
        gives(call, **least)
