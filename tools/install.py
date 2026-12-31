"""Build the package, install it alone, and load every module of it.

With a wheel and its modules as arguments, nothing is built.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING, Final

from architecture import UNITS

if TYPE_CHECKING:
    from collections.abc import Sequence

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
ours = sorted(m for m in sys.modules if m.partition(".")[0] == "dotmac_core")
print("loaded", "%d.%d.%d" % sys.version_info[:3], *ours)
print(f"installed alone, {len(names) + 1} modules load")
"""


def main(argv: Sequence[str] = ()) -> int:
    """Stop at the first step that fails."""
    given = list(argv[:1])
    modules: tuple[str, ...] = tuple(argv[1:]) or tuple(UNITS)
    with tempfile.TemporaryDirectory() as made:
        python = f"{made}/env/bin/python"
        wheels = f"{made}/dist"
        offline = ["--no-index", "--find-links", wheels, "dotmac-core"]
        build = [("uv", "build", "-q", "--wheel", "-o", wheels)]
        if given:  # the file as it is, not built again
            build.clear()
            offline = ["--no-index", str(Path(given[0]).resolve())]
        steps: tuple[tuple[str, ...], ...] = (
            *build,
            ("uv", "venv", "-q", "--python", sys.executable, f"{made}/env"),
            ("uv", "pip", "install", "-q", "--python", python, *offline),
            (python, "-I", "-c", LOAD, *modules),
        )
        for step in steps:
            done = subprocess.run(step, cwd=ROOT, check=False)
            if done.returncode:
                return done.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
