"""Refuse what the package may never hold.

Every module is listed in ``UNITS`` with what it may import. Something that is
not listed is refused, so a new module or dependency is always a decision.
"""

from __future__ import annotations

import ast
import re
import sys
import tokenize
import tomllib
from pathlib import Path
from typing import TYPE_CHECKING, Final, cast

if TYPE_CHECKING:
    from collections.abc import Callable

ROOT: Final = Path(__file__).resolve().parent.parent

#: Module of the package: everything it may import.
UNITS: Final[dict[str, frozenset[str]]] = {
    "dotmac_core": frozenset(),
    "dotmac_core.graph": frozenset(
        {
            "collections.abc",
            "dataclasses",
            "enum",
            "itertools",
            "typing",
            "dotmac_core.declared",
            "dotmac_core.doctype",
            "dotmac_core.fields",
            "dotmac_core.link",
            "dotmac_core.registry",
            "dotmac_core.schema",
            "dotmac_core.snapshot",
            "dotmac_core.structure",
        }
    ),
    "dotmac_core.assembly": frozenset(
        {
            "collections.abc",
            "dataclasses",
            "enum",
            "typing",
            "dotmac_core.declared",
            "dotmac_core.fields",
            "dotmac_core.graph",
            "dotmac_core.module",
            "dotmac_core.registry",
        }
    ),
    "dotmac_core.module": frozenset(
        {
            "collections.abc",
            "dataclasses",
            "typing",
            "dotmac_core.declared",
            "dotmac_core.doctype",
            "dotmac_core.fields",
            "dotmac_core.graph",
            "dotmac_core.lifecycle",
            "dotmac_core.link",
            "dotmac_core.registry",
            "dotmac_core.schema",
            "dotmac_core.structure",
        }
    ),
    "dotmac_core.fields": frozenset(
        {"abc", "collections.abc", "dataclasses", "enum", "typing"}
    ),
    "dotmac_core.text_field": frozenset(
        {"dataclasses", "typing", "unicodedata", "dotmac_core.fields"}
    ),
    "dotmac_core._asking": frozenset({"collections.abc", "contextlib"}),
    "dotmac_core._unpicklable": frozenset({"typing"}),
    "dotmac_core.context": frozenset(
        {
            "abc",
            "dataclasses",
            "datetime",
            "enum",
            "typing",
            "uuid",
            "dotmac_core._asking",
            "dotmac_core._unpicklable",
            "dotmac_core.actor",
            "dotmac_core.datetime_field",
            "dotmac_core.declared",
            "dotmac_core.doctype",
            "dotmac_core.fields",
            "dotmac_core.same",
            "dotmac_core.snapshot",
        }
    ),
    "dotmac_core.actor": frozenset(
        {
            "abc",
            "collections.abc",
            "dataclasses",
            "datetime",
            "enum",
            "typing",
            "uuid",
            "dotmac_core._asking",
            "dotmac_core._unpicklable",
            "dotmac_core.choice_field",
            "dotmac_core.datetime_field",
            "dotmac_core.declared",
            "dotmac_core.fields",
            "dotmac_core.same",
            "dotmac_core.schema",
            "dotmac_core.snapshot",
            "dotmac_core.text_field",
        }
    ),
    "dotmac_core.boolean_field": frozenset(
        {"dataclasses", "typing", "dotmac_core.fields"}
    ),
    "dotmac_core.choice_field": frozenset(
        {
            "collections.abc",
            "dataclasses",
            "enum",
            "typing",
            "dotmac_core.fields",
            "dotmac_core.unchangeable",
        }
    ),
    "dotmac_core.unchangeable": frozenset(
        {
            "collections.abc",
            "dataclasses",
            "datetime",
            "decimal",
            "enum",
            "functools",
            "types",
            "typing",
            "uuid",
            "dotmac_core.fields",
        }
    ),
    "dotmac_core.date_field": frozenset(
        {"dataclasses", "datetime", "typing", "dotmac_core.fields"}
    ),
    "dotmac_core.datetime_field": frozenset(
        {"dataclasses", "datetime", "typing", "dotmac_core.fields"}
    ),
    "dotmac_core.nullable": frozenset({"dataclasses", "typing", "dotmac_core.fields"}),
    "dotmac_core.declared": frozenset(
        {
            "abc",
            "dataclasses",
            "inspect",
            "typing",
            "dotmac_core.fields",
            "dotmac_core.values",
        }
    ),
    "dotmac_core.values": frozenset(
        {"dataclasses", "datetime", "decimal", "typing", "uuid", "dotmac_core.fields"}
    ),
    "dotmac_core.conformance": frozenset(
        {
            "collections.abc",
            "dataclasses",
            "functools",
            "typing",
            "dotmac_core.fields",
            "dotmac_core.same",
            "dotmac_core.schema",
            "dotmac_core.unchangeable",
        }
    ),
    "dotmac_core.kinds": frozenset(
        {
            "abc",
            "collections.abc",
            "dataclasses",
            "datetime",
            "decimal",
            "typing",
            "dotmac_core.boolean_field",
            "dotmac_core.date_field",
            "dotmac_core.datetime_field",
            "dotmac_core.decimal_field",
            "dotmac_core.declared",
            "dotmac_core.fields",
            "dotmac_core.integer_field",
            "dotmac_core.nullable",
            "dotmac_core.record",
            "dotmac_core.schema",
            "dotmac_core.text_field",
            "dotmac_core.uuid_field",
        }
    ),
    "dotmac_core.doctype": frozenset(
        {
            "abc",
            "dataclasses",
            "typing",
            "dotmac_core.declared",
            "dotmac_core.fields",
            "dotmac_core.same",
            "dotmac_core.schema",
        }
    ),
    "dotmac_core.snapshot": frozenset(
        {
            "dataclasses",
            "typing",
            "uuid",
            "dotmac_core.doctype",
            "dotmac_core.fields",
            "dotmac_core.integer_field",
            "dotmac_core.record",
            "dotmac_core.same",
            "dotmac_core.schema",
            "dotmac_core.uuid_field",
        }
    ),
    "dotmac_core.description": frozenset(
        {
            "dataclasses",
            "typing",
            "dotmac_core.doctype",
            "dotmac_core.fields",
            "dotmac_core.same",
            "dotmac_core.schema",
            "dotmac_core.snapshot",
            "dotmac_core.unchangeable",
        }
    ),
    "dotmac_core.link": frozenset(
        {
            "dotmac_core.unchangeable",
            "abc",
            "collections.abc",
            "dataclasses",
            "enum",
            "keyword",
            "typing",
            "dotmac_core.doctype",
            "dotmac_core.fields",
            "dotmac_core.nullable",
            "dotmac_core.schema",
            "dotmac_core.snapshot",
        }
    ),
    "dotmac_core.registry": frozenset(
        {
            "dataclasses",
            "typing",
            "dotmac_core.declared",
            "dotmac_core.doctype",
            "dotmac_core.fields",
            "dotmac_core.schema",
        }
    ),
    "dotmac_core.lifecycle": frozenset(
        {
            "collections.abc",
            "dataclasses",
            "enum",
            "typing",
            "dotmac_core.choice_field",
            "dotmac_core.declared",
            "dotmac_core.doctype",
            "dotmac_core.fields",
        }
    ),
    "dotmac_core.structure": frozenset(
        {
            "collections.abc",
            "dataclasses",
            "typing",
            "dotmac_core.declared",
            "dotmac_core.doctype",
            "dotmac_core.fields",
            "dotmac_core.integer_field",
            "dotmac_core.link",
            "dotmac_core.schema",
            "dotmac_core.snapshot",
        }
    ),
    "dotmac_core.same": frozenset(
        {
            "collections.abc",
            "dataclasses",
            "decimal",
            "enum",
            "itertools",
            "types",
            "uuid",
            "typing",
            "dotmac_core.fields",
            "dotmac_core.unchangeable",
        }
    ),
    "dotmac_core.record": frozenset(
        {
            "collections.abc",
            "dataclasses",
            "dotmac_core.declared",
            "dotmac_core.fields",
            "dotmac_core.same",
            "dotmac_core.schema",
            "dotmac_core.values",
        }
    ),
    "dotmac_core.schema": frozenset(
        {
            "collections.abc",
            "contextlib",
            "dataclasses",
            "types",
            "typing",
            "dotmac_core.declared",
            "dotmac_core.fields",
            "dotmac_core.same",
            "dotmac_core.unchangeable",
            "dotmac_core.values",
        }
    ),
    "dotmac_core.uuid_field": frozenset(
        {"dataclasses", "uuid", "typing", "dotmac_core.fields"}
    ),
    "dotmac_core.decimal_field": frozenset(
        {"dataclasses", "decimal", "typing", "dotmac_core.fields"}
    ),
    "dotmac_core.integer_field": frozenset(
        {"dataclasses", "typing", "dotmac_core.fields"}
    ),
}

#: Names that make a type or an import invisible to the checks.
FORBIDDEN_NAMES: Final = frozenset(
    {
        "Any",
        "__import__",
        "cast",
        "eval",
        "exec",
        "import_module",
        "no_type_check",
        "TYPE_CHECKING",
    }
)
SUPPRESSION: Final = re.compile(
    r"\bnoqa\b|\bpragma\b|\b(type|pyright|mypy|ruff)\s*:", re.IGNORECASE
)

#: The settings of each tool, exactly: one more, less or other is refused.
SETTINGS: Final[dict[str, object]] = {
    "mypy": {
        "strict": True,
        "warn_unreachable": True,
        "disallow_any_explicit": True,
        "disallow_any_expr": True,
        "disallow_any_decorated": True,
        "disallow_any_unimported": True,
        "enable_error_code": [
            "exhaustive-match",
            "ignore-without-code",
            "possibly-undefined",
            "redundant-expr",
            "truthy-bool",
        ],
    },
    "pyright": {
        "include": ["src"],
        "typeCheckingMode": "strict",
        "enableTypeIgnoreComments": False,
        "reportUnnecessaryTypeIgnoreComment": "error",
        "reportImplicitOverride": "error",
    },
    "coverage": {
        "run": {"branch": True, "source": ["dotmac_core"]},
        "report": {
            "fail_under": 100,
            "show_missing": True,
            "exclude_lines": [],
            "partial_branches": [],
        },
    },
}

#: Files that a tool would read instead of the project file.
OTHER_SETTINGS: Final = (
    ".coveragerc",
    ".mypy.ini",
    ".pytest.ini",
    ".ruff.toml",
    "mypy.ini",
    "pyrightconfig.json",
    "pytest.ini",
    "ruff.toml",
    "setup.cfg",
    "tox.ini",
)


def _names(node: ast.AST) -> list[str]:
    match node:
        case ast.Name(id=name) | ast.Attribute(attr=name):
            return [name]
        case ast.Import(names=names) | ast.ImportFrom(names=names):
            return [alias.name.rpartition(".")[2] for alias in names]
        case _:
            return []


def _imports(node: ast.AST) -> list[str]:
    match node:
        case ast.Import(names=names):
            return [alias.name for alias in names]
        case ast.ImportFrom(module=str(module), level=0):
            return [module]
        case ast.ImportFrom():
            return ["a relative import"]
        case _:
            return []


def refusals(path: Path, module: str) -> list[str]:
    """Say everything that is wrong with one module."""
    if module not in UNITS:
        return [f"{path.name}: module {module} is not listed in UNITS"]
    allowed = UNITS[module] | {"__future__"}
    found: list[str] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        found += [f"imports {n}" for n in _imports(node) if n not in allowed]
        found += [f"uses {name}" for name in _names(node) if name in FORBIDDEN_NAMES]
    with path.open("rb") as source:
        for token in tokenize.tokenize(source.readline):
            if token.type == tokenize.COMMENT and SUPPRESSION.search(token.string):
                found.append(f"suppresses a check: {token.string}")
    return [f"{path.name}: {what}" for what in found]


def setting_refusals(text: str) -> list[str]:
    """Say which protections of the project file were weakened."""
    load: Callable[[str], object] = tomllib.loads
    project = cast("dict[str, dict[str, object]]", load(text))
    found = [
        f"pyproject.toml: the settings of {tool} are not the agreed ones"
        for tool, agreed in SETTINGS.items()
        if project["tool"].get(tool) != agreed
    ]
    if project["project"]["dependencies"]:
        found.append("pyproject.toml: the package has no dependencies")
    return found


def settings_beside(folder: Path) -> list[str]:
    """Name the files that would silently replace the project file."""
    return [name for name in OTHER_SETTINGS if (folder / name).exists()]


def module_name(path: Path, source: Path) -> str:
    """Name the module that a file is."""
    parts = path.relative_to(source).with_suffix("").parts
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def main() -> int:
    """Check the whole package."""
    source = ROOT / "src"
    found = setting_refusals((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    found += [f"{n}: settings live in pyproject.toml" for n in settings_beside(ROOT)]
    present: set[str] = set()
    for path in sorted(source.rglob("*.py")):
        name = module_name(path, source)
        present.add(name)
        found += refusals(path, name)
    found += [f"UNITS lists {n}, which is not there" for n in UNITS if n not in present]
    print("\n".join(found) or f"architecture: {len(present)} modules, nothing refused")
    return bool(found)


if __name__ == "__main__":
    sys.exit(main())
