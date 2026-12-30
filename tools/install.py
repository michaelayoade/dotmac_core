"""Build the package, install it alone, and load every module of it."""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Final

from architecture import UNITS

ROOT: Final = Path(__file__).resolve().parent.parent

#: Runs in the empty environment: every module loads, and nothing foreign is there.
LOAD: Final = """
import importlib, importlib.metadata, importlib.resources, pkgutil, sys
import dotmac_core
names = [m.name for m in pkgutil.walk_packages(dotmac_core.__path__, "dotmac_core.")]
expected = set(sys.argv[1:])
assert {"dotmac_core", *names} == expected, expected ^ {"dotmac_core", *names}
assert importlib.resources.files("dotmac_core").joinpath("py.typed").is_file()
for name in names:
    importlib.import_module(name)
installed = sorted(d.name for d in importlib.metadata.distributions())
foreign = {m.partition(".")[0] for m in sys.modules} - sys.stdlib_module_names
foreign -= {"dotmac_core", "__main__"}
foreign = {m for m in foreign if not m.startswith("_")}
assert installed == ["dotmac-core"], installed
assert not foreign, foreign
print(f"installed alone, {len(names) + 1} modules load")
"""


def main() -> int:
    """Stop at the first step that fails."""
    with tempfile.TemporaryDirectory() as made:
        python = f"{made}/env/bin/python"
        wheels = f"{made}/dist"
        offline = ("--no-index", "--find-links", wheels, "dotmac-core")
        steps = (
            ("uv", "build", "-q", "--wheel", "-o", wheels),
            ("uv", "venv", "-q", "--python", sys.executable, f"{made}/env"),
            ("uv", "pip", "install", "-q", "--python", python, *offline),
            (python, "-I", "-c", LOAD, *UNITS),
        )
        for step in steps:
            done = subprocess.run(step, cwd=ROOT, check=False)
            if done.returncode:
                return done.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
