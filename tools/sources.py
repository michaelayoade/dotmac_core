"""Refuse what would let a type checker pass what it should not.

A stub beside a module is read in the module's place, so there is none under
``tools``, ``src`` or ``tests``. In what the type checkers judge, an ignore has
one spelling, and a comment that mentions an ignore or a setting of a checker in
any other way is refused. So is a line that starts like such a setting, wherever
it stands: mypy reads it in a docstring too.

    python tools/sources.py    (judges the folder it is run in)
"""

from __future__ import annotations

import io
import re
import sys
import tokenize
from pathlib import Path
from typing import Final

import check

STUBLESS: Final = ("tools", "src", "tests")
#: Judged as a whole; of the tests, the files that ``check.TYPED`` names.
FOLDERS: Final = ("tools", "src")
#: A letter or a digit straight after ``ignore`` makes another word of it, as
#: Python's own reader has it; an underscore doesn't.
MENTION: Final = re.compile(
    r"\btype\s*:\s*ignore(?![^\W_])|(?<![\w-])(?:pyright|mypy)\s*:", re.IGNORECASE
)
SETTING: Final = re.compile(r"\s*#\s*(?:pyright|mypy)\s*:", re.IGNORECASE)
CODE: Final = r"[a-z][a-z0-9-]*"
#: The one spelling, and behind it the reason if it stands on the same line.
ALLOWED: Final = re.compile(
    rf"# type: ignore\[{CODE}(?:, {CODE})*\](?P<reason>  # .*)?"
)
WORDS: Final = re.compile(r"[A-Za-z]{2}")
SAID: Final = (
    "the one spelling is `# type: ignore[code]  # the reason`, at the end of a line "
    "of code: more codes separated by `, `, no space before `[`, the reason there "
    "or in a comment straight above; no other comment mentions an ignore or a setting"
)


def _words(comment: str) -> bool:
    """Say whether a comment can be a reason: words, and no ignore or setting."""
    return bool(WORDS.search(comment)) and not MENTION.search(comment)


def refusals(text: str) -> list[int]:
    """Give each line that mentions an ignore or a setting in a refused way."""
    lines = text.splitlines()
    found = {row for row, line in enumerate(lines, 1) if SETTING.match(line)}
    #: The comments that have a line to themselves, by their line.
    alone: dict[int, str] = {}
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type != tokenize.COMMENT:
            continue
        row, column = token.start
        first = not lines[row - 1][:column].strip()
        if first:
            alone[row] = token.string
        if not MENTION.search(token.string):
            continue
        right = ALLOWED.fullmatch(token.string)
        reason = right["reason"] if right else None
        explained = _words(reason or alone.get(row - 1, ""))
        # Alone on its line an ignore can answer for the whole file.
        if first or not right or not explained:
            found.add(row)
    return sorted(found)


def main() -> int:
    """Judge what stands under the folder this runs in."""
    stubs = [path for one in STUBLESS for path in Path(one).rglob("*.pyi")]
    judged = [path for one in FOLDERS for path in Path(one).rglob("*.py")]
    judged += [path for path in map(Path, check.TYPED) if path.is_file()]
    found = [f"{path}: a stub is read in place of its module" for path in stubs]
    found += [
        f"{path}:{row}: {SAID}"
        for path in judged
        for row in refusals(path.read_text(encoding="utf-8"))
    ]
    if not (stubs or judged or any(Path("tests").rglob("*.py"))):
        found = ["sources: no file to check"]
    said = f"sources: {len(judged)} files, nothing refused"
    print("\n".join(sorted(found)) or said)
    return bool(found)


if __name__ == "__main__":
    sys.exit(main())
