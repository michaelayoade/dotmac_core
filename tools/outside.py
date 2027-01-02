"""Prove a kind of field from another package against what is installed.

Our package is built once. Packages that know only its public contract are
built and installed after it, one by one. Nothing of ours may change by that.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import TYPE_CHECKING, Final, cast

from architecture import UNITS
from declarations import refusals
from install import LOAD

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

ROOT: Final = Path(__file__).resolve().parent.parent
OUTSIDE: Final = ROOT / "tests" / "outside"
#: What ``points``, ``pairs`` and their ``prove.py`` import of ours.
KINDS: Final = (
    "conformance",
    "declared",
    "fields",
    "kinds",
    "nullable",
    "record",
    "schema",
    "text_field",
)
#: Each package from outside: the tests it runs, and the modules of ours it needs.
PACKAGES: Final = {
    "points": (9, (*KINDS, "integer_field")),
    "pairs": (9, KINDS),
    "modules": (2, ("assembly", "module")),
}
PROVED: Final = re.compile(r"Ran (\d+) tests? in .*\n\nOK\n$")
#: One line of ``unittest -v``: a test that ran and passed.
RAN: Final = re.compile(r"^(test_\w+) \(__main__\.Proof\.\1\) \.\.\. ok$", re.MULTILINE)
SAID_BY: Final = re.compile(r"^python (\S+)$", re.MULTILINE)
#: How a package from outside is built.
BUILD: Final = ("uv", "build", "-q", "--wheel")
#: What Pyright is told for a package from outside: judge for the Python that runs.
SETTINGS: Final = {
    "typeCheckingMode": "strict",
    "pythonVersion": f"{sys.version_info[0]}.{sys.version_info[1]}",
}
#: Nothing from outside may say where Python or a type checker looks.
CLEAN: Final = {
    name: value
    for name, value in os.environ.items()
    if name not in {"MYPYPATH", "PYTHONPATH", "PYTHONHOME", "MYPY_CONFIG_FILE_DIR"}
}


class WrongError(Exception):
    """A step didn't do what it should."""

    def __init__(self, step: object, said: str) -> None:
        """Name the step and what came of it."""
        super().__init__(f"{step}\n{said}")


def run(*command: str | Path, cwd: Path, code: int = 0) -> tuple[str, str]:
    """Run one step; anything but the expected exit code stops."""
    done = subprocess.run(
        command, cwd=cwd, env=CLEAN, capture_output=True, text=True, check=False
    )
    if done.returncode != code:
        raise WrongError(command, done.stdout + done.stderr)
    return done.stdout, done.stderr


def success(command: Sequence[str | Path], words: str, cwd: Path) -> None:
    """Run a checker and see it say that it passed; its exit code alone isn't it."""
    said = run(*command, cwd=cwd)[0]
    if words not in said:
        raise WrongError(command, f"no {words!r} in: {said!r}")


def digest(place: Path) -> str:
    """Give one number for a file, or for all files in a folder."""
    files = sorted(place.rglob("*")) if place.is_dir() else [place]
    whole = hashlib.sha256()
    for one in files:
        if one.is_file() and one.suffix != ".pyc":
            whole.update(str(one.relative_to(place)).encode() + b"\0")
            whole.update(one.read_bytes())
    return whole.hexdigest()


def expected(tool: str, path: Path) -> set[tuple[int, str]]:
    """Give the line and the code that each wrong example names itself."""
    # One group in the pattern: each find is its text.
    codes: Callable[[str], list[str]] = re.compile(rf"expect-{tool}: ([\w-]+)").findall
    return {
        (number, code)
        for number, line in enumerate(path.read_text("utf-8").splitlines(), 1)
        for code in codes(line)
    }


def same(what: str, found: object, wanted: object) -> None:
    """Stop at a difference."""
    if found != wanted:
        raise WrongError(what, f"found:  {found}\nwanted: {wanted}")


def read(text: str) -> object:
    """Read what a type checker printed."""
    load: Callable[[str], object] = json.loads
    return load(text)


def check_types(name: str, python: Path, work: Path) -> None:
    """Both accept the package and ``app.py``, and refuse ``wrong.py`` by line."""
    alone = ("--cache-dir=/dev/null", "--config-file=/dev/null")
    mypy = (sys.executable, "-m", "mypy", "--strict", *alone)
    judge = (*mypy, "--python-executable", python)
    pyright = (sys.executable, "-m", "pyright", "-p", work, "--pythonpath", python)
    wrong = work / "wrong.py"
    package = f"outside_{name}"
    (installed,) = python.parent.parent.glob(f"lib/python*/site-packages/{package}")
    with ThreadPoolExecutor() as pool:
        steps = [
            pool.submit(run, *judge, "-O", "json", "wrong.py", cwd=work, code=1),
            pool.submit(run, *pyright, "--outputjson", "wrong.py", cwd=work, code=1),
        ]
        clean = [
            pool.submit(success, command, words, work)
            for command, words in (
                ((*judge, "app.py"), "Success: no issues found"),
                ((*pyright, "app.py"), "0 errors, 0 warnings"),
                ((*judge, "-p", package), "Success: no issues found"),
                ((*pyright, installed / "__init__.py"), "0 errors, 0 warnings"),
            )
        ]
        for one in clean:
            one.result()
        said = [step.result()[0] for step in steps]
    # Both print these shapes; another one stops the step with an error.
    lines = [cast("dict[str, object]", read(line)) for line in said[0].splitlines()]
    same("mypy", {(d["line"], d["code"]) for d in lines}, expected("mypy", wrong))
    printed = cast("dict[str, list[dict[str, object]]]", read(said[1]))
    found = {
        (
            cast("dict[str, dict[str, int]]", one["range"])["start"]["line"] + 1,
            one["rule"],
        )
        for one in printed["generalDiagnostics"]
    }
    same("pyright", found, expected("pyright", wrong))


def check_package(
    name: str, python: Path, made: Path, tests: int
) -> tuple[str, list[str]]:
    """Let one package from outside prove itself, away from every source.

    Give the Python that ran its tests, and their names.
    """
    work = made / f"work-{name}"
    work.mkdir()
    for file in ("app.py", "wrong.py"):
        shutil.copy(OUTSIDE / name / file, work)
    own = OUTSIDE / name / "prove.py"
    shutil.copy(own if own.exists() else OUTSIDE / "prove.py", made / "prove.py")
    (work / "pyrightconfig.json").write_text(json.dumps(SETTINGS))
    script = (made / "prove.py", f"outside_{name}", work, made / "env")
    _, said = run(python, "-I", *script, cwd=work)
    ran = PROVED.search(said)
    same("tests that ran", int(ran[1]) if ran else said, tests)
    check_types(name, python, work)
    source = OUTSIDE / name / "src" / f"outside_{name}" / "__init__.py"
    for right in (source, work / "app.py"):
        same(
            f"declarations in {right.name}",
            refusals(right.read_text("utf-8")),
            set[object](),
        )
    wrong = work / "wrong.py"
    wanted = expected("declarations", wrong)
    same("declarations", refusals(wrong.read_text("utf-8")), wanted)
    # One group in each pattern: each find is its text.
    by: Callable[[str], list[str]] = SAID_BY.findall
    passed: Callable[[str], list[str]] = RAN.findall
    (version,) = by(said)
    return version, sorted(passed(said))


def prove(
    made: Path,
    given: Path | None = None,
    modules: Sequence[str] = tuple(UNITS),
    build: Sequence[str | Path] = BUILD,
    seen: dict[str, tuple[str, list[str]]] | None = None,
) -> str:
    """Build ours once, or take the given wheel; then add the others one by one."""
    ours, theirs = made / "ours", made / "theirs"
    if given is None:
        run("uv", "build", "-q", "--wheel", "-o", ours, cwd=ROOT)
    else:  # the same bytes, alone in a folder
        ours.mkdir()
        wanted = digest(given)
        shutil.copy(given, ours)
        same("the copy of the wheel", [digest(one) for one in ours.iterdir()], [wanted])
    run("uv", "venv", "-q", "--python", sys.executable, made / "env", cwd=made)
    python = made / "env" / "bin" / "python"
    install = ("uv", "pip", "install", "-q", "--python", python, "--no-index")
    run(*install, "--find-links", ours, "dotmac-core", cwd=made)
    (wheel,) = ours.glob("*.whl")
    (installed,) = (made / "env").glob("lib/python*/site-packages/dotmac_core")
    run(python, "-I", "-c", LOAD, *modules, cwd=made)
    before = digest(wheel), digest(installed)
    proved, passed_over = 0, list[str]()
    for name, (tests, needs) in PACKAGES.items():
        # A name that is none of ours is a mistake in the list, not a smaller release.
        unknown = [one for one in needs if f"dotmac_core.{one}" not in UNITS]
        if unknown:
            raise WrongError(name, f"no module of ours is {min(unknown)}")
        # By the list alone: a failed import never decides it.
        lacking = [one for one in needs if f"dotmac_core.{one}" not in modules]
        if lacking:
            print(f"{name}: not proved, no {min(lacking)} in this release")
            passed_over.append(name)
            continue
        proved += 1
        source = made / f"source-{name}"
        shutil.copytree(OUTSIDE / name, source)
        run(*build, "-o", theirs, source, cwd=made)
        links = ("--find-links", ours, "--find-links", theirs)
        run(*install, *links, f"outside-{name}", cwd=made)
        found = check_package(name, python, made, tests)
        if seen is not None:
            seen[name] = found
        same("our package", (digest(wheel), digest(installed)), before)
    wheel_hash, installed_hash = before
    said = f"{proved} packages from outside; ours stayed the same"
    said = f"{said}\nwheel     {wheel_hash}\ninstalled {installed_hash}"
    # Last: ``check.py`` shows only the last line of a check that passed.
    return f"{said}\nnot proved: {', '.join(passed_over)}" if passed_over else said


def main(argv: Sequence[str] = ()) -> int:
    """Say what happened; arguments are a wheel and its modules."""
    given = Path(argv[0]).resolve() if argv else None
    modules = tuple(argv[1:]) or tuple(UNITS)
    with tempfile.TemporaryDirectory() as made:
        try:
            print(prove(Path(made).resolve(), given, modules))
        except WrongError as why:
            print(why)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
