import os
import pkgutil
import subprocess
import sys
from importlib.resources import files
from pathlib import Path

import pytest

import dotmac_core


def test_the_package_says_that_it_is_typed() -> None:
    assert dotmac_core.__doc__
    assert files("dotmac_core").joinpath("py.typed").is_file()


@pytest.mark.parametrize(
    "name", [one.name for one in pkgutil.iter_modules(dotmac_core.__path__)]
)
def test_a_module_imports_in_a_fresh_interpreter(name: str) -> None:
    package = Path(dotmac_core.__file__).parent
    done = subprocess.run(  # noqa: S603
        [sys.executable, "-c", f"import dotmac_core.{name} as m; print(m.__file__)"],
        env={**os.environ, "PYTHONPATH": str(package.parent)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert (done.returncode, done.stdout) == (0, f"{package / name}.py\n"), done.stderr
