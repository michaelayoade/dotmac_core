"""Prove a kind of field from another package against what is installed.

Our package is built once. Two packages that know only its public contract are
built and installed after it, one by one. Nothing of ours may change by that.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Final

from declarations import refusals

ROOT: Final = Path(__file__).resolve().parent.parent
OUTSIDE: Final = ROOT / "tests" / "outside"
PACKAGES: Final = ("points", "pairs")
PROVED: Final = re.compile(r"Ran (\d+) tests? in .*\n\nOK\n$")
TESTS: Final = 7


class WrongError(Exception):
    """A step didn't do what it should."""

    def __init__(self, step: object, said: str) -> None:
        """Name the step and what came of it."""
        super().__init__(f"{step}\n{said}")


def run(*command: str | Path, cwd: Path, code: int = 0) -> tuple[str, str]:
    """Run one step; anything but the expected exit code stops."""
    done = subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False)
    if done.returncode != code:
        raise WrongError(command, done.stdout + done.stderr)
    return done.stdout, done.stderr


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
    return {
        (number, code)
        for number, line in enumerate(path.read_text("utf-8").splitlines(), 1)
        for code in re.findall(rf"expect-{tool}: ([\w-]+)", line)
    }


def same(what: str, found: object, wanted: object) -> None:
    """Stop at a difference."""
    if found != wanted:
        raise WrongError(what, f"found:  {found}\nwanted: {wanted}")


def check_types(python: Path, work: Path) -> None:
    """Both type checkers accept ``app.py`` and refuse ``wrong.py`` line by line."""
    mypy = (sys.executable, "-m", "mypy", "--strict", "--python-executable", python)
    pyright = (sys.executable, "-m", "pyright", "-p", work, "--pythonpath", python)
    wrong = work / "wrong.py"
    with ThreadPoolExecutor() as pool:
        steps = [
            pool.submit(run, *mypy, "app.py", cwd=work),
            pool.submit(run, *pyright, "app.py", cwd=work),
            pool.submit(run, *mypy, "-O", "json", "wrong.py", cwd=work, code=1),
            pool.submit(run, *pyright, "--outputjson", "wrong.py", cwd=work, code=1),
        ]
        said = [step.result()[0] for step in steps]
    lines = [json.loads(line) for line in said[2].splitlines()]
    same("mypy", {(d["line"], d["code"]) for d in lines}, expected("mypy", wrong))
    found = {
        (d["range"]["start"]["line"] + 1, d["rule"])
        for d in json.loads(said[3])["generalDiagnostics"]
    }
    same("pyright", found, expected("pyright", wrong))


def check_package(name: str, python: Path, made: Path) -> None:
    """Let one package from outside prove itself, away from every source."""
    work = made / f"work-{name}"
    work.mkdir()
    for file in ("app.py", "wrong.py"):
        shutil.copy(OUTSIDE / name / file, work)
    shutil.copy(OUTSIDE / "prove.py", made)
    settings = {"typeCheckingMode": "strict", "pythonVersion": "3.12"}
    (work / "pyrightconfig.json").write_text(json.dumps(settings))
    (work / "mypy.ini").write_text(f"[mypy]\ncache_dir={work}/cache\n")
    script = (made / "prove.py", f"outside_{name}", work, made / "env")
    _, said = run(python, "-I", *script, cwd=work)
    ran = PROVED.search(said)
    same("tests that ran", int(ran[1]) if ran else said, TESTS)
    check_types(python, work)
    source = OUTSIDE / name / "src" / f"outside_{name}" / "__init__.py"
    for right in (source, work / "app.py"):
        same(f"declarations in {right.name}", refusals(right.read_text("utf-8")), set())
    wrong = work / "wrong.py"
    wanted = expected("declarations", wrong)
    same("declarations", refusals(wrong.read_text("utf-8")), wanted)


def prove(made: Path) -> str:
    """Build ours once, then add the others one by one."""
    ours, theirs = made / "ours", made / "theirs"
    run("uv", "build", "-q", "--wheel", "-o", ours, cwd=ROOT)
    run("uv", "venv", "-q", "--python", sys.executable, made / "env", cwd=made)
    python = made / "env" / "bin" / "python"
    install = ("uv", "pip", "install", "-q", "--python", python, "--no-index")
    run(*install, "--find-links", ours, "dotmac-core", cwd=made)
    (wheel,) = ours.glob("*.whl")
    (installed,) = (made / "env").glob("lib/python*/site-packages/dotmac_core")
    before = digest(wheel), digest(installed)
    for name in PACKAGES:
        source = made / f"source-{name}"
        shutil.copytree(OUTSIDE / name, source)
        run("uv", "build", "-q", "--wheel", "-o", theirs, source, cwd=made)
        links = ("--find-links", ours, "--find-links", theirs)
        run(*install, *links, f"outside-{name}", cwd=made)
        check_package(name, python, made)
        same("our package", (digest(wheel), digest(installed)), before)
    return f"{len(PACKAGES)} packages from outside; ours stayed {before[0][:12]}"


def main() -> int:
    """Say what happened."""
    with tempfile.TemporaryDirectory() as made:
        try:
            print(prove(Path(made).resolve()))
        except WrongError as why:
            print(why)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
