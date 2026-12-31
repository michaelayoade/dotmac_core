"""Refuse every declaration in a record that the type checkers misunderstand.

Both type checkers read ``name: Declared[str] = field(...)`` rightly. Anything
else in that place, such as a declaration prepared elsewhere, they take for a
default: then a forgotten value isn't seen. They don't say so; this check does.

    python tools/declarations.py <file or folder> ...
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path
from typing import Final

#: The names that this check follows, and the module that each comes from.
HOME: Final = {
    "Declared": "dotmac_core.declared",
    "field": "dotmac_core.declared",
    "Record": "dotmac_core.schema",
}
SAID: Final = {
    "import": "import Record, Declared and field by name, at the top of the file",
    "form": "write name: Declared[...] = field(...) and nothing else in a record",
    "place": "field(...) stands only in a record, as the whole value of a name",
    "rename": "Record and Declared get no other name, and Declared isn't called",
}


def _holds(node: ast.AST | None, names: set[str]) -> bool:
    """Say whether a value is one of the names, or a collection with one."""
    if isinstance(node, ast.IfExp):
        return _holds(node.body, names) or _holds(node.orelse, names)
    if isinstance(node, (ast.Tuple, ast.List, ast.Set, ast.Dict)):
        return any(_holds(part, names) for part in ast.iter_child_nodes(node))
    return _is_named(node, names)


type Line = tuple[int, str]


def _imported(node: ast.AST) -> tuple[set[str], bool]:
    """Give the followed names that an import brings, and whether it hides one."""
    match node:
        case ast.Import(names=names):
            return set(), any(one.name.split(".")[0] == "dotmac_core" for one in names)
        case ast.ImportFrom(module="dotmac_core", names=names):
            homes = {home.rpartition(".")[2] for home in HOME.values()}
            return set(), any(one.name in homes | {"*"} for one in names)
        case ast.ImportFrom(module=str(module), names=names):
            ours = {name for name, home in HOME.items() if home == module}
            taken = [one for one in names if one.name in ours or one.name == "*"]
            wrong = bool(ours) and any(one.name == "*" or one.asname for one in taken)
            return {one.name for one in taken if ours}, wrong
        case _:
            return set(), False


def _is_right(statement: ast.stmt, known: set[str]) -> bool:
    match statement:
        case ast.AnnAssign(
            target=ast.Name(),
            annotation=ast.Subscript(value=ast.Name(id="Declared")),
            value=ast.Call(func=ast.Name(id="field")),
        ):
            return {"Declared", "field"} <= known
        case ast.Pass() | ast.Expr(value=ast.Constant(value=str())):
            return True
        case _:
            return False


def _is_named(node: ast.AST | None, names: set[str]) -> bool:
    return isinstance(node, ast.Name) and node.id in names


def _records(nodes: list[ast.AST], known: set[str]) -> tuple[set[Line], set[int]]:
    """Judge what stands in records; give the right uses of ``field`` as well."""
    found: set[Line] = set()
    right: set[int] = set()
    for node in nodes:
        if not isinstance(node, ast.ClassDef):
            continue
        if not any(_is_named(base, known & {"Record"}) for base in node.bases):
            continue
        for statement in node.body:
            if not _is_right(statement, known):
                found.add((statement.lineno, "form"))
            elif isinstance(statement, ast.AnnAssign) and isinstance(
                statement.value, ast.Call
            ):
                right |= {id(statement.value.func), id(statement.target)}
    return found, right


def _misplaced(node: ast.AST, known: set[str]) -> str:
    """Say what is wrong with one piece of code outside a record."""
    match node:
        case (
            ast.Name(id="field")
            | ast.arg(arg="field")
            | ast.FunctionDef(name="field")
            | ast.ClassDef(name="field")
        ) if "field" in known:
            return "place"
        case (
            ast.Assign(value=value)
            | ast.AnnAssign(value=value)
            | ast.NamedExpr(value=value)
        ) if _holds(value, known & {"Record", "Declared"}):
            return "rename"
        case ast.Call(func=ast.Subscript(value=made)) | ast.Call(func=made) if (
            _is_named(made, known & {"Declared"})
        ):
            return "rename"
        case _:
            return ""


def refusals(text: str) -> set[Line]:
    """Give the line and the kind of everything wrong."""
    tree = ast.parse(text)
    nodes = list(ast.walk(tree))
    known: set[str] = set()
    found: set[Line] = set()
    for node in nodes:
        names, wrong = _imported(node)
        known |= names
        # Only an import brings a name or hides one.
        if isinstance(node, (ast.Import, ast.ImportFrom)) and (
            wrong or (names and node not in tree.body)
        ):
            found.add((node.lineno, "import"))
    in_records, right = _records(nodes, known)
    outside = [node for node in nodes if id(node) not in right]
    said = {(node, _misplaced(node, known)) for node in outside}
    # What ``_misplaced`` names is an expression, a statement or an argument.
    placed = (ast.expr, ast.stmt, ast.arg)
    return (
        found
        | in_records
        | {
            (node.lineno, kind)
            for node, kind in said
            if isinstance(node, placed) and kind
        }
    )


def main(given: list[str]) -> int:
    """Check every file."""
    paths = [
        path
        for one in map(Path, given)
        for path in (sorted(one.rglob("*.py")) if one.is_dir() else [one])
    ]
    if not paths:
        print("declarations: no file to check")
        return 1
    found = [
        f"{path}:{line}: {SAID[kind]}"
        for path in paths
        for line, kind in sorted(refusals(path.read_text(encoding="utf-8")))
    ]
    print("\n".join(found) or f"declarations: {len(paths)} files, nothing refused")
    return bool(found)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
