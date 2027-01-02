"""Build the wheel of Core 0.2 once, and judge that very file.

``docs/releases/0.2.md``, lines 3 to 5 of "Ready when". Run per candidate only;
this is no part of the gate. First fill the cache, for both Pythons: some of the
locked tools have files of their own for each. What comes after works offline.

    for python in 3.12.15 3.13; do
        uv run --isolated --locked --only-group dev --only-group release \
            --python $python python --version
    done
    uv run --offline --isolated --locked --only-group release \
        --python 3.12.15 python tools/release.py build <folder>
    uv run --offline --isolated --locked --only-group release \
        --python 3.12.15 python tools/release.py check <wheel>

``check`` clones the commit that is checked out and takes everything from the clone:
this tool, its tests, the consumers and the start page. It judges a private copy of
the wheel and never builds it again. It believes only what a step says it did.

Two consumers say what they show, a line for each row of section 2 of their paper:
``tests/outside/walks``, that of 0.1 and unchanged, and ``tests/outside/catalogue``,
whose ``wrong.py`` is only type-checked: refused at its marked lines and no other.

What it is for: the check finds every mistake of ours and every wheel that isn't what
the commit says; it doesn't defend against somebody who changes files on the same
machine while it runs, or who commits a consumer that lies: the reader of line 7
judges the consumer.
"""

from __future__ import annotations

import ast
import base64
import hashlib
import importlib.metadata
import io
import json
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tokenize
import zipfile
from collections import Counter
from email.parser import Parser
from pathlib import Path
from typing import TYPE_CHECKING, Final, NamedTuple, cast

from declarations import refusals
from outside import (
    CLEAN,
    SETTINGS,
    WrongError,
    digest,
    prove,
    read,
    run,
    same,
    success,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

ROOT: Final = Path(__file__).resolve().parent.parent
#: The locked tools alone; the project is neither built nor installed.
GROUPS: Final = ("--only-group", "dev", "--only-group", "release")
#: The signatures of the promised names, and the codes and settings of ``BUILT_IN``.
SURFACE: Final = ROOT / "tools" / "surface.txt"
#: Statements that are only what stands in them.
_COMPOUND: Final = (
    ast.If,
    ast.For,
    ast.AsyncFor,
    ast.While,
    ast.With,
    ast.AsyncWith,
    ast.Try,
    ast.TryStar,
    ast.Match,
)
#: What ends a line that both type checkers refuse.
_MARK: Final = re.compile(r"# expect-mypy: ([\w-]+) expect-pyright: (\w+)$")
#: A fence, also in a block quote or a list: only the plain ``python`` one counts.
_FENCE: Final = re.compile(r"^[ \t>]*(?:(?:[-*+]|\d+[.)])[ \t]+)?(?:```|~~~)")
OUTSIDE: Final = ROOT / "tests" / "outside"
WALKS: Final = OUTSIDE / "walks"
CATALOGUE: Final = OUTSIDE / "catalogue"
#: The commit of the qualified 0.1.0: what it promised stays, and what proves it.
BEFORE: Final = "38c6dd57b7933eb5f1c675459259d0b8f9a4c2d3"
KEPT: Final = tuple(
    f"tests/outside/{o}" for o in ("walks", "points", "pairs", "prove.py")
)
RESULT: Final = "RESULT"
GIT: Final = shutil.which("git") or "git"
BUILD: Final = "build"
PAGE: Final = "the page"
CONSUMER: Final = "a consumer"
FROZEN: Final = "the wheel"
TESTS_OF_IT: Final = "the tests of the tool"
VERSION: Final = "0.2.0"
WHEEL: Final = f"dotmac_core-{VERSION}-py3-none-any.whl"
INFO: Final = f"dotmac_core-{VERSION}.dist-info"
PYTHONS: Final = ("3.12", "3.13")
#: The tests of ``points`` and ``pairs``, which ``tests/outside/prove.py`` holds.
PROOFS: Final = sorted(
    [
        "test_it_is_the_installed_package",
        "test_the_kind_has_no_problems",
        "test_good_values_from_every_source",
        "test_the_same_fault_from_every_source",
        "test_a_default_that_is_said_counts_as_given",
        "test_null_only_where_it_is_allowed",
        "test_a_record_is_like_every_other",
        "test_what_is_needed_cannot_be_left_out",
        "test_what_an_application_does_not_allow_does_not_exist",
    ]
)
#: The page's examples, one for each thing a user does: rows of section 2 may share
#: one. The headings are the page's own.
EXAMPLES_AT_LEAST: Final = 11
#: What the consumer of 0.1 says: its rows, and each fault and refusal.
WALKS_SHOW: Final = frozenset(
    f"shown {row}"
    for row in [
        "records",
        "refusals",
        "defaults",
        "own-kind",
        "strangers",
        "from-data",
        "wrong-shapes",
        "wrong-kinds",
    ]
) | frozenset(
    f"fault {name}"
    for name in [
        "IsMissing",
        "IsNull",
        "WrongType",
        "TooSmall",
        "TooLarge",
        "IsEmpty",
        "ForbiddenCharacter",
        "TooShort",
        "TooLong",
        "NotFinite",
        "TooManyWholeDigits",
        "TooManyPlaces",
        "NotUtc",
        "Refused",
        "UnknownField",
        "UnknownKind",
        "WrongSetting",
        "RecordError",
        "DefinitionError",
    ]
)
#: What the consumer of 0.2 refuses. ``Graph`` makes all but two of these refusals, and
#: after each of its own the application's graphs are made again.
CATALOGUE_REFUSES: Final = frozenset(
    [
        "two-owners",
        "owner-circle",
        "unknown-target",
        "wrong-revision",
        "not-there",
        "other-class",
        "dangling-way-back",
        "conflicting-moves",
        "required-left-out",
        "twice-there",
        "default-left-out",
        "same-way-back",
        "two-ways-back",
        "way-back-is-field",
        "hidden-reference",
    ]
)
CATALOGUE_SHOW: Final = (
    frozenset(
        f"shown {row}"
        for row in [
            "types",
            "identity",
            "links",
            "rows",
            "tree",
            "authors",
            "order",
            "left-out",
            "never-seen",
            "lifecycle",
        ]
    )
    | frozenset(f"refused {row}" for row in CATALOGUE_REFUSES)
    | frozenset(
        f"recovered {row}"
        for row in CATALOGUE_REFUSES - {"conflicting-moves", "twice-there"}
    )
)


class Consumer(NamedTuple):
    """What the files beside a consumer's package are; any other is a file it uses."""

    #: Each is run and has to load the package.
    programs: tuple[str, ...]
    #: Never run: both type checkers refuse its marked lines.
    marked: tuple[str, ...] = ()
    #: The author's own, not judged and not there for the programs.
    instruments: tuple[str, ...] = ()


CONSUMERS: Final = {
    "walks": Consumer(("app.py",)),
    # Both instruments take the package as a whole, to say which one is installed and to
    # plant mistakes in a copy of it. The first also has a cast.
    "catalogue": Consumer(
        ("app.py", "recovery.py"), ("wrong.py",), ("proof.py", "package_plants.py")
    ),
}
#: The tests of this tool by their full names; each has to pass for a candidate.
TOOL_TESTS: Final = (
    "test_the_good_one_passes_and_is_built_twice_alike",
    "test_a_wrong_wheel_is_refused[too many]",
    "test_a_wrong_wheel_is_refused[missing]",
    "test_a_wrong_wheel_is_refused[changed]",
    "test_a_wrong_wheel_is_refused[licence]",
    "test_a_wrong_wheel_is_refused[dependency]",
    "test_a_wrong_wheel_is_refused[version]",
    "test_a_wrong_wheel_is_refused[page]",
    "test_the_examples_of_the_page_run_and_are_typed",
    "test_an_example_that_fails_is_refused[does not run]",
    "test_an_example_that_fails_is_refused[wrong type]",
    "test_a_page_without_examples_is_refused",
    "test_every_promised_name_is_there",
    "test_a_promised_name_that_is_not_there_is_refused",
    "test_a_missing_consumer_is_refused",
    "test_a_consumer_that_does_nothing_is_refused[empty]",
    "test_a_consumer_that_does_nothing_is_refused[ends early]",
    "test_a_consumer_that_does_nothing_is_refused[without its package]",
    "test_what_a_consumer_shows_is_read[nothing]",
    "test_what_a_consumer_shows_is_read[everything]",
    "test_a_whole_result_lacks_nothing",
    "test_a_step_that_is_missing_or_short_is_refused[alone]",
    "test_a_step_that_is_missing_or_short_is_refused[examples]",
    "test_a_step_that_is_missing_or_short_is_refused[names]",
    "test_a_step_that_is_missing_or_short_is_refused[pairs]",
    "test_a_step_that_is_missing_or_short_is_refused[points]",
    "test_a_step_that_is_missing_or_short_is_refused[surface]",
    "test_a_step_that_is_missing_or_short_is_refused[walks]",
    "test_a_proof_that_says_nothing_is_refused[nothing]",
    "test_a_proof_that_says_nothing_is_refused[a word]",
    "test_a_proof_that_says_nothing_is_refused[an empty result]",
    "test_a_type_checker_that_says_nothing_is_refused",
    "test_the_consumers_come_from_the_commit_alone",
    "test_a_wheel_that_was_replaced_is_refused",
    "test_a_wheel_replaced_between_installations_fails",
    "test_a_changed_installed_tree_is_refused",
    "test_the_papers_of_the_wheel_are_exact[second version]",
    "test_the_papers_of_the_wheel_are_exact[text after]",
    "test_the_papers_of_the_wheel_are_exact[twice]",
    "test_a_doubled_line_in_record_is_refused[other]",
    "test_a_doubled_line_in_record_is_refused[same]",
    "test_bytes_outside_the_listed_files_are_refused",
    "test_a_wheel_that_is_there_already_is_not_built_over",
    "test_the_tests_of_the_tool_are_these",
    "test_every_test_of_the_tool_must_have_passed",
    "test_the_headings_are_those_of_the_page",
    "test_a_page_whose_examples_can_not_be_counted_is_refused[too few]",
    "test_a_page_whose_examples_can_not_be_counted_is_refused[other fence]",
    "test_a_page_whose_examples_can_not_be_counted_is_refused[tilde]",
    "test_a_page_whose_examples_can_not_be_counted_is_refused[quoted]",
    "test_a_page_whose_examples_can_not_be_counted_is_refused[in a list]",
    "test_a_consumer_with_a_link_is_refused[a file]",
    "test_a_consumer_with_a_link_is_refused[a folder]",
    "test_a_consumer_with_a_link_is_refused[the consumer]",
    "test_an_example_that_does_nothing_is_refused[empty]",
    "test_an_example_that_does_nothing_is_refused[comment]",
    "test_an_example_that_does_nothing_is_refused[pass]",
    "test_an_example_that_does_nothing_is_refused[text]",
    "test_an_example_that_does_nothing_is_refused[import]",
    "test_an_example_that_does_nothing_is_refused[if]",
    "test_an_example_that_does_nothing_is_refused[loop]",
    "test_an_example_that_does_nothing_is_refused[try]",
    "test_the_copy_for_the_outside_packages_is_the_wheel",
    "test_a_failure_that_was_seen_is_final",
    "test_a_note_on_an_entry_is_refused[comment]",
    "test_a_note_on_an_entry_is_refused[extra]",
    "test_the_consumer_shows_every_row_of_the_paper",
    "test_a_changed_promise_is_seen[a code]",
    "test_a_changed_promise_is_seen[a default]",
    "test_a_changed_promise_is_seen[a method]",
    "test_a_changed_promise_is_seen[a parameter]",
    "test_a_changed_promise_is_seen[a setting]",
    "test_a_changed_promise_is_seen[another field]",
    "test_a_changed_promise_is_seen[kinds swapped]",
    "test_a_changed_promise_is_seen[positional only]",
    "test_a_changed_promise_is_seen[a parameter of 0.2]",
    "test_a_changed_promise_is_seen[a type of a union of 0.2]",
    "test_a_surface_that_differs_from_the_promise_is_refused",
    "test_every_promised_name_stands_on_the_page",
    "test_a_file_beside_the_program_is_run_and_judged",
    "test_a_file_beside_the_program_is_refused[a declaration]",
    "test_a_file_beside_the_program_is_refused[a module as a whole]",
    "test_a_file_beside_the_program_is_refused[a name not promised]",
    "test_a_file_beside_the_program_is_refused[a type]",
    "test_a_name_that_is_hidden_does_not_count[closed]",
    "test_a_name_that_is_hidden_does_not_count[open]",
    "test_any_cast_and_suppression_are_seen[Any]",
    "test_any_cast_and_suppression_are_seen[Any by the module]",
    "test_any_cast_and_suppression_are_seen[Any in text]",
    "test_any_cast_and_suppression_are_seen[Any renamed]",
    "test_any_cast_and_suppression_are_seen[a star]",
    "test_any_cast_and_suppression_are_seen[cast]",
    "test_any_cast_and_suppression_are_seen[cast by the module]",
    "test_any_cast_and_suppression_are_seen[mypy off]",
    "test_any_cast_and_suppression_are_seen[noqa]",
    "test_any_cast_and_suppression_are_seen[pyright ignore]",
    "test_any_cast_and_suppression_are_seen[pyright off]",
    "test_any_cast_and_suppression_are_seen[type ignore]",
    "test_words_that_only_look_loose_are_not_refused",
    "test_a_loose_file_of_the_consumer_is_refused[app.py]",
    "test_a_loose_file_of_the_consumer_is_refused[src/outside_walks/more.py]",
    "test_a_step_that_is_missing_or_short_is_refused[catalogue]",
    "test_the_catalogue_shows_every_row_of_its_paper",
    "test_the_names_are_those_of_the_paper",
    "test_both_programs_and_the_marked_file_of_the_catalogue_are_judged",
    "test_a_spoiled_catalogue_is_refused[a cast elsewhere]",
    "test_a_spoiled_catalogue_is_refused[a further file with a wrong type]",
    "test_a_spoiled_catalogue_is_refused[a private name in the marked file]",
    "test_a_spoiled_catalogue_is_refused[a second program without its package]",
    "test_a_spoiled_catalogue_is_refused[a suppression in the marked file]",
    "test_a_spoiled_catalogue_is_refused[proof used by a program]",
    "test_a_spoiled_catalogue_is_refused[plants used by a program]",
    "test_a_spoiled_catalogue_is_refused[no proof]",
    "test_a_spoiled_catalogue_is_refused[no plants]",
    "test_a_spoiled_catalogue_is_refused[no marked file]",
    "test_a_spoiled_catalogue_is_refused[no second program]",
    "test_a_marked_file_that_says_otherwise_is_refused[accepted where marked]",
    "test_a_marked_file_that_says_otherwise_is_refused[another code of mypy]",
    "test_a_marked_file_that_says_otherwise_is_refused[another rule of Pyright]",
    "test_a_marked_file_that_says_otherwise_is_refused[nothing marked]",
    "test_a_marked_file_that_says_otherwise_is_refused[only one checker named]",
    "test_a_marked_file_that_says_otherwise_is_refused[refused without a mark]",
    "test_a_marked_file_that_says_otherwise_is_refused[twice on a line]",
    "test_a_marked_file_that_says_otherwise_is_refused[words after a mark]",
    "test_what_0_1_promised_is_kept",
    "test_a_changed_consumer_of_0_1_is_seen[walks/app.py]",
    "test_a_changed_consumer_of_0_1_is_seen[points/new.py]",
    "test_a_changed_consumer_of_0_1_is_seen[prove.py]",
)
#: What the one build is made with.
BUILT_WITH: Final = {"python": "3.12.15", "uv": "0.12.23", "hatchling": "1.27.0"}

#: Section 1 of both papers: the modules, and the names that each promises.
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
    "doctype": "define DocType AnyDocType Defined",
    "snapshot": "Ref Snapshot ID BESIDE",
    "description": "Description Constraint constraints_of",
    "link": "Link OnDelete LinkFault WrongTarget Pointer link_of",
    "structure": "Owned Tree Reverse Structure check_structures",
    "registry": "Registry Owner UnknownDocType",
    "graph": "Graph Connection Inactive Bond",
    "lifecycle": "Lifecycle NoLifecycle Life Move MoveFault UnknownState UnknownMove "
    "NotFromHere Blocked",
}
MODULES: Final = tuple(
    "dotmac_core" if one == "__init__" else f"dotmac_core.{one}" for one in PROMISED
)
NAMES: Final = [
    f"dotmac_core.{module}.{name}"
    for module, said in PROMISED.items()
    for name in said.split()
]


def must_show(examples: Sequence[str]) -> dict[str, list[str]]:
    """Give what each step of a proof has to say that it saw, on each Python."""
    return {
        "alone": sorted(MODULES),
        "walks": sorted(WALKS_SHOW),
        "catalogue": sorted({*CATALOGUE_SHOW, *marks(CATALOGUE / "wrong.py")}),
        "points": PROOFS,
        "pairs": PROOFS,
        "examples": list(examples),
        "names": sorted(NAMES),
        "surface": SURFACE.read_text("utf-8").splitlines(),
    }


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
#: Runs in the empty environment: each promised name that is where the paper says.
THERE: Final = """
import importlib, sys
print("python", "%d.%d.%d" % sys.version_info[:3])
for one in sys.argv[1:]:
    module, _, names = one.partition(":")
    for name in names.split():
        if hasattr(importlib.import_module(module), name):
            print(f"there {module}.{name}")
        else:
            print(f"missing: {module}.{name}", file=sys.stderr)
            sys.exit(1)
"""
#: Runs in the empty environment: one line for each thing that a user's code or
#: stored data can depend on. Annotations are left to the type checkers.
SHAPE: Final = """
import importlib, inspect, sys, types, typing

def said(value):
    return f"={value!r}" if type(value) in (int, str, bool, type(None)) else "=..."

def takes(call):
    out = []
    for one in inspect.signature(call).parameters.values():
        mark = {
            "POSITIONAL_ONLY": "pos ",
            "KEYWORD_ONLY": "kw ",
            "VAR_POSITIONAL": "*",
            "VAR_KEYWORD": "**",
        }
        rest = "" if one.default is one.empty else said(one.default)
        out.append(f"{mark.get(one.kind.name, '')}{one.name}{rest}")
    return f"({', '.join(out)})"

def members(cls, where):
    ours = [one for one in cls.__mro__ if one.__module__.startswith("dotmac_core")]
    held = {}
    for one in reversed(ours):
        for name, value in vars(one).items():
            if not name.startswith("_"):
                held[name] = value
        for name in getattr(one, "__annotations__", {}):
            if not name.startswith("_"):
                held.setdefault(name, None)
    for name, value in held.items():
        if isinstance(value, property):
            yield f"{where}.{name} property"
        elif inspect.isfunction(value):
            yield f"{where}.{name}{takes(value)}"
        else:
            yield f"{where}.{name}"

def shape(where, value):
    alias = getattr(value, "__value__", None)
    if alias is not None:
        union = typing.get_origin(alias) in (typing.Union, types.UnionType)
        parts = alias.__args__ if union else (alias,)
        names = sorted(
            str(one) if typing.get_args(one) and not union else one.__name__
            for one in parts
        )
        yield f"{where} = {' | '.join(names)}"
    elif isinstance(value, type):
        protocol = getattr(value, "_is_protocol", False)
        yield f"{where}{'' if protocol else takes(value.__init__)}"
        yield from members(value, where)
    elif inspect.isfunction(value):
        yield f"{where}{takes(value)}"
    else:
        yield f"{where}: {type(value).__name__}"

lines = []
for one in sys.argv[1:]:
    module, _, names = one.partition(":")
    for name in names.split():
        value = getattr(importlib.import_module(module), name)
        where = f"{module.removeprefix('dotmac_core.')}.{name}"
        lines += shape(where, value)
for kind in importlib.import_module("dotmac_core.kinds").BUILT_IN:
    settings = kind.settings
    members = () if settings is None else settings.members
    told = ", ".join(
        f"{one.name}: {one.value_type.__name__}"
        + ("" if one.required else said(one.default))
        + (" or null" if one.takes_null else "")
        for one in members
    ) or "none"
    # What it builds: a required setting of these kinds is a whole number.
    given = {one.name: 1 for one in members if one.required}
    built = kind.build(given, null=False)
    made = type(getattr(built, "value", built)).__name__
    lines.append(f"built-in {kind.code}: {made}; {told}")
print("python", "%d.%d.%d" % sys.version_info[:3])
print("\\n".join(f"surface {line}" for line in sorted(lines)))
"""
#: Runs a program, then says on which Python and whether its package was loaded.
WALK: Final = """
import os, runpy, sys
program, name = sys.argv[1:]
sys.argv = [program]
sys.path.insert(0, os.getcwd())
try:
    runpy.run_path(program, run_name="__main__")
except SystemExit as done:
    if done.code:
        raise
package = sys.modules.get(name)
if package is not None and "site-packages" in str(package.__file__):
    print("loaded", name)
print("python", "%d.%d.%d" % sys.version_info[:3])
"""


class Seen(NamedTuple):
    """What a step saw, and on which Python."""

    python: str
    found: list[str]


def git(*words: str, at: Path = ROOT) -> bytes:
    """Ask the repository; anything but success stops."""
    done = subprocess.run((GIT, *words), cwd=at, capture_output=True, check=False)
    if done.returncode:
        raise WrongError(words, done.stderr.decode())
    return done.stdout


def offline() -> dict[str, str]:
    """Give an environment in which ``uv`` takes only what the lock put in its cache."""
    keep = {"UV_CACHE_DIR", "UV_PYTHON_INSTALL_DIR"}
    env = {
        name: value
        for name, value in CLEAN.items()
        if name in keep or not name.startswith(("UV_", "PYTHON", "VIRTUAL_ENV"))
    }
    return env | {"UV_OFFLINE": "1", "UV_NO_CONFIG": "1"}


def build(out: Path, commit: str = "HEAD") -> Path:
    """Build the wheel from a commit alone, with the build tool of ``uv.lock``."""
    if (out / WHEEL).exists():
        raise WrongError(BUILD, f"{out / WHEEL} is already there")
    with_these = {
        "python": platform.python_version(),
        "uv": run("uv", "--version", cwd=ROOT)[0].split()[1],
        "hatchling": importlib.metadata.version("hatchling"),
    }
    if with_these != BUILT_WITH:
        raise WrongError(BUILD, f"with {with_these}, not {BUILT_WITH}")
    env = {
        name: value
        for name, value in offline().items()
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
        other = Counter(found) - Counter(wanted) + (Counter(wanted) - Counter(found))
        wrong.append(f"other metadata: {sorted(other)}")
    if said != page:
        wrong.append("the page in the metadata differs from release/README.md")
    return wrong


def _record(text: str, held: dict[str, bytes]) -> list[str]:
    listed = f"{INFO}/RECORD"
    wanted = [f"{listed},,"]
    for name, data in held.items():
        number = base64.urlsafe_b64encode(hashlib.sha256(data).digest())
        if name != listed:
            line = f"{name},sha256={number.rstrip(b'=').decode()},{len(data)}"
            wanted.append(line)
    if sorted(text.split("\n")) != sorted([*wanted, ""]):
        return ["RECORD does not list each file once and rightly"]
    return []


def _beside(wheel: Path) -> list[str]:
    """Say whether the file holds anything but its listed files, one after another."""
    data = wheel.read_bytes()
    with zipfile.ZipFile(wheel) as made:
        listed, directory = made.infolist(), made.start_dir
    if any(one.comment or one.extra for one in listed):
        return ["a note on an entry"]
    end = 0
    for one in listed:
        head = data[end : end + 30]
        if one.header_offset != end or head[:4] != b"PK\x03\x04" or one.flag_bits & 8:
            return ["bytes beside the listed files"]
        name_length, extra = (
            int.from_bytes(head[at : at + 2], "little") for at in (26, 28)
        )
        name = data[end + 30 : end + 30 + name_length]
        if name != one.filename.encode() or extra:
            return ["a file is named two ways"]
        end += 30 + name_length + one.compress_size
    tail = data[-22:]
    if end != directory or tail[:4] != b"PK\x05\x06" or tail[-2:] != b"\0\0":
        return ["bytes beside the listed files"]
    return []


def _exact(page: str) -> dict[str, str]:
    """Give the papers of the wheel as they have to be, to the letter."""
    headers = "".join(f"{name}: {value}\n" for name, value in METADATA.items())
    tool = f"hatchling {BUILT_WITH['hatchling']}"
    return {
        "METADATA": f"{headers}\n{page}",
        "WHEEL": f"Wheel-Version: 1.0\nGenerator: {tool}\n"
        "Root-Is-Purelib: true\nTag: py3-none-any\n",
    }


def unkept(commit: str, before: str = BEFORE, repository: Path = ROOT) -> list[str]:
    """Say what of 0.1 a commit changed: its consumers, and what it promised."""
    asked = ("diff", "--name-only", "--no-renames", before, commit, "--", *KEPT)
    changed = git(*asked, at=repository).decode().splitlines()
    then, now = (
        git("show", f"{one}:tools/surface.txt", at=repository).decode().splitlines()
        for one in (before, commit)
    )
    wrong = [f"changed since 0.1: {one}" for one in changed]
    return wrong + [f"no longer promised: {one}" for one in then if one not in now]


def judge(wheel: Path, commit: str) -> list[str]:
    """Line 3: say everything that is in the wheel and should not be, or is not."""
    try:
        beside = _beside(wheel)
    except (zipfile.BadZipFile, OSError) as why:
        return [f"not a wheel: {why}"]
    found = members(wheel)
    held = dict(found)
    wrong = [] if wheel.name == WHEEL else [f"the file is not named {WHEEL}"]
    wrong += ["a file stands twice"] if len(held) != len(found) else []
    wrong += beside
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
    wrong += [f"the page doesn't name {name}" for name in unnamed(page)]
    papers = {
        name: held.get(f"{INFO}/{name}", b"").decode()
        for name in ("METADATA", "WHEEL", "RECORD")
    }
    said = _metadata(papers["METADATA"], page)
    exact = _exact(page)
    wrong += said
    wrong += [
        f"{name} is not written as expected"
        for name, text in exact.items()
        if papers[name] != text and not (name == "METADATA" and said)
    ]
    return wrong + _record(papers["RECORD"], held)


def freeze(wheel: Path, into: Path) -> tuple[Path, str]:
    """Take one private copy of the wheel, and its number."""
    data = wheel.read_bytes()
    copy = into / "frozen" / wheel.name
    copy.parent.mkdir()
    copy.write_bytes(data)
    copy.chmod(0o400)
    return copy, hashlib.sha256(data).hexdigest()


def frozen(copy: Path, number: str) -> None:
    """Stop unless the private copy still has its number."""
    if hashlib.sha256(copy.read_bytes()).hexdigest() != number:
        raise WrongError(FROZEN, "the wheel changed")


def tree_of(wheel: Path, into: Path) -> str:
    """Give the number that the installed package has to have."""
    for name, data in members(wheel):
        if name.startswith("dotmac_core/"):
            (into / name).parent.mkdir(parents=True, exist_ok=True)
            (into / name).write_bytes(data)
    return digest(into / "dotmac_core")


def installed_tree(python: Path) -> str:
    """Give the number of the package as it is installed."""
    (tree,) = python.parent.parent.glob("lib/python*/site-packages/dotmac_core")
    return digest(tree)


def as_in_wheel(python: Path, wheel: Path) -> str:
    """Stop unless what is installed is what the wheel holds."""
    with tempfile.TemporaryDirectory() as made:
        wanted = tree_of(wheel, Path(made))
    found = installed_tree(python)
    if found != wanted:
        raise WrongError(FROZEN, f"installed differs: {found}, wanted {wanted}")
    return found


def install(made: Path, wheel: Path) -> Path:
    """Install the wheel alone in an empty environment; give its Python."""
    python = made.resolve() / "env" / "bin" / "python"
    run("uv", "venv", "-q", "--python", sys.executable, made / "env", cwd=ROOT)
    where = ("--python", python, "--no-index", wheel.resolve())
    run("uv", "pip", "install", "-q", *where, cwd=ROOT)
    return python


def _checkers(
    python: Path, work: Path
) -> tuple[tuple[str | Path, ...], tuple[str | Path, ...]]:
    """Give how to ask mypy and Pyright, both strict, for what is installed."""
    (work / "pyrightconfig.json").write_text(json.dumps(SETTINGS))
    mypy = (sys.executable, "-m", "mypy", "--strict", "--cache-dir=/dev/null")
    judge = (*mypy, "--config-file=/dev/null", "--python-executable", python)
    pyright = (sys.executable, "-m", "pyright", "-p", work, "--pythonpath", python)
    return judge, (*pyright, "--outputjson")


def _typed(python: Path, work: Path, files: Sequence[str | Path]) -> None:
    """Both checkers accept these files, and say that they saw them."""
    judge, pyright = _checkers(python, work)
    one = "file" if len(files) == 1 else "files"
    success(
        (*judge, *files), f"Success: no issues found in {len(files)} source {one}", work
    )
    said = run(*pyright, *files, cwd=work)[0]
    load: Callable[[str], dict[str, dict[str, int]]] = json.loads
    summary = load(said)["summary"]
    if summary["errorCount"] or summary["filesAnalyzed"] < len(files):
        raise WrongError(pyright, f"not every file was judged: {summary}")


def _marks(path: Path) -> list[tuple[int, str, str]]:
    """Give each marked line: its number, and the code and rule that it names."""
    # Two groups in the pattern: a code of mypy, and a rule of Pyright.
    find: Callable[[str], list[tuple[str, str]]] = _MARK.findall
    text = path.read_text("utf-8")
    found = [
        (number, code, rule)
        for number, line in enumerate(text.splitlines(), 1)
        for code, rule in find(line)
    ]
    if text.count("expect-") != 2 * len(found):
        raise WrongError(path.name, "a mark that isn't whole")
    if not found:
        raise WrongError(path.name, "nothing is marked")
    return found


def marks(path: Path) -> list[str]:
    """Give a line for each marked one, as ``consumer`` finds it refused."""
    return [f"wrong {line}: {code}, {rule}" for line, code, rule in _marks(path)]


def wrong_uses(python: Path, work: Path, name: str) -> list[str]:
    """Both checkers refuse the marked lines, as often and for what they name."""
    marked = _marks(work / name)
    judge, pyright = _checkers(python, work)
    # Both print these shapes; another one stops the step with an error.
    printed = run(*judge, "-O", "json", name, cwd=work, code=1)[0].splitlines()
    lines = [cast("dict[str, object]", read(line)) for line in printed]
    by_mypy = [(one["line"], one["code"]) for one in lines]
    same("mypy", Counter(by_mypy), Counter((line, code) for line, code, _ in marked))
    told = read(run(*pyright, name, cwd=work, code=1)[0])
    each = cast("dict[str, list[dict[str, object]]]", told)["generalDiagnostics"]
    by_pyright = [
        (
            cast("dict[str, dict[str, int]]", one["range"])["start"]["line"] + 1,
            one.get("rule"),
        )
        for one in each
    ]
    same("pyright", Counter(by_pyright), Counter((line, r) for line, _, r in marked))
    return marks(work / name)


def _python(said: str) -> str:
    # One group in the pattern: each find is its text.
    find: Callable[[str], list[str]] = re.compile(
        r"^python (\S+)$", re.MULTILINE
    ).findall
    found = find(said)
    return found[-1] if found else ""


def _lines(said: str, start: str) -> list[str]:
    return sorted(line for line in said.splitlines() if line.startswith(start))


def _does(statement: ast.stmt) -> bool:
    """Say whether a statement does more than stand there or bring a name in.

    A compound statement does what its suites do, and nothing by itself.
    """
    if isinstance(statement, (ast.Pass, ast.Import, ast.ImportFrom)):
        return False
    if isinstance(statement, _COMPOUND):
        return any(
            _does(child)
            for child in ast.walk(statement)
            if child is not statement
            and isinstance(child, ast.stmt)
            and not isinstance(child, _COMPOUND)
        )
    return not (
        isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant)
    )


def _blocks(page: str) -> list[tuple[str, str]]:
    """Give each example of the page under its heading; no other block may stand."""
    # Two groups in the pattern: a heading, or an example.
    find: Callable[[str], list[tuple[str, str]]] = re.compile(
        r"^## ([^\n]+)$|^```python\n(.*?)^```$", re.MULTILINE | re.DOTALL
    ).findall
    heading = ""
    found: list[tuple[str, str]] = []
    for title, block in find(page):
        if title:
            heading = title
        else:
            found.append((heading, block))
    for title, block in found:
        if not any(map(_does, ast.parse(block).body)):
            raise WrongError(PAGE, f"an example that does nothing: {title}")
    fences = [one for one in page.split("\n") if _FENCE.match(one)]
    if len(fences) != 2 * len(found):
        raise WrongError(PAGE, f"a block that is not a python example: {fences}")
    return found


def headings(page: str) -> list[str]:
    """Give the heading of every example, as ``check`` expects each to have run."""
    found = [heading for heading, _ in _blocks(page)]
    if len(found) < EXAMPLES_AT_LEAST:
        raise WrongError(PAGE, f"{len(found)} examples, at least {EXAMPLES_AT_LEAST}")
    return found


def examples(python: Path, page: str, work: Path) -> Seen:
    """Line 5: run and type-check the examples of the page, as the one program."""
    found = _blocks(page)
    blocks = [f"{block}print('example', {at})\n" for at, (_, block) in enumerate(found)]
    if not blocks:
        raise WrongError(PAGE, "no example")
    start = 'import sys\nprint("python", "%d.%d.%d" % sys.version_info[:3])\n'
    (work / "page.py").write_text("\n".join(blocks), "utf-8")
    (work / "run.py").write_text(start + "\n".join(blocks), "utf-8")
    said = run(python, "-I", "run.py", cwd=work)[0]
    _typed(python, work, ["page.py"])
    lines = said.split("\n")
    ran = [title for at, (title, _) in enumerate(found) if f"example {at}" in lines]
    return Seen(_python(said), ran)


def names(python: Path, work: Path) -> Seen:
    """Line 5: every promised name is there, also for the type checkers."""
    pairs = [
        (f"dotmac_core.{module}", said.split())
        for module, said in PROMISED.items()
        if said
    ]
    asked = (f"{module}:{' '.join(said)}" for module, said in pairs)
    said = run(python, "-I", "-c", THERE, *asked, cwd=work)[0]
    lines = [f"from {module} import {', '.join(each)}" for module, each in pairs]
    all_names = ", ".join(name for _, each in pairs for name in each)
    (work / "names.py").write_text("\n".join([*lines, f"_ = ({all_names})", ""]))
    _typed(python, work, ["names.py"])
    found = sorted(line.removeprefix("there ") for line in _lines(said, "there "))
    return Seen(_python(said), found)


def no_links(folder: Path) -> None:
    """Refuse a link: what stands behind it isn't what the commit holds."""
    links = [one for one in (folder, *folder.rglob("*")) if one.is_symlink()]
    if links:
        raise WrongError(CONSUMER, f"a link among the consumer files: {links}")


def surface(python: Path, work: Path) -> Seen:
    """Give what the promised names look like, as installed."""
    asked = [
        f"dotmac_core.{module}:{said}" for module, said in PROMISED.items() if said
    ]
    said = run(python, "-I", "-c", SHAPE, *asked, cwd=work)[0]
    found = [line.removeprefix("surface ") for line in _lines(said, "surface ")]
    return Seen(_python(said), found)


def unnamed(page: str) -> list[str]:
    """Give the promised names that the page doesn't show to its reader."""
    shown = re.sub(r"<!--.*?(?:-->|\Z)", "", page, flags=re.DOTALL)
    return [
        name
        for name in NAMES
        if not re.search(rf"\b{name.rpartition('.')[2]}\b", shown)
    ]


def unpromised(source: str) -> list[str]:
    """Give what a file takes from our package that isn't promised."""
    promised = {f"dotmac_core.{m}": said.split() for m, said in PROMISED.items()}
    found: list[str] = []
    for node in ast.walk(ast.parse(source)):
        match node:
            case ast.Import(names=names):
                found += [
                    one.name
                    for one in names
                    if one.name.partition(".")[0] == "dotmac_core"
                ]
            case ast.ImportFrom(module=str(module), names=names):
                if module.partition(".")[0] == "dotmac_core":
                    known = promised.get(module, [])
                    found += [
                        f"{module}.{one.name}" for one in names if one.name not in known
                    ]
            case _:
                pass
    return found


def _from_typing(tree: ast.AST) -> list[str]:
    """Give every road by which a tree takes ``Any`` or ``cast`` from ``typing``."""
    homes, loose = {"typing", "typing_extensions"}, {"Any", "cast"}
    nodes = list(ast.walk(tree))
    modules = {
        one.asname or one.name
        for node in nodes
        if isinstance(node, ast.Import)
        for one in node.names
        if one.name in homes
    }
    found = [
        f"from {node.module} import {one.name}"
        for node in nodes
        if isinstance(node, ast.ImportFrom) and node.module in homes
        for one in node.names
        if one.name in loose | {"*"}
    ]
    found += [
        f"{node.value.id}.{node.attr}"
        for node in nodes
        if isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and node.value.id in modules
        and node.attr in loose
    ]
    return found


def _written_types(tree: ast.AST) -> list[str]:
    """Give the types that are written as text."""
    notes: list[ast.expr | None] = []
    for node in ast.walk(tree):
        match node:
            case ast.AnnAssign(annotation=note) | ast.arg(annotation=note):
                notes.append(note)
            case ast.FunctionDef(returns=note) | ast.AsyncFunctionDef(returns=note):
                notes.append(note)
            case _:
                pass
    return [
        part.value
        for note in notes
        if note is not None
        for part in ast.walk(note)
        if isinstance(part, ast.Constant) and isinstance(part.value, str)
    ]


def loosened(source: str) -> list[str]:
    """Give each ``Any``, cast and suppression in a file: its tree and its comments."""
    tree = ast.parse(source)
    found = _from_typing(tree)
    imports = "".join(
        f"{ast.unparse(node)}\n"
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
    )
    for written in _written_types(tree):
        found += _from_typing(ast.parse(f"{imports}{written}"))
    suppresses = re.compile(r"type:\s*ignore|pyright:|mypy:|noqa", re.IGNORECASE)
    found += [
        token.string
        for token in tokenize.generate_tokens(io.StringIO(source).readline)
        if token.type == tokenize.COMMENT and suppresses.search(token.string)
    ]
    return found


def _judge(path: Path) -> None:
    """Refuse a file of a consumer that looks away or takes what isn't promised."""
    text = path.read_text("utf-8")
    bare = "\n".join(_MARK.sub("", line) for line in text.splitlines())
    if loose := loosened(bare):
        raise WrongError(path.name, f"Any, cast or suppression: {loose}")
    if private := unpromised(text):
        raise WrongError(path.name, f"not a promised name: {private}")
    if refused := refusals(text):
        raise WrongError(path.name, f"declarations: {refused}")


def consumer(python: Path, made: Path, source: Path = WALKS) -> Seen:
    """Line 4: a consumer of the release installs, runs and passes the checkers."""
    name = source.name
    if not source.is_dir():
        raise WrongError(CONSUMER, f"{name}: the consumer is not there")
    no_links(source)
    who, package = CONSUMERS[name], f"outside_{name}"
    here = {one.name for one in source.glob("*.py")}
    if gone := {*who.programs, *who.marked, *who.instruments} - here:
        raise WrongError(CONSUMER, f"{name}: not there: {sorted(gone)}")
    work, theirs = made / f"{name}-work", made / f"theirs-{name}"
    work.mkdir()
    copied = made / f"{name}-source"
    shutil.copytree(source, copied)
    run(*consumer_build(), "-o", theirs, copied, cwd=made)
    where = ("--python", python, "--no-index", "--find-links", theirs)
    run("uv", "pip", "install", "-q", *where, f"outside-{name}", cwd=made)
    # The programs and the files beside them; the package comes from the installation.
    beside = sorted(here - {*who.marked, *who.instruments})
    for one in (*beside, *who.marked):
        shutil.copy(source / one, work)
    said = ""
    for program in who.programs:
        told = run(python, "-I", "-c", WALK, program, package, cwd=work)[0]
        if f"loaded {package}" not in told.split("\n"):
            raise WrongError(CONSUMER, f"{program}: {package} was not loaded")
        said += told
    (installed,) = python.parent.parent.glob(f"lib/python*/site-packages/{package}")
    _typed(python, work, [*beside, *sorted(installed.rglob("*.py"))])
    for one in (*beside, *who.marked):
        _judge(source / one)
    for path in sorted((source / "src").rglob("*.py")):
        _judge(path)
    refused = [line for one in who.marked for line in wrong_uses(python, work, one)]
    starts = ("shown ", "fault ", "refused ", "recovered ")
    found = {line for start in starts for line in _lines(said, start)}
    return Seen(_python(said), sorted({*found, *refused}))


def consumer_build() -> tuple[str | Path, ...]:
    """Build a consumer with the locked build tool that runs this, and no other."""
    command = ("uv", "build", "-q", "--wheel", "--offline", "--no-build-isolation")
    return (*command, "--python", sys.executable)


class _Proof:
    """One Python's steps; each installation is of the frozen copy."""

    def __init__(self, copy: Path, number: str, place: Path) -> None:
        self.copy, self.number, self.place = copy, number, place
        self.seen: dict[str, Seen] = {}
        for folder in ("points", "page", "names"):
            (place / folder).mkdir()

    def installed(self) -> Path:
        """Give the Python of one installation, seen to hold what the wheel holds."""
        frozen(self.copy, self.number)
        where = self.place / "first"
        if not where.exists():
            where.mkdir()
            install(where, self.copy)
        python = where / "env" / "bin" / "python"
        as_in_wheel(python, self.copy)
        return python

    def walks(self) -> None:
        self._consumer(WALKS)

    def catalogue(self) -> None:
        self._consumer(CATALOGUE)

    def _consumer(self, source: Path) -> None:
        shown = consumer(self.installed(), self.place, source)
        self.installed()
        self.seen[source.name] = shown

    def alone(self) -> None:
        frozen(self.copy, self.number)
        tool = ROOT / "tools" / "install.py"
        said = run(sys.executable, tool, self.copy, *MODULES, cwd=ROOT)[0]
        (line,) = _lines(said, "loaded ")
        frozen(self.copy, self.number)
        _, version, *loaded = line.split()
        self.seen["alone"] = Seen(version, loaded)

    def others(self) -> None:
        frozen(self.copy, self.number)
        no_links(ROOT / "tests" / "outside")
        found: dict[str, tuple[str, list[str]]] = {}
        place = self.place / "points"
        said = prove(place, self.copy, MODULES, consumer_build(), found)
        frozen(self.copy, self.number)
        wanted = tree_of(self.copy, self.place / "wheel-tree")
        if f"installed {wanted}" not in said.split("\n"):
            raise WrongError(FROZEN, f"installed differs from the wheel: {said}")
        self.seen.update({name: Seen(*one) for name, one in found.items()})

    def examples(self) -> None:
        page = page_of(self.copy)
        self.seen["examples"] = examples(self.installed(), page, self.place / "page")

    def names(self) -> None:
        self.seen["names"] = names(self.installed(), self.place / "names")

    def surface(self) -> None:
        self.seen["surface"] = surface(self.installed(), self.place)


def observe(copy: Path, number: str) -> tuple[dict[str, Seen], list[str]]:
    """Lines 4 and 5 on the Python that runs this: what was seen, and what failed.

    A failure is final: nothing that comes after takes it back.
    """
    failed: list[str] = []
    with tempfile.TemporaryDirectory() as made:
        work = _Proof(copy, number, Path(made).resolve())
        steps = (
            work.walks,
            work.catalogue,
            work.alone,
            work.others,
            work.examples,
            work.names,
            work.surface,
        )
        for step in (*steps, work.installed):
            try:
                step()
            except (WrongError, OSError, ValueError) as why:
                print(f"FAIL  {step.__name__}\n{why}")
                failed.append(step.__name__)
    return work.seen, failed


def lacking(output: str, version: str, examples: Sequence[str]) -> list[str]:
    """Say what a proof did not show to have seen; its exit code is not asked."""
    lines = [one for one in output.split("\n") if one.startswith(f"{RESULT} ")]
    if len(lines) != 1:
        return ["no result"]
    load: Callable[[str], dict[str, object]] = json.loads
    said = load(lines[0].removeprefix(f"{RESULT} "))
    failed = said.pop("failed", None)
    wrong: list[str] = [] if failed == [] else [f"failed: {failed}"]
    result = cast("dict[str, dict[str, object]]", said)
    for step, wanted in must_show(examples).items():
        one = result.get(step)
        if one is None:
            wrong.append(f"{step}: nothing")
        elif not str(one.get("python")).startswith(f"{version}."):
            wrong.append(f"{step}: not on Python {version} but {one.get('python')}")
        elif one.get("found") != list(wanted):
            found = cast("list[str]", one.get("found"))
            gone = sorted(set(wanted) - set(found))
            more = sorted(set(found) - set(wanted))
            wrong.append(f"{step}: missing {gone}, more {more}, or out of order")
    return wrong


def proof(wheel: Path, number: str) -> int:
    """Run the steps and print what they saw, for ``check`` to compare."""
    seen, failed = observe(wheel.resolve(), number)
    result: dict[str, object] = {step: one._asdict() for step, one in seen.items()}
    print(f"{RESULT} {json.dumps(result | {'failed': failed})}")
    return int(bool(failed))


def tests_ran(output: str) -> list[str]:
    """Give the tests of this tool that passed; each has to, and none be skipped."""
    # Two groups in the pattern: a name with its case, and how it ended.
    find: Callable[[str], list[tuple[str, str]]] = re.compile(
        r"^tests/test_release\.py::(test_\w+(?:\[.*?\])?) (\w+)", re.MULTILINE
    ).findall
    ran = find(output)
    passed = [name for name, how in ran if how == "PASSED"]
    missing = sorted(set(TOOL_TESTS) - set(passed))
    more = sorted(set(passed) - set(TOOL_TESTS))
    other = [f"{name} {how}" for name, how in ran if how != "PASSED"]
    if missing or more or other or len(passed) != len(TOOL_TESTS):
        said = f"missing {missing}, not listed {more}, not passed {other}"
        raise WrongError(TESTS_OF_IT, said)
    return passed


def _uv(python: str, *words: str | Path) -> subprocess.CompletedProcess[str]:
    """Run under a Python with the locked tools, without the project and offline."""
    command = ("uv", "run", "-q", "--locked", "--isolated")
    return subprocess.run(
        (*command, *GROUPS, "--python", python, *words),
        cwd=ROOT,
        env=offline(),
        capture_output=True,
        text=True,
        check=False,
    )


def _tool_tests() -> bool:
    """Run the tests of this tool and print each that passed."""
    words = ("python", "-m", "pytest", "-v", "-p", "no:cacheprovider")
    tested = _uv(BUILT_WITH["python"], *words, "tests/test_release.py")
    try:
        passed = tests_ran(tested.stdout)
    except WrongError as why:
        print(f"FAIL  the tests of the tool\n{why}")
        passed = []
    if tested.returncode or not passed:
        print("FAIL  the tests of the tool")
        print(tested.stdout[-3000:], tested.stderr[-2000:], sep="\n")
        return False
    print(f"pass  the tests of the tool: {len(passed)}")
    print("\n".join(f"  {name}" for name in passed))
    return True


def judged(wheel: Path) -> int:
    """Lines 3 to 5 for one file and the commit of this clone."""
    commit = git("rev-parse", "HEAD").decode().strip()
    with tempfile.TemporaryDirectory() as made:
        copy, number = freeze(wheel, Path(made).resolve())
        print(f"commit {commit}\nwheel sha256 {number}")
        held = {"uv.lock": ROOT / "uv.lock", "tools": ROOT / "tools"}
        for what, place in held.items():
            print(f"{what} {digest(place)}")
        print(f"installed tree {tree_of(copy, Path(made) / 'wheel-tree')}")
        wrong = judge(copy, commit)
        print("\n".join(["FAIL  line 3", *wrong] if wrong else ["pass  line 3"]))
        failed = bool(wrong)
        if lost := unkept(commit):
            failed = True
            print("FAIL  0.1", *lost, sep="\n")
        else:
            print("pass  0.1: its consumers are unchanged and its promise stands")
        failed |= not _tool_tests()
        try:
            shown = headings(page_of(copy))
        except WrongError as why:
            print(why)
            return 1
        for version in PYTHONS:
            proved = _uv(version, "python", "tools/release.py", "proof", copy, number)
            missing = lacking(proved.stdout, version, shown)
            if proved.returncode or missing:
                failed = True
                print(f"FAIL  Python {version}", *missing, sep="\n")
                said = [
                    one
                    for one in proved.stdout.split("\n")
                    if not one.startswith(f"{RESULT} ")
                ]
                print("\n".join(said)[-4000:], proved.stderr[-4000:], sep="\n")
            else:
                print(f"pass  Python {version}")
                print(
                    "\n".join(
                        f"  {step}: {len(wanted)} seen"
                        for step, wanted in must_show(shown).items()
                    )
                )
        try:
            frozen(copy, number)
        except WrongError as why:
            print(why)
            return 1
    return int(failed)


def checkout(into: Path, commit: str, repository: Path = ROOT) -> None:
    """Make a clone that holds what the commit holds, and nothing beside."""
    how = ("-c", "core.autocrlf=false")
    git(*how, "clone", "-q", "--no-checkout", str(repository), str(into))
    git(*how, "checkout", "-q", "--detach", commit, at=into)


def check(wheel: Path) -> int:
    """Judge and prove the wheel with what the checked-out commit holds."""
    if git("status", "--porcelain"):
        print("FAIL  the tree has changes: the evidence is for one commit")
        return 1
    commit = git("rev-parse", "HEAD").decode().strip()
    with tempfile.TemporaryDirectory() as made:
        clone = Path(made).resolve() / "clone"
        checkout(clone, commit)
        tool = clone / "tools" / "release.py"
        done = subprocess.run(
            (sys.executable, tool, "judged", wheel.resolve()),
            cwd=clone,
            env=offline(),
            check=False,
        )
    return done.returncode


def main(argv: Sequence[str]) -> int:
    """Run one of ``build``, ``check`` and ``proof``."""
    match list(argv):
        case ["build", folder]:
            made = build(Path(folder))
            print(f"{made}\nsha256 {hashlib.sha256(made.read_bytes()).hexdigest()}")
            return 0
        case ["check", wheel]:
            return check(Path(wheel))
        case ["judged", wheel]:
            return judged(Path(wheel))
        case ["proof", wheel, number]:
            return proof(Path(wheel), number)
        case _:
            print("usage: release.py build <folder> | check <wheel>; nothing ran")
            return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except WrongError as why:
        print(why)
        sys.exit(1)
