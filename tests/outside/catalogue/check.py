"""Both type checkers refuse exactly the marked lines of mistyped.py.

Run from this folder, with mypy and pyright beside dotmac-core and outside-catalogue:
`python check.py`.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent


def marked(name: str) -> set[int]:
    lines = (HERE / name).read_text().splitlines()
    return {number for number, line in enumerate(lines, 1) if "# refused:" in line}


def reported(command: list[str], pattern: str) -> set[int]:
    done = subprocess.run(
        command, cwd=HERE, capture_output=True, text=True, check=False
    )
    return {int(number) for number in re.findall(pattern, done.stdout, re.MULTILINE)}


def main() -> int:
    name = "mistyped.py"
    wanted = marked(name)
    failed = 0
    with tempfile.TemporaryDirectory() as folder:
        project = Path(folder) / "pyrightconfig.json"
        # Pyright takes only paths relative to the settings file.
        target = os.path.relpath(HERE.resolve() / name, Path(folder).resolve())
        settings = {"typeCheckingMode": "strict", "include": [target]}
        project.write_text(json.dumps(settings))
        mypy = [
            "-m",
            "mypy",
            "--config-file=",
            "--strict",
            f"--cache-dir={folder}",
            name,
        ]
        pyright = ["-m", "pyright", "-p", str(project), "--pythonpath", sys.executable]
        for checker, arguments, pattern in (
            ("mypy", mypy, rf"^{re.escape(name)}:(\d+): error:"),
            ("pyright", pyright, rf"{re.escape(name)}:(\d+):\d+ - error:"),
        ):
            got = reported([sys.executable, *arguments], pattern)
            if got != wanted or not wanted:
                failed = 1
                print(f"{checker}: accepted {wanted - got}, refused too {got - wanted}")
            else:
                print(f"{checker} refuses exactly the {len(wanted)} marked lines")
    return failed


if __name__ == "__main__":
    sys.exit(main())
