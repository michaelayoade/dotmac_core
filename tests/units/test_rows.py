"""The questions that are asked of every row's table of public calls."""

from importlib import import_module
from operator import eq
from pkgutil import iter_modules
from types import ModuleType

import pytest
import row_k05_conformance
import row_k05_data
import row_k05_kinds
import row_k06a
import row_k06b
import row_k07a
import row_k08a
import row_k11a
import row_k11b
import row_k15a
from fixed import gives
from rows import heard, how, public

import dotmac_core

#: A row adds its table here.
ROWS = (
    row_k05_conformance,
    row_k05_kinds,
    *row_k05_data.ROWS,
    row_k06a,
    row_k06b,
    row_k07a,
    row_k08a,
    row_k11a,
    row_k11b,
    row_k15a,
)
#: Near misses and silence are asked for these.
NEAR = (row_k08a,)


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


@pytest.mark.parametrize("row", NEAR)
def test_what_looks_like_it(row: ModuleType) -> None:
    w = row.world()
    calls = row.right(w)
    passed = []
    for (name, part), (read, near, expected) in row.near(w).items():
        call, right = calls[name]
        assert set(near) == set(expected), (name, part)
        gives(call, **right)
        for label, bad in near.items():
            answer = read(call, **{**right, part: bad})
            if answer != expected[label]:
                passed.append((name, part, label, answer))
    assert not passed, passed


@pytest.mark.parametrize("row", NEAR)
def test_whom_each_operation_asks(row: ModuleType) -> None:
    calls, expected = row.silent()
    assert heard(calls) == expected
