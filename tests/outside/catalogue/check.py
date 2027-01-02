"""wrong.py is refused at exactly its marked lines, each by the code and rule it names.

One diagnostic of each checker for each marked line, and nothing else anywhere. Two
equal diagnostics count as two, and a checker that ends badly fails the check. mypy
itself says two equal messages of one line only once, so a marked line holds one
statement.

Run from this folder, with mypy and pyright beside dotmac-core and outside-catalogue:
`python check.py`.
"""

import ast
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
MARK = re.compile(r"# expect-mypy: (\S+) expect-pyright: (\S+)$")
# What both end with when they did their work and found errors.
FOUND_ERRORS = 1

type Said = Counter[tuple[str, int, str]]


def run(module: str) -> tuple[int, str]:
    # Pyright is told which Python to read the packages of, activated or not.
    python = ["--pythonpath", sys.executable] if module == "pyright" else []
    done = subprocess.run(
        [sys.executable, "-m", module, *python, "wrong.py"],
        cwd=HERE,
        capture_output=True,
        text=True,
        check=False,
    )
    return done.returncode, done.stdout


def mypy_says(output: str) -> Said:
    found = re.findall(r"^(.+?):(\d+): error: (.*)$", output, re.MULTILINE)
    said: Said = Counter()
    for name, line, message in found:
        code = re.search(r"\[(\S+)\]$", message)
        said[Path(name).name, int(line), code.group(1) if code else "no code"] += 1
    return said


def pyright_says(output: str) -> Said:
    # An error may go on over several lines; its rule stands at the end of the last.
    head = r"^\s*(\S.*?):(\d+):\d+ - (error|warning|information): "
    parts = re.split(head, output, flags=re.MULTILINE)[1:]
    said: Said = Counter()
    for name, line, level, text in zip(
        parts[::4], parts[1::4], parts[2::4], parts[3::4], strict=True
    ):
        rules = re.findall(r"\((report\w+)\)", text)
        if level == "error":
            said[Path(name).name, int(line), rules[-1] if rules else "no rule"] += 1
    return said


def main() -> int:
    source = (HERE / "wrong.py").read_text()
    lines = source.splitlines()
    statements = Counter(
        node.lineno
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.stmt)
    )
    marks = [
        (number, mark)
        for number, line in enumerate(lines, 1)
        if (mark := MARK.search(line))
    ]
    failed = 0
    crowded = [number for number, _ in marks if statements[number] != 1]
    if crowded:
        failed = 1
        print(f"marked lines without exactly one statement: {crowded}")
    for checker, group, read in (("mypy", 1, mypy_says), ("pyright", 2, pyright_says)):
        wanted: Said = Counter(
            ("wrong.py", number, mark.group(group)) for number, mark in marks
        )
        status, output = run(checker)
        got = read(output)
        if status != FOUND_ERRORS:
            failed = 1
            print(f"{checker}: ended with {status}, expected {FOUND_ERRORS}")
        elif got != wanted or not wanted:
            failed = 1
            print(
                f"{checker}: expected and not said {sorted((wanted - got).elements())}"
            )
            print(
                f"{checker}: said and not expected {sorted((got - wanted).elements())}"
            )
        else:
            print(f"{checker} refuses exactly the {len(marks)} marked lines")
    return failed


if __name__ == "__main__":
    sys.exit(main())
