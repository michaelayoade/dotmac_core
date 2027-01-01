"""wrong.py is refused at exactly its marked lines, each by the code and rule it names.

Run from this folder, with mypy and pyright beside dotmac-core and outside-catalogue:
`python check.py`.
"""

import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
MARK = re.compile(r"# expect-mypy: (\S+) expect-pyright: (\S+)$")


def run(module: str) -> str:
    done = subprocess.run(
        [sys.executable, "-m", module, "wrong.py"],
        cwd=HERE,
        capture_output=True,
        text=True,
        check=False,
    )
    return done.stdout


def mypy_says() -> set[tuple[int, str]]:
    found = re.findall(
        r"^wrong\.py:(\d+): error:.*\[(\S+)\]$", run("mypy"), re.MULTILINE
    )
    return {(int(line), code) for line, code in found}


def pyright_says() -> set[tuple[int, str]]:
    # An error may go on over several lines; its rule stands at the end of the last.
    blocks = re.split(r"wrong\.py:(\d+):\d+ - ", run("pyright"))[1:]
    found: set[tuple[int, str]] = set()
    for line, block in zip(blocks[::2], blocks[1::2], strict=True):
        rules = re.findall(r"\((report\w+)\)", block)
        if block.startswith("error"):
            found.add((int(line), rules[-1] if rules else "no rule"))
    return found


def main() -> int:
    lines = (HERE / "wrong.py").read_text().splitlines()
    marks = [
        (number, mark)
        for number, line in enumerate(lines, 1)
        if (mark := MARK.search(line))
    ]
    failed = 0
    for checker, group, says in (("mypy", 1, mypy_says), ("pyright", 2, pyright_says)):
        wanted = {(number, mark.group(group)) for number, mark in marks}
        got = says()
        if got != wanted or not wanted:
            failed = 1
            print(f"{checker}: expected and not said {sorted(wanted - got)}")
            print(f"{checker}: said and not expected {sorted(got - wanted)}")
        else:
            print(f"{checker} refuses exactly the {len(wanted)} marked lines")
    return failed


if __name__ == "__main__":
    sys.exit(main())
