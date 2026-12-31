"""A right use of the program is a claim of the test: no other road ends a run."""

from pathlib import Path

import pytest
from calls_inside import calls_outside

HERE = Path(__file__).parent
#: The trial looks at the files of registry.py; a row adds its own here.
FILES = (
    "test_registry.py",
    "test_world_registry.py",
    "row_k08a.py",
    "rows.py",
    "test_rows.py",
)


@pytest.mark.parametrize("name", FILES)
def test_every_call_of_the_program_is_a_claim(name: str) -> None:
    assert calls_outside(HERE / name) == []


def test_what_the_check_refuses(tmp_path: Path) -> None:
    source = """\
import pytest
from dotmac_core.registry import Registry

MADE = Registry(())
LATE = gives(Registry, ())


@pytest.mark.parametrize("one", [Registry(())])
def test_one(one, two=Registry(())):
    Registry(())
    gives(Registry, (Registry(()),))
    said(lambda: Registry(()))
    gives(Registry, ()).find("a.b")
    with pytest.raises(ValueError):
        Registry(())
    kept = lambda: Registry(())


@pytest.fixture
def held():
    return gives(Registry, ())


def made():
    return Registry(())


def test_two():
    gives(made)
"""
    path = tmp_path / "test_sample.py"
    path.write_text(source, encoding="utf-8")
    lines = [int(one.split(":")[1]) for one in calls_outside(path)]
    assert lines == [4, 5, 8, 9, 10, 11, 13, 16, 21]
