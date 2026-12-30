"""Refuse what the package may never hold.

Every module is listed in ``UNITS`` with what it may import. Something that is
not listed is refused, so a new module or dependency is always a decision.
"""

from __future__ import annotations

import ast
import sys
import tokenize
import tomllib
from pathlib import Path
from typing import Final

ROOT: Final = Path(__file__).resolve().parent.parent

#: Module of the package: everything it may import.
UNITS: Final[dict[str, frozenset[str]]] = {
    "dotmac_core": frozenset(),
    "dotmac_core.fields": frozenset({"dataclasses", "enum", "typing"}),
    "dotmac_core.text_field": frozenset(
        {"dataclasses", "typing", "unicodedata", "dotmac_core.fields"}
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
SUPPRESSIONS: Final = ("type:", "pyright:", "mypy:", "noqa", "ruff:", "pragma:")

#: Settings that may not be weakened: tool, setting, value.
SETTINGS: Final[tuple[tuple[str, str, object], ...]] = (
    ("mypy", "strict", True),
    ("mypy", "disallow_any_explicit", True),
    ("mypy", "disallow_any_expr", True),
    ("mypy", "disallow_any_decorated", True),
    ("mypy", "disallow_any_unimported", True),
    ("pyright", "typeCheckingMode", "strict"),
    ("pyright", "enableTypeIgnoreComments", False),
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
            words = token.string.lstrip("# ").lower()
            if token.type == tokenize.COMMENT and words.startswith(SUPPRESSIONS):
                found.append(f"suppresses a check: {token.string}")
    return [f"{path.name}: {what}" for what in found]


def setting_refusals(text: str) -> list[str]:
    """Say which protections of the project file were weakened."""
    project = tomllib.loads(text)
    tools = project["tool"]
    found = [
        f"pyproject.toml: {tool}.{name} must be {value!r}"
        for tool, name, value in SETTINGS
        if tools[tool].get(name) != value
    ]
    if project["project"]["dependencies"]:
        found.append("pyproject.toml: the package has no dependencies")
    if "overrides" in tools["mypy"]:
        found.append("pyproject.toml: mypy has no exceptions")
    if tools["coverage"]["report"].get("fail_under") != 100:  # noqa: PLR2004
        found.append("pyproject.toml: every line and branch is tested")
    if "exclude_also" in tools["coverage"]["report"]:
        found.append("pyproject.toml: no line is left out of the coverage")
    return found


def module_name(path: Path, source: Path) -> str:
    """Name the module that a file is."""
    parts = path.relative_to(source).with_suffix("").parts
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def main() -> int:
    """Check the whole package."""
    source = ROOT / "src"
    found = setting_refusals((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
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
