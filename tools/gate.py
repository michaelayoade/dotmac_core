"""The check of one Python: every job passed, and the shards tried the full list.

``gate.py <shards> <folder>`` reads what the shards say they tried and compares it
with the list made here again, for the Python that runs. ``NEEDS`` holds the
results of the jobs, as GitHub gives them.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Final

import faults

#: The jobs that have to have passed.
JOBS: Final = ("static", "faults")
VERSION: Final = f"{sys.version_info[0]}.{sys.version_info[1]}"


def name(part: int) -> str:
    """Name the list of one shard."""
    return f"tried-{VERSION}-{part}.jsonl"


def job_problems(needs: dict[str, dict[str, object]]) -> list[str]:
    """Say which job didn't succeed; a missing one didn't."""
    return [
        f"job {job}: {needs.get(job, {}).get('result') or 'missing'}"
        for job in JOBS
        if needs.get(job, {}).get("result") != "success"
    ]


def list_problems(folder: Path, shards: int) -> list[str]:
    """Say where the lists differ from the full list, each fault tried once."""
    full = [
        (path.name, said, faults.code(wrong)) for path, said, wrong in faults.every()
    ]
    expected = {name(part) for part in range(1, shards + 1)}
    found = {path.name for path in folder.glob("*")}
    problems = [f"no list: {one}" for one in sorted(expected - found)]
    problems += [f"a list too many: {one}" for one in sorted(found - expected)]
    tried: list[int] = []
    for one in sorted(expected & found):
        try:
            text = (folder / one).read_text("utf-8")
            rows = [json.loads(line) for line in text.splitlines()]
            if not rows:
                problems.append(f"empty: {one}")
            for row in rows:
                at = row["index"]
                said = (row["file"], row["fault"], row["code"])
                if not 0 <= at < len(full) or (full[at], len(full)) != (
                    said,
                    row["of"],
                ):
                    problems.append(f"not of this list: {one} {row['fault']}")
                if row["outcome"] != faults.NOTICED:
                    problems.append(f"{row['outcome']}: {one} {row['fault']}")
                tried.append(at)
        except (ValueError, KeyError, TypeError) as error:
            problems.append(f"unreadable: {one} {type(error).__name__}")
    if not full or sorted(tried) != list(range(len(full))):
        problems.append(
            f"tried {len(tried)}, {len(set(tried))} different, of {len(full)}"
        )
    return problems


def main(shards: str, folder: str) -> int:
    """Judge the run and say what it rests on."""
    problems = job_problems(json.loads(os.environ["NEEDS"]))
    problems += list_problems(Path(folder), int(shards))
    for one in problems[:50]:
        print(one)
    if problems:
        print(f"gate: refused for Python {VERSION}, {len(problems)} problems")
        return 1
    total = len(faults.every())
    print(f"gate: Python {VERSION}, each of {total} faults tried once and noticed")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
