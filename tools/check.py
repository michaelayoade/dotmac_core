"""Run every check, side by side. The one command for a person and for CI."""

from __future__ import annotations

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Final

ROOT: Final = Path(__file__).resolve().parent.parent
PYTHON: Final = (sys.executable, "-m")
CHECKS: Final[dict[str, tuple[tuple[str, ...], ...]]] = {
    "format": ((*PYTHON, "ruff", "format", "--check", "."),),
    "lint": ((*PYTHON, "ruff", "check", "."),),
    "mypy": ((*PYTHON, "mypy", "src", "tests/typing_accepted.py"),),
    "pyright": ((*PYTHON, "pyright", "src", "tests/typing_accepted.py"),),
    "architecture": ((sys.executable, "tools/architecture.py"),),
    "install": ((sys.executable, "tools/install.py"),),
    "enforcement": ((*PYTHON, "pytest", "-q", "tests/test_enforcement.py"),),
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


def main() -> int:
    """Run them all and show what failed."""
    with ThreadPoolExecutor() as pool:
        results = list(pool.map(run, CHECKS))
    for name, passed, said in results:
        last = said.strip().splitlines()[-1] if said.strip() else ""
        print(f"{'pass' if passed else 'FAIL'}  {name:13}{last if passed else ''}")
        if not passed:
            print(said)
    return not all(passed for _, passed, _ in results)


if __name__ == "__main__":
    sys.exit(main())
