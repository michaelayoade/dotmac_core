"""Refuse what would let a type checker pass what it should not.

A stub beside a module is read in the module's place, so there is none under
``tools``, ``src`` or ``tests``. An ignore under ``tools`` or ``src`` names its
code and has its reason, on its line or on the line straight above. A comment
that sets a checker for its file is refused there as well.

    python tools/sources.py    (judges the folder it is run in)
"""

from __future__ import annotations

import io
import re
import sys
import tokenize
from pathlib import Path
from typing import Final

STUBLESS: Final = ("tools", "src", "tests")
JUDGED: Final = ("tools", "src")
IGNORE: Final = re.compile(r"#\s*(?:type|pyright)\s*:\s*ignore")
NAMED: Final = re.compile(r"#\s*(?:type|pyright)\s*:\s*ignore\[[^\]]+\]")
REASON: Final = re.compile(r"\s*#\s*[^\s#]")
SETTING: Final = re.compile(r"#\s*(?:mypy\s*:|pyright\s*:(?!\s*ignore))")


def _explains(line: str) -> bool:
    """Say whether a line is a comment of words: no code, no ignore."""
    said = line.strip()
    return bool(REASON.match(said)) and not IGNORE.search(said)


def refusals(text: str) -> list[tuple[int, str]]:
    """Give the line of every comment that is refused, and why."""
    lines = text.splitlines()
    found: list[tuple[int, str]] = []
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type != tokenize.COMMENT:
            continue
        row = token.start[0]
        if SETTING.search(token.string):
            found.append((row, "a checker gets a setting of its own here"))
        if not IGNORE.search(token.string):
            continue
        named = NAMED.search(token.string)
        above = lines[row - 2] if row > 1 else ""
        if not (
            named and (REASON.match(token.string[named.end() :]) or _explains(above))
        ):
            found.append((row, "a type: ignore names its code and has its reason"))
    return found


def main() -> int:
    """Judge the folders under the one this runs in."""
    stubs = [path for one in STUBLESS for path in Path(one).rglob("*.pyi")]
    judged = [path for one in JUDGED for path in Path(one).rglob("*.py")]
    found = [f"{path}: a stub is read in place of its module" for path in stubs]
    found += [
        f"{path}:{row}: {why}"
        for path in judged
        for row, why in refusals(path.read_text(encoding="utf-8"))
    ]
    if not (stubs or judged or any(Path("tests").rglob("*.py"))):
        found = ["sources: no file to check"]
    said = f"sources: {len(judged)} files, nothing refused"
    print("\n".join(sorted(found)) or said)
    return bool(found)


if __name__ == "__main__":
    sys.exit(main())
