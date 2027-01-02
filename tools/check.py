"""Run every check, side by side. The one command for a person and for CI."""

from __future__ import annotations

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import TYPE_CHECKING, Final

from origin import origin

if TYPE_CHECKING:
    from collections.abc import Sequence

ROOT: Final = Path(__file__).resolve().parent.parent
PYTHON: Final = (sys.executable, "-m")
ENFORCE: Final = (*PYTHON, "pytest", "-q", "tests/test_enforcement.py")
#: The type checkers judge for the Python that runs: they differ between versions.
VERSION: Final = f"{sys.version_info[0]}.{sys.version_info[1]}"
MYPY: Final = (*PYTHON, "mypy", "--python-version", VERSION)
PYRIGHT: Final = (*PYTHON, "pyright", "--pythonversion", VERSION)
#: Before the types: a stub or a bare ignore would answer for them.
SOURCES: Final = (sys.executable, str(Path(__file__).resolve().parent / "sources.py"))
#: The tools that import each other as ``tools.name``: one run of mypy can't
#: take them by that name and the others by their bare one.
PACKAGED: Final = ("tools/assurance.py", "tools/impact.py", "tools/readiness.py")
#: The two runs of mypy go side by side, so each has a cache of its own.
REFUSE_MYPY: Final = (*MYPY, "--cache-dir", ".mypy_cache/refuse")
TYPED: Final = (
    "tests/typing_accepted.py",
    "tests/typing_schema.py",
    "tests/typing_record.py",
    "tests/typing_doctype.py",
    "tests/typing_snapshot.py",
    "tests/typing_description.py",
    "tests/typing_link.py",
    "tests/typing_registry.py",
    "tests/typing_lifecycle.py",
    "tests/typing_external.py",
    "tests/typing_actor.py",
    "tests/typing_context.py",
    "tests/typing_structure.py",
    "tests/typing_graph.py",
    "tests/typing_assembly.py",
)
CHECKS: Final[dict[str, tuple[tuple[str, ...], ...]]] = {
    "format": ((*PYTHON, "ruff", "format", "--check", "."),),
    "lint": ((*PYTHON, "ruff", "check", "."),),
    "mypy": ((*MYPY, "--cache-dir", ".mypy_cache/check", "src", *TYPED),),
    "pyright": ((*PYRIGHT, "src", *TYPED),),
    # Every file under ``tools``, a new one too, as strictly as ``src``.
    "tool-types": (
        SOURCES,
        (
            *MYPY,
            *("--cache-dir", ".mypy_cache/tools"),
            *("--exclude", f"^({'|'.join(PACKAGED)})$"),
            "tools",
        ),
        (
            *MYPY,
            *("--cache-dir", ".mypy_cache/packaged", "--explicit-package-bases"),
            *PACKAGED,
        ),
        (*PYRIGHT, "tools"),
    ),
    "architecture": ((sys.executable, "tools/architecture.py"),),
    "declarations": (
        (
            sys.executable,
            "tools/declarations.py",
            *TYPED,
            "src/dotmac_core/actor.py",
            "src/dotmac_core/kinds.py",
            "tests/units/test_external_field.py",
            "tests/units/test_kinds.py",
            "tests/units/test_written_type.py",
            "tests/units/test_record.py",
            "tests/units/test_record_k06b.py",
            "tests/units/test_schema_extension.py",
        ),
    ),
    "outside": ((sys.executable, "tools/outside.py"),),
    "install": ((sys.executable, "tools/install.py"),),
    "refuse-mypy": ((*ENFORCE, "-k", "mypy_refuses"),),
    "refuse-pyright": ((*ENFORCE, "-k", "pyright_refuses"),),
    "refuse-rest": ((*ENFORCE, "-k", "not mypy_refuses and not pyright_refuses"),),
    "assurance": (
        (
            *PYTHON,
            "pytest",
            "-q",
            "tests/test_assurance.py",
            "tests/test_readiness.py",
            "tests/test_impact.py",
        ),
        (sys.executable, "tools/assurance.py"),
    ),
    "faults": ((sys.executable, "tools/faults.py"),),
    "tests": (
        (*PYTHON, "coverage", "run", "-m", "pytest", "-q", "tests/units"),
        (*PYTHON, "coverage", "report"),
    ),
}


def run(name: str) -> tuple[str, bool, str]:
    """Run one check; its later commands only after the earlier succeed."""
    said = ""
    for command in CHECKS[name]:
        done = subprocess.run(
            command, cwd=ROOT, capture_output=True, text=True, check=False
        )
        said += done.stdout + done.stderr
        if done.returncode:
            return name, False, said
    return name, True, said


def chosen(argv: list[str]) -> list[str] | None:
    """Give the checks to run, or nothing if an argument is no check."""
    if argv == ["--without-faults"]:
        return [name for name in CHECKS if name != "faults"]
    if any(name not in CHECKS for name in argv):
        return None
    return sorted(set(argv), key=argv.index) or list(CHECKS)


def main(argv: Sequence[str] = ()) -> int:
    """Run them all and show what failed.

    Named checks run alone, for work in progress: that is not the gate.
    ``--without-faults`` is for CI, which runs the faults in shards of their own.
    """
    args, listed = list(argv), ""
    match args:
        case ["--without-faults", "--passed", path] if not path.startswith("-"):
            args, listed = args[:1], path
        case _:
            pass
    names = chosen(args)
    if names is None:
        print(
            "usage: check.py [--without-faults [--passed FILE] | NAME...]; nothing ran"
        )
        print(f"checks: {' '.join(CHECKS)}")
        return 2
    with ThreadPoolExecutor() as pool:
        results = list(pool.map(run, names))
    for name, passed, said in results:
        last = said.strip().splitlines()[-1] if said.strip() else ""
        print(f"{'pass' if passed else 'FAIL'}  {name:15}{last if passed else ''}")
        if not passed:
            print(said)
    if listed:
        held: dict[str, object] = dict(origin())
        held["passed"] = [name for name, passed, _ in results if passed]
        Path(listed).write_text(json.dumps(held), "utf-8")
    if args:
        print(f"not the gate: only {' '.join(names)} ran")
    return not all(passed for _, passed, _ in results)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
