"""Run a program of this consumer and say which installed dotmac-core it ran on.

    python proof.py WHEEL PROGRAM.py

Stops unless dotmac_core lies in this environment's site-packages, was installed from
exactly this wheel (pip's own record), its folder holds the wheel's files and no other
(compiled files in __pycache__ aside), and unless PYTHONPATH and MYPYPATH are unset.
Afterwards every loaded module of dotmac_core must be from there.
Prints no path of this machine: locations are said from the environment's folder.
"""

import hashlib
import json
import os
import runpy
import sys
import sysconfig
import zipfile
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path
from typing import NoReturn, cast

SITE = Path(sysconfig.get_path("purelib")).resolve()


def refuse(reason: str) -> NoReturn:
    sys.exit(f"PROOF refused: {reason}")


def recorded_digest(text: str | None) -> str:
    """The digest that pip noted when it installed from a file; "" if it noted none."""
    found: object = json.loads(text or "{}")
    for key in ("archive_info", "hashes", "sha256"):
        if not isinstance(found, dict):
            return ""
        found = cast("dict[str, object]", found).get(key)
    return found if isinstance(found, str) else ""


def before(wheel: Path) -> str:
    for name in ("PYTHONPATH", "MYPYPATH"):
        if name in os.environ:
            refuse(f"{name} is set")
    try:
        installed = distribution("dotmac-core")
        digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
    except PackageNotFoundError:
        refuse("dotmac-core is not installed")
    except OSError:
        refuse("the wheel cannot be read")
    if recorded_digest(installed.read_text("direct_url.json")) != digest:
        refuse("dotmac-core was not installed from this wheel")
    import dotmac_core

    file: str | None = getattr(dotmac_core, "__file__", None)
    if file is None or not Path(file).resolve().is_relative_to(SITE):
        refuse("dotmac_core is not the one in site-packages")
    with zipfile.ZipFile(wheel) as inside:
        names = {
            one
            for one in inside.namelist()
            if one.startswith("dotmac_core/") and not one.endswith("/")
        }
        there = {
            one.relative_to(SITE).as_posix()
            for one in (SITE / "dotmac_core").rglob("*")
            if not one.is_dir() and "__pycache__" not in one.parts
        }
        differ = [
            one
            for one in names & there
            if inside.read(one) != (SITE / one).read_bytes()
        ]
    for what, which in (
        ("added to the installed package", there - names),
        ("missing from the installed package", names - there),
        ("installed files that differ from the wheel", set(differ)),
    ):
        if which:
            refuse(f"{what}: {sorted(which)}")
    if not names:
        refuse("the wheel holds no file of dotmac_core")
    where = (SITE / "dotmac_core").relative_to(Path(sys.prefix).resolve())
    return (
        f"PROOF dotmac-core {installed.version} at {where.as_posix()}, installed from "
        f"wheel sha256 {digest}, {len(names)} of {len(names)} files equal, none added"
    )


def after() -> None:
    files = [
        getattr(module, "__file__", None)
        for name, module in list(sys.modules.items())
        if name.split(".")[0] == "dotmac_core"
    ]
    elsewhere = sum(
        file is None or not Path(file).resolve().is_relative_to(SITE) for file in files
    )
    if elsewhere:
        refuse(f"{elsewhere} loaded modules of dotmac_core are from elsewhere")
    print(
        f"PROOF {len(files)} loaded modules of dotmac_core, all from site-packages",
        file=sys.stderr,
    )


def main() -> None:
    if len(sys.argv) != 3:
        refuse("say the wheel and the program")
    wheel, program = Path(sys.argv[1]), sys.argv[2]
    print(before(wheel), file=sys.stderr)
    sys.argv = [program]
    try:
        runpy.run_path(program, run_name="__main__")
    finally:
        after()


if __name__ == "__main__":
    main()
