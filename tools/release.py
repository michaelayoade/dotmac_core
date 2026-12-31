"""Build the wheel of Core 0.1 once, and judge that very file.

``docs/releases/0.1.md``, lines 3 to 5 of "Ready when". Run per candidate only;
this is no part of the gate.

    uv run --locked --group release python tools/release.py build <folder>
    uv run --locked python tools/release.py check <wheel>

``check`` judges the wheel against the commit that is checked out, then proves it on
each Python. It never builds it again.
"""

from __future__ import annotations

import base64
import csv
import hashlib
import importlib.metadata
import io
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from email.parser import Parser
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Final, cast

from declarations import refusals
from outside import CLEAN, SETTINGS, WrongError, digest, prove, run

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

ROOT: Final = Path(__file__).resolve().parent.parent
WALKS: Final = ROOT / "tests" / "outside" / "walks"
GIT: Final = shutil.which("git") or "git"
BUILD: Final = "build"
PAGE: Final = "the page"
CONSUMER: Final = "walks"
VERSION: Final = "0.1.0"
WHEEL: Final = f"dotmac_core-{VERSION}-py3-none-any.whl"
INFO: Final = f"dotmac_core-{VERSION}.dist-info"
PYTHONS: Final = ("3.12", "3.13")
#: What the one build is made with.
BUILT_WITH: Final = {"python": "3.12.15", "uv": "0.12.23", "hatchling": "1.27.0"}

#: Section 1 of the paper: the modules, and the names that each promises.
PROMISED: Final = {
    "__init__": "",
    "schema": "Record Schema Member schema_of Refused UnknownField SchemaFault "
    "RecordError",
    "declared": "Declared field is_declared",
    "record": "record_from values_of part_of",
    "values": "Values Value",
    "fields": "FieldType Field Accepted Rejected DefinitionError MISSING Missing "
    "Absence IsMissing IsNull WrongType TooSmall TooLarge absence",
    "text_field": "TextField TextFault IsEmpty ForbiddenCharacter TooShort TooLong",
    "decimal_field": "DecimalField DecimalFault DigitFault NotFinite "
    "TooManyWholeDigits TooManyPlaces",
    "integer_field": "IntegerField IntegerFault",
    "boolean_field": "BooleanField BooleanFault",
    "uuid_field": "UuidField UuidFault",
    "choice_field": "ChoiceField ChoiceFault",
    "nullable": "Nullable",
    "date_field": "DateField DateFault",
    "datetime_field": "DateTimeField DateTimeFault NotUtc",
    "kinds": "Kinds Kind ReadyKind KindWithSettings BUILT_IN Built KindFault "
    "UnknownKind WrongSetting",
    "conformance": "problems",
    "same": "",
    "unchangeable": "",
}
MODULES: Final = tuple(
    "dotmac_core" if one == "__init__" else f"dotmac_core.{one}" for one in PROMISED
)
#: What the metadata may say, besides the page.
METADATA: Final = {
    "Metadata-Version": "2.4",
    "Name": "dotmac-core",
    "Version": VERSION,
    "Summary": "Typed, immutable records with validation and fields that others "
    "can add",
    "License-Expression": "MIT",
    "License-File": "LICENSE",
    "Requires-Python": "<3.14,>=3.12",
    "Description-Content-Type": "text/markdown",
}
#: Runs in the empty environment: every promised name is where the paper says.
THERE: Final = """
import importlib, sys
missing = [
    f"missing: {module}.{name}"
    for module, _, names in (one.partition(":") for one in sys.argv[1:])
    for name in names.split()
    if not hasattr(importlib.import_module(module), name)
]
sys.exit("\\n".join(missing) or None)
"""


def git(*words: str) -> bytes:
    """Ask the repository; anything but success stops."""
    done = subprocess.run((GIT, *words), cwd=ROOT, capture_output=True, check=False)
    if done.returncode:
        raise WrongError(words, done.stderr.decode())
    return done.stdout


def build(out: Path, commit: str = "HEAD") -> Path:
    """Build the wheel from a commit alone, with the build tool of ``uv.lock``."""
    with_these = {
        "python": platform.python_version(),
        "uv": run("uv", "--version", cwd=ROOT)[0].split()[1],
        "hatchling": importlib.metadata.version("hatchling"),
    }
    if with_these != BUILT_WITH:
        raise WrongError(BUILD, f"with {with_these}, not {BUILT_WITH}")
    env = {
        name: value
        for name, value in CLEAN.items()
        if name != "SOURCE_DATE_EPOCH" and not name.startswith("HATCH")
    }
    with tempfile.TemporaryDirectory() as made:
        source = Path(made) / "source"
        held = io.BytesIO(git("archive", "--format=tar", commit))
        with tarfile.open(fileobj=held) as tar:
            tar.extractall(source, filter="data")
        command = ("uv", "build", "-q", "--wheel", "--no-build-isolation")
        where = ("--python", sys.executable, "-o", str(out.resolve()), "release")
        done = subprocess.run(
            (*command, *where), cwd=source, env=env, capture_output=True, check=False
        )
        if done.returncode:
            raise WrongError(command, done.stderr.decode())
    return out / WHEEL


def members(wheel: Path) -> list[tuple[str, bytes]]:
    """Give every file of a wheel, one that stands there twice also twice."""
    with zipfile.ZipFile(wheel) as made:
        return [(one.filename, made.read(one)) for one in made.infolist()]


def read_metadata(text: str) -> tuple[list[tuple[str, str]], str]:
    """Give the headers and the page of the metadata."""
    said = Parser().parsestr(text)
    return said.items(), cast("str", said.get_payload())


def page_of(wheel: Path) -> str:
    """Give the start page as the wheel holds it."""
    (text,) = (data for name, data in members(wheel) if name.endswith("/METADATA"))
    return read_metadata(text.decode())[1]


def _metadata(text: str, page: str) -> list[str]:
    headers, said = read_metadata(text)
    wrong = [f"a dependency: {v}" for name, v in headers if name == "Requires-Dist"]
    versions = [value for name, value in headers if name == "Version"]
    if versions != [VERSION]:
        wrong.append(f"version {', '.join(versions)}, not {VERSION}")
    skip = {"Requires-Dist", "Version"}
    found = sorted(one for one in headers if one[0] not in skip)
    wanted = sorted(one for one in METADATA.items() if one[0] not in skip)
    if found != wanted:
        wrong.append(f"other metadata: {sorted(set(found) ^ set(wanted))}")
    if said != page:
        wrong.append("the page in the metadata differs from release/README.md")
    return wrong


def _record(held: dict[str, bytes]) -> list[str]:
    listed = f"{INFO}/RECORD"
    said = {
        row[0]: row[1:]
        for row in csv.reader(held.get(listed, b"").decode().splitlines())
    }
    wanted = {
        name: [
            "sha256="
            + base64.urlsafe_b64encode(hashlib.sha256(data).digest())
            .rstrip(b"=")
            .decode(),
            str(len(data)),
        ]
        for name, data in held.items()
        if name != listed
    } | {listed: ["", ""]}
    return [] if said == wanted else ["RECORD does not list what the wheel holds"]


def judge(wheel: Path, commit: str) -> list[str]:
    """Line 3: say everything that is in the wheel and should not be, or is not."""
    found = members(wheel)
    held = dict(found)
    wrong = [] if wheel.name == WHEEL else [f"the file is not named {WHEEL}"]
    wrong += ["a file stands twice"] if len(held) != len(found) else []
    sources = {f"dotmac_core/{one}.py": f"src/dotmac_core/{one}.py" for one in PROMISED}
    sources["dotmac_core/py.typed"] = "src/dotmac_core/py.typed"
    licence = f"{INFO}/licenses/LICENSE"
    made = {f"{INFO}/{name}" for name in ("METADATA", "WHEEL", "RECORD")}
    wanted = set(sources) | made | {licence}
    wrong += [f"not in the release: {name}" for name in sorted(set(held) - wanted)]
    wrong += [f"missing: {name}" for name in sorted(wanted - set(held))]
    wrong += [
        f"differs from the commit: {name}"
        for name, source in sources.items()
        if name in held and held[name] != git("cat-file", "blob", f"{commit}:{source}")
    ]
    if held.get(licence, b"") != git("cat-file", "blob", f"{commit}:LICENSE"):
        wrong.append("the licence differs from LICENSE")
    page = git("cat-file", "blob", f"{commit}:release/README.md").decode()
    wrong += _metadata(held.get(f"{INFO}/METADATA", b"").decode(), page)
    about = read_metadata(held.get(f"{INFO}/WHEEL", b"").decode())[0]
    tool = f"hatchling {BUILT_WITH['hatchling']}"
    pure = sorted(one for one in about if one[0] != "Wheel-Version")
    tags = [("Root-Is-Purelib", "true"), ("Tag", "py3-none-any")]
    if pure != [("Generator", tool), *tags]:
        wrong.append(f"not a pure wheel built by {tool}: {pure}")
    return wrong + _record(held)


def install(made: Path, wheel: Path) -> Path:
    """Install the wheel alone in an empty environment; give its Python."""
    python = made.resolve() / "env" / "bin" / "python"
    run("uv", "venv", "-q", "--python", sys.executable, made / "env", cwd=ROOT)
    where = ("--python", python, "--no-index", wheel.resolve())
    run("uv", "pip", "install", "-q", *where, cwd=ROOT)
    return python


def _typed(python: Path, work: Path, *files: str | Path) -> None:
    (work / "pyrightconfig.json").write_text(
        f'{{"typeCheckingMode": "strict", '
        f'"pythonVersion": "{SETTINGS["pythonVersion"]}"}}'
    )
    mypy = (sys.executable, "-m", "mypy", "--strict", "--cache-dir=/dev/null")
    run(*mypy, "--python-executable", python, *files, cwd=work)
    pyright = (sys.executable, "-m", "pyright", "-p", work, "--pythonpath", python)
    run(*pyright, *files, cwd=work)


def examples(python: Path, page: str, work: Path) -> None:
    """Line 5: run and type-check the examples of the page, as the one program."""
    # One group in the pattern: each find is its text.
    find: Callable[[str], list[str]] = re.compile(
        r"^```python\n(.*?)^```$", re.MULTILINE | re.DOTALL
    ).findall
    blocks = find(page)
    if not blocks:
        raise WrongError(PAGE, "no example")
    (work / "page.py").write_text("\n".join(blocks), "utf-8")
    run(python, "-I", "page.py", cwd=work)
    _typed(python, work, "page.py")


def names(python: Path, work: Path) -> None:
    """Line 5: every promised name is there, also for the type checkers."""
    pairs = [
        (f"dotmac_core.{module}", said.split())
        for module, said in PROMISED.items()
        if said
    ]
    asked = (f"{module}:{' '.join(said)}" for module, said in pairs)
    run(python, "-I", "-c", THERE, *asked, cwd=work)
    lines = [f"from {module} import {', '.join(said)}" for module, said in pairs]
    all_names = ", ".join(name for _, said in pairs for name in said)
    (work / "names.py").write_text("\n".join([*lines, f"_ = ({all_names})", ""]))
    _typed(python, work, "names.py")


def consumer(python: Path, made: Path, source: Path = WALKS) -> None:
    """Line 4: the consumer of the release installs, runs and passes the checkers."""
    if not source.is_dir():
        raise WrongError(CONSUMER, f"{source.name}: the consumer is not there")
    work, theirs = made / "walks-work", made / "theirs"
    work.mkdir()
    copied = made / "walks-source"
    shutil.copytree(source, copied)
    run("uv", "build", "-q", "--wheel", "-o", theirs, copied, cwd=made)
    where = ("--python", python, "--no-index", "--find-links", theirs)
    run("uv", "pip", "install", "-q", *where, "outside-walks", cwd=made)
    shutil.copy(source / "app.py", work)
    run(python, "-I", "app.py", cwd=work)
    (installed,) = python.parent.parent.glob("lib/python*/site-packages/outside_walks")
    _typed(python, work, "app.py", installed)
    for one in (source / "app.py", *sorted((source / "src").rglob("*.py"))):
        if refused := refusals(one.read_text("utf-8")):
            raise WrongError(one.name, f"declarations: {refused}")


def proof(wheel: Path) -> int:
    """Lines 4 and 5 on the Python that runs this; say every failure."""
    wheel = wheel.resolve()
    failed = 0
    with tempfile.TemporaryDirectory() as made:
        place = Path(made).resolve()
        python = install(place, wheel)
        (tree,) = (place / "env").glob("lib/python*/site-packages/dotmac_core")
        print(f"Python {platform.python_version()}, installed tree {digest(tree)}")
        for folder in ("points", "page", "names"):
            (place / folder).mkdir()
        alone: tuple[str | Path, ...]
        alone = (sys.executable, ROOT / "tools" / "install.py", wheel, *MODULES)
        steps: list[tuple[str, Callable[[], object]]] = [
            ("installs alone", partial(run, *alone, cwd=ROOT)),
            ("points, pairs", partial(prove, place / "points", wheel, MODULES)),
            ("walks", partial(consumer, python, place)),
            ("examples", partial(examples, python, page_of(wheel), place / "page")),
            ("names", partial(names, python, place / "names")),
        ]
        for what, step in steps:
            try:
                step()
            except WrongError as why:
                failed = 1
                print(f"FAIL  {what}\n{why}")
            else:
                print(f"pass  {what}")
    return failed


def check(wheel: Path) -> int:
    """Lines 3 to 5 for one file and the commit that is checked out."""
    if git("status", "--porcelain"):
        print("FAIL  the tree has changes: the evidence is for one commit")
        return 1
    commit = git("rev-parse", "HEAD").decode().strip()
    before = digest(wheel)
    one = hashlib.sha256(wheel.read_bytes()).hexdigest()
    held = {"uv.lock": ROOT / "uv.lock", "tools": ROOT / "tools"}
    print(f"commit {commit}\nwheel sha256 {one}")
    for what, place in held.items():
        print(f"{what} {digest(place)}")
    wrong = judge(wheel, commit)
    print("\n".join(["FAIL  line 3", *wrong] if wrong else ["pass  line 3"]))
    failed = bool(wrong)
    env = {name: value for name, value in os.environ.items() if name != "VIRTUAL_ENV"}
    for version in PYTHONS:
        command = ("uv", "run", "-q", "--locked", "--isolated", "--python", version)
        proved = subprocess.run(
            (*command, "python", __file__, "proof", str(wheel.resolve())),
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        print(f"Python {version}\n{proved.stdout}{proved.stderr}")
        failed |= bool(proved.returncode)
    if digest(wheel) != before:
        print("FAIL  the wheel changed")
        return 1
    return int(failed)


def main(argv: Sequence[str]) -> int:
    """Run one of ``build``, ``check`` and ``proof``."""
    match list(argv):
        case ["build", folder]:
            made = build(Path(folder))
            print(f"{made}\nsha256 {hashlib.sha256(made.read_bytes()).hexdigest()}")
            return 0
        case ["check", wheel]:
            return check(Path(wheel))
        case ["proof", wheel]:
            return proof(Path(wheel))
        case _:
            print("usage: release.py build <folder> | check <wheel>; nothing ran")
            return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except WrongError as why:
        print(why)
        sys.exit(1)
