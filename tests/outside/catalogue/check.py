"""Both type checkers refuse exactly the marked lines of refused/, and no other.

Run from this folder, with mypy and pyright installed beside dotmac-core.
"""

import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
FILES = sorted((HERE / "refused").glob("*.py"))


def marked() -> set[tuple[str, int]]:
    return {
        (path.name, number)
        for path in FILES
        for number, line in enumerate(path.read_text().splitlines(), 1)
        if "# refused:" in line
    }


def reported(command: list[str], pattern: str) -> set[tuple[str, int]]:
    done = subprocess.run(
        command, cwd=HERE, capture_output=True, text=True, check=False
    )
    found = re.findall(pattern, done.stdout, re.MULTILINE)
    return {(Path(name).name, int(number)) for name, number in found}


def main() -> int:
    names = [str(path) for path in FILES]
    checkers = (
        (
            "mypy",
            [sys.executable, "-m", "mypy", "--config-file=", "--strict", *names],
            r"^(\S+?\.py):(\d+): error:",
        ),
        (
            "pyright",
            [
                sys.executable,
                "-m",
                "pyright",
                "--project",
                "refused/pyrightconfig.json",
                "--pythonpath",
                sys.executable,
            ],
            r"^\s*(\S+?\.py):(\d+):\d+ - error:",
        ),
    )
    failed = 0
    for checker, command, pattern in checkers:
        got, wanted = reported(command, pattern), marked()
        if got != wanted or not wanted:
            failed = 1
            print(
                f"{checker}: not refused {sorted(wanted - got)}, extra {sorted(got - wanted)}"
            )
        else:
            print(f"shown {checker} refuses exactly the {len(wanted)} marked lines")
    return failed


if __name__ == "__main__":
    sys.exit(main())
