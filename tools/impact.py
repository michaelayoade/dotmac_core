"""Advise delivery feedback scope and compare exact evidence identities."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, fields
from pathlib import Path
from typing import TYPE_CHECKING, Final, Protocol, cast

if TYPE_CHECKING:
    from collections.abc import Callable

RAW_FIELDS = 5


class _Load(Protocol):
    def __call__(
        self,
        text: bytes,
        /,
        *,
        object_pairs_hook: Callable[[list[tuple[str, object]]], object],
    ) -> object: ...


#: ``json.loads``, which gives Any: here it gives an object, to be checked.
_load: Final[_Load] = json.loads
#: ``getattr`` gives Any; this says it gives an object.
_attribute: Final[Callable[[object, str], object]] = getattr


class Arguments(argparse.Namespace):
    """Typed destinations filled by the argument parser."""

    command: str
    base: str
    root: Path
    expected: Path
    evidence: Path
    trusted_evidence_sha256: str


def require(*, condition: bool, message: str) -> None:
    """Refuse malformed inputs without interpolating their contents."""
    if not condition:
        raise ValueError(message)


@dataclass(frozen=True)
class Recommendation:
    """Observed changes and advisory checks, never an acceptance verdict."""

    kind: str
    paths: tuple[str, ...]
    checks: tuple[str, ...]


@dataclass(frozen=True)
class Identity:
    """Immutable identity supplied and verified by the evidence reviewer."""

    revision: str
    base: str
    lock: str
    tool: str
    environment: str
    python: str
    cases: tuple[str, ...]
    artifacts: tuple[str, ...]
    configuration: str
    guarantee: str
    scope: str


@dataclass(frozen=True)
class Evidence:
    """A completed observation with no embedded trust assertion."""

    identity: Identity
    complete: bool
    passed: bool
    dirty: bool = False


def git(root: Path, *args: str) -> bytes:
    """Read Git without hooks, external diff drivers or shell interpolation."""
    executable = shutil.which("git")
    require(condition=executable is not None, message="Git executable unavailable")
    done = subprocess.run(
        (str(executable), "-C", str(root), *args),
        capture_output=True,
        check=False,
    )
    require(condition=done.returncode == 0, message="Git input unavailable or invalid")
    return done.stdout


def inspect(root: Path, base: str) -> Recommendation:
    """Inspect tracked and untracked changes against one explicit base."""
    try:
        revision = git(
            root, "rev-parse", "--verify", "--end-of-options", base + "^{commit}"
        )
    except ValueError as error:
        message = "Explicit base is missing or invalid"
        raise ValueError(message) from error
    root = Path(git(root, "rev-parse", "--show-toplevel").decode().strip())
    full_base = revision.decode().strip()
    changes: dict[str, bool] = {}
    staged: set[str] = set()
    unstaged: set[str] = set()
    for options in ((full_base,), ("--cached", full_base), ("--cached", "HEAD"), ()):
        raw = git(
            root,
            "diff",
            "--no-ext-diff",
            "--no-textconv",
            "--raw",
            "--no-renames",
            "--ignore-submodules=none",
            "-z",
            *options,
            "--",
        )
        for path, ordinary in raw_changes(raw):
            changes[path] = changes.get(path, True) and ordinary
            if options == ("--cached", "HEAD"):
                staged.add(path)
            if not options:
                unstaged.add(path)
    for path in staged & unstaged:
        changes[path] = False
    untracked = git(root, "ls-files", "--others", "--exclude-standard", "-z")
    for name in untracked.split(b"\0"):
        if name:
            path = name.decode("utf-8", "surrogateescape")
            target = root / path
            changes[path] = changes.get(path, True) and (
                target.is_file()
                and not target.is_symlink()
                and not target.stat().st_mode & 0o111
            )
    paths = tuple(sorted(changes))
    docs_only = bool(paths) and all(
        ordinary and documentation(root / path, path)
        for path, ordinary in changes.items()
    )
    if docs_only:
        return Recommendation(
            "documentation",
            paths,
            (
                "A: independent changed-claim/link review and owning-source checks",
                "B/C: retain applicable integration/qualification requirements",
            ),
        )
    return Recommendation(
        "broad" if paths else "unchanged",
        paths,
        (
            "A: affected tests, strict typing, architecture and negative cases",
            "B: full integrated checks on the actual candidate",
            "C: applicable full coverage, faults, installed-consumer qualification",
            "D: release remains separately authorised",
        ),
    )


def raw_changes(raw: bytes) -> tuple[tuple[str, bool], ...]:
    """Decode NUL records, broadening deletions, special modes and conflicts."""
    parts = raw.split(b"\0")
    require(
        condition=bool(parts) and parts[-1] == b"" and not (len(parts) - 1) % 2,
        message="Malformed Git diff",
    )
    result: list[tuple[str, bool]] = []
    for offset in range(0, len(parts) - 1, 2):
        header = parts[offset].split()
        require(
            condition=len(header) == RAW_FIELDS and header[0].startswith(b":"),
            message="Malformed Git diff",
        )
        mode_before, mode_after = header[0][1:], header[1]
        ordinary = (
            mode_before in {b"000000", b"100644"}
            and mode_after == b"100644"
            and header[4] in {b"A", b"M"}
        )
        result.append((parts[offset + 1].decode("utf-8", "surrogateescape"), ordinary))
    return tuple(result)


def documentation(target: Path, name: str) -> bool:
    """Recognise only plain prose, refusing executable examples conservatively."""
    path = Path(name)
    allowed = path.parts[0] == "docs" or name in {"README.md", "AGENTS.md", "CLAUDE.md"}
    if not allowed or path.suffix not in {".md", ".rst", ".txt"} or target.is_symlink():
        return False
    try:
        body = target.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return False
    return not any(marker in body for marker in ("#!", "```", "~~~", ">>>", ".. code"))


def _identity_fields() -> list[str]:
    # ``Field`` is generic, and ``fields`` gives it with Any; only names are read.
    return [one.name for one in fields(Identity)]  # type: ignore[misc]


def identity_problems(identity: Identity) -> tuple[str, ...]:
    """Reject absent, mutable or ambiguous identity components."""
    problems = [
        name
        for name in ("revision", "base")
        if not re.fullmatch(
            r"(?:[0-9a-f]{40}|[0-9a-f]{64})", cast("str", _attribute(identity, name))
        )
    ]
    problems.extend(
        name
        for name in ("lock", "tool", "environment", "configuration")
        if not re.fullmatch(r"[0-9a-f]{64}", cast("str", _attribute(identity, name)))
    )
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:[a-zA-Z0-9.+-]*)", identity.python):
        problems.append("python")
    problems.extend(
        name
        for name in ("python", "guarantee", "scope")
        if not cast("str", _attribute(identity, name)).strip()
    )
    for name in ("cases", "artifacts"):
        values = cast("tuple[str, ...]", _attribute(identity, name))
        if (
            not values
            or len(set(values)) != len(values)
            or any(not v.strip() for v in values)
        ):
            problems.append(name)
    if any(not re.fullmatch(r"[0-9a-f]{64}", value) for value in identity.artifacts):
        problems.append("artifacts")
    return tuple(problems)


def compare(
    expected: Identity, evidence: Evidence, *, trusted: bool, dirty: bool = False
) -> tuple[str, ...]:
    """Return refusal reasons. An empty tuple is only a reviewer candidate."""
    problems = list(identity_problems(expected))
    problems.extend(identity_problems(evidence.identity))
    if not trusted:
        problems.append("untrusted evidence")
    if dirty or evidence.dirty:
        problems.append("dirty candidate")
    if not evidence.complete or not evidence.passed:
        problems.append("incomplete or failed evidence")
    problems.extend(
        name
        for name in _identity_fields()
        if _attribute(expected, name) != _attribute(evidence.identity, name)
    )
    return tuple(sorted(set(problems), key=problems.index))


def mapping(value: object, keys: set[str]) -> dict[str, object]:
    """Require exactly the documented manifest fields."""
    require(
        condition=isinstance(value, dict)
        and set(cast("dict[object, object]", value)) == keys,
        message="Manifest fields missing or unknown",
    )
    return cast("dict[str, object]", value)


def text_field(value: dict[str, object], key: str) -> str:
    """Read one strictly textual field."""
    item = value[key]
    if not isinstance(item, str):
        message = "Invalid manifest field type"
        raise TypeError(message)
    return item


def sequence_field(value: dict[str, object], key: str) -> tuple[str, ...]:
    """Read an immutable ordered sequence without implicit coercion."""
    item = value[key]
    require(
        condition=isinstance(item, list)
        and all(isinstance(entry, str) for entry in cast("list[object]", item)),
        message="Invalid manifest sequence",
    )
    return tuple(cast("list[str]", item))


def read_identity(value: object) -> Identity:
    """Decode an identity without silently defaulting missing inputs."""
    data = mapping(value, set(_identity_fields()))
    return Identity(
        revision=text_field(data, "revision"),
        base=text_field(data, "base"),
        lock=text_field(data, "lock"),
        tool=text_field(data, "tool"),
        environment=text_field(data, "environment"),
        python=text_field(data, "python"),
        cases=sequence_field(data, "cases"),
        artifacts=sequence_field(data, "artifacts"),
        configuration=text_field(data, "configuration"),
        guarantee=text_field(data, "guarantee"),
        scope=text_field(data, "scope"),
    )


def read_evidence(value: object) -> Evidence:
    """Decode explicit outcome flags, refusing strings such as 'false'."""
    data = mapping(value, {"identity", "complete", "passed", "dirty"})
    require(
        condition=all(
            type(data[key]) is bool for key in ("complete", "passed", "dirty")
        ),
        message="Evidence flags must be booleans",
    )
    return Evidence(
        read_identity(data["identity"]),
        complete=cast("bool", data["complete"]),
        passed=cast("bool", data["passed"]),
        dirty=cast("bool", data["dirty"]),
    )


def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Reject ambiguous duplicate JSON keys, including nested outcome fields."""
    result: dict[str, object] = {}
    for key, value in pairs:
        require(condition=key not in result, message="Duplicate manifest key")
        result[key] = value
    return result


def main(argv: list[str] | None = None) -> int:
    """Recommend stages or reject evidence mismatches without skipping checks."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    recommend = commands.add_parser("recommend")
    recommend.add_argument("--base", required=True)
    recommend.add_argument("--root", type=Path, default=Path.cwd())
    reuse = commands.add_parser("compare")
    reuse.add_argument("expected", type=Path)
    reuse.add_argument("evidence", type=Path)
    reuse.add_argument("--root", type=Path, default=Path.cwd())
    reuse.add_argument("--trusted-evidence-sha256", required=True)
    args = Arguments()
    parser.parse_args(argv, namespace=args)
    try:
        if args.command == "recommend":
            report = inspect(args.root, args.base)
            print("Advisory scope:", report.kind)
            for path in report.paths:
                print("Changed:", json.dumps(path, ensure_ascii=True))
            for check in report.checks:
                print(check)
            print("No check or authority is waived.")
            return 0
        expected = read_identity(
            _load(args.expected.read_bytes(), object_pairs_hook=unique_object)
        )
        payload = args.evidence.read_bytes()
        evidence = read_evidence(_load(payload, object_pairs_hook=unique_object))
        trusted = hashlib.sha256(payload).hexdigest() == args.trusted_evidence_sha256
        dirty = bool(
            git(
                args.root,
                "status",
                "--porcelain=v1",
                "-z",
                "--untracked-files=all",
                "--ignore-submodules=none",
            )
        )
        reasons = list(compare(expected, evidence, trusted=trusted, dirty=dirty))
        git(
            args.root,
            "rev-parse",
            "--verify",
            "--end-of-options",
            expected.base + "^{commit}",
        )
        if git(args.root, "rev-parse", "HEAD").decode().strip() != expected.revision:
            reasons.append("current revision")
        if reasons:
            print("Evidence refused:", ", ".join(reasons))
            return 1
        print("Exact identity match: reviewer candidate only; no checks skipped.")
    except (OSError, ValueError, TypeError):
        print(
            "Impact input unavailable or malformed; broaden and verify.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
