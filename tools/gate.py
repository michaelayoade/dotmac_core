"""The gate of one Python: it passes on proof, and refuses what it can't tell.

``gate.py <shards> <folder>`` wants every job passed, every check of ``check.py``
but the faults listed as passed, and the shards' lists to be the full list made
here again: each module's control once and not noticed, each fault once and
noticed. Each list says which run made it. ``NEEDS`` holds the job results.
"""

from __future__ import annotations

import json
import os
import sys
from collections import Counter
from dataclasses import fields
from pathlib import Path
from typing import TYPE_CHECKING, Final, Protocol, cast

import check
import faults
from origin import VERSION, origin

if TYPE_CHECKING:
    from collections.abc import Callable

#: The jobs that have to have passed.
JOBS: Final = ("static", "faults")
#: What the static job has to have passed.
STATIC: Final = sorted(set(check.CHECKS) - {"faults"})
#: What a list may fail with when it is not what it should be.
UNREADABLE: Final = (OSError, ValueError, KeyError, TypeError, AttributeError)


#: The keys that our own programs write: of the checks list, and of the two rows.
CHECKS_KEYS: Final = {*origin(), "passed"}
ROW_KEYS: Final = {
    *("file", "fault", "index", "of", "code", "part", "parts"),
    # ``Field`` is generic, and ``fields`` gives it with Any; only names are read.
    *(one.name for one in fields(faults.Seen)),  # type: ignore[misc]
    *origin(),
}
CONTROL_KEYS: Final = ROW_KEYS - {"fault"} | {"control"}


def _once(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Refuse a key that is said twice: the last would be taken in silence."""
    twice = [
        key for key, count in Counter(key for key, _ in pairs).items() if count > 1
    ]
    if twice:
        msg = f"twice: {', '.join(twice)}"
        raise ValueError(msg)
    return dict(pairs)


class _Load(Protocol):
    def __call__(
        self,
        text: str,
        /,
        *,
        object_pairs_hook: Callable[[list[tuple[str, object]]], object] | None = None,
    ) -> object: ...


#: ``json.loads``, which gives Any: here it gives an object, to be looked at.
_load: Final[_Load] = json.loads


def name(part: object) -> str:
    """Name the artifact of one shard, or of the ``checks``."""
    return f"tried-{VERSION}-{part}"


def where(folder: Path, part: object) -> Path:
    """Give the one file of an artifact, which has a folder of its own."""
    suffix = "json" if part == "checks" else "jsonl"
    return folder / name(part) / f"{name(part)}.{suffix}"


def job_problems(needs: dict[str, dict[str, object]]) -> list[str]:
    """Say which job didn't succeed; a missing one didn't."""
    return [
        f"job {job}: {needs.get(job, {}).get('result') or 'missing'}"
        for job in JOBS
        if needs.get(job, {}).get("result") != "success"
    ]


def _same_run(said: dict[str, object], own: dict[str, str]) -> bool:
    """Say whether this run made it, in this attempt or an earlier one."""
    attempt = said.get("attempt")
    return (
        all(said.get(key) == own[key] for key in ("python", "revision", "run"))
        and isinstance(attempt, str)
        and attempt.isdecimal()
        and 1 <= int(attempt) <= int(own["attempt"])
    )


def _layout_problems(folder: Path, shards: int) -> list[str]:
    """Want exactly one folder for each list, with its one file."""
    files = {where(folder, part) for part in range(1, shards + 1)}
    files.add(where(folder, "checks"))
    found = set(folder.rglob("*"))
    problems = [f"no list: {one.name}" for one in sorted(files - found)]
    wanted = files | {one.parent for one in files}
    return problems + [f"not expected: {one.name}" for one in sorted(found - wanted)]


def _check_problems(folder: Path, own: dict[str, str]) -> list[str]:
    try:
        text = where(folder, "checks").read_text("utf-8")
        # What isn't an object fails below, on its keys.
        said = cast("dict[str, object]", _load(text, object_pairs_hook=_once))
        if set(said) != CHECKS_KEYS:
            return ["checks: other keys than ours"]
        passed = said["passed"]
        if not _same_run(said, own):
            return ["checks: of another run or Python"]
        if type(passed) is not list or sorted(cast("list[str]", passed)) != STATIC:
            return [f"checks: passed {passed}, wanted {STATIC}"]
    except UNREADABLE as error:
        return [f"checks: unreadable {type(error).__name__}: {error}"]
    return []


def _row_problems(
    row: dict[str, object],
    shard: tuple[int, int],
    lists: dict[bool, list[tuple[object, ...]]],
    own: dict[str, str],
) -> tuple[bool, int | None, list[str]]:
    """Say whether a row is a control, which place it proves and what is wrong."""
    part, shards = shard
    control = "control" in row
    if set(row) != (CONTROL_KEYS if control else ROW_KEYS):
        return control, None, ["other keys than ours"]
    numbers = [row[key] for key in ("index", "of", "part", "parts")]
    if any(type(number) is not int for number in numbers):
        return control, None, [f"not a whole number: {numbers}"]
    at, of, its, parts = cast("list[int]", numbers)
    problems: list[str] = []
    if (its, parts) != shard or at % shards != part - 1:
        problems.append(f"not of this part: {at}")
    full = lists[control]
    said: tuple[object, ...]
    if control:
        right = row["control"] is True
        said = (row["file"], row["code"])
        unlike = f"not a control of this list: {row['file']}"
        wanted = faults.UNNOTICED
        failed = f"the control of {row['file']}: {row['outcome']}"
    else:
        right = True
        said = (row["file"], row["fault"], row["code"])
        unlike = f"not of this list: {row['fault']}"
        wanted = faults.NOTICED
        failed = f"{row['outcome']}: {row['file']} {row['fault']}"
    if not (right and 0 <= at < len(full) and (full[at], len(full)) == (said, of)):
        problems.append(unlike)
    if not _same_run(row, own):
        problems.append(f"of another run or Python: {at}")
    if row["outcome"] != wanted:
        problems.append(failed)
    return control, at, problems


def list_problems(folder: Path, shards: int) -> list[str]:
    """Say what the lists of this run don't prove."""
    own = origin()
    if not (all(own.values()) and own["attempt"].isdecimal()):
        return [f"can't tell which run this is: {own}"]
    full = faults.every()
    lists: dict[bool, list[tuple[object, ...]]] = {
        False: [(one.name, said, faults.code(text)) for one, said, text in full],
        # From the source tree, not from ``controls``: the list being judged
        # doesn't say what it should hold.
        True: [
            (one.name, faults.code(faults.written_back(one)))
            for one in faults.modules()
        ],
    }
    problems = faults.repeated(full)
    problems += _layout_problems(folder, shards) + _check_problems(folder, own)
    seen: dict[bool, list[int]] = {False: [], True: []}
    for part in range(1, shards + 1):
        one = name(part)
        try:
            text = where(folder, part).read_text("utf-8")
            lines = text.splitlines()
            rows = [
                cast("dict[str, object]", _load(line, object_pairs_hook=_once))
                for line in lines
            ]
            if not rows:
                problems.append(f"empty: {one}")
            for row in rows:
                control, at, wrong = _row_problems(row, (part, shards), lists, own)
                problems += [f"{one}: {said}" for said in wrong]
                if at is not None:
                    seen[control].append(at)
        except UNREADABLE as error:
            problems.append(f"unreadable: {one} {type(error).__name__}: {error}")
    for control, word in ((False, "tried"), (True, "controls")):
        found, total = seen[control], len(lists[control])
        if not total or sorted(found) != list(range(total)):
            count = f"{len(found)}, {len(set(found))} different, of {total}"
            problems.append(f"{word} {count}")
    return problems


def main(shards: str, folder: str) -> int:
    """Judge the run and say what it rests on."""
    needs = cast("dict[str, dict[str, object]]", _load(os.environ["NEEDS"]))
    problems = job_problems(needs)
    problems += list_problems(Path(folder), int(shards))
    for one in problems[:50]:
        print(one)
    if problems:
        print(f"gate: refused for Python {VERSION}, {len(problems)} problems")
        return 1
    total, held = len(faults.every()), len(faults.modules())
    print(f"gate: Python {VERSION}, {len(STATIC)} checks passed, {held} controls")
    print(f"were not noticed, and each of {total} faults was tried once and noticed")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
