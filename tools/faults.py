"""Put one fault at a time into the code: each must make a test fail.

A fault that no test notices is reported. It means that a test is missing, or
that the code does something nobody asked for.
"""

from __future__ import annotations

import ast
import copy
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from collections.abc import Iterator

ROOT: Final = Path(__file__).resolve().parent.parent
SOURCE: Final = ROOT / "src"
#: Without options from outside, which could change what an exit code means.
CLEAN: Final = {
    **{name: value for name, value in os.environ.items() if name != "PYTEST_ADDOPTS"},
    "PYTHONDONTWRITEBYTECODE": "1",
}
NOTICED: Final = "noticed"
PYTEST: Final = (sys.executable, "-m", "pytest", "-qx", "-p", "no:cacheprovider")
OTHER: Final[dict[type[ast.cmpop], type[ast.cmpop]]] = {
    ast.Lt: ast.LtE,
    ast.LtE: ast.Lt,
    ast.Gt: ast.GtE,
    ast.GtE: ast.Gt,
    ast.Eq: ast.NotEq,
    ast.NotEq: ast.Eq,
    ast.Is: ast.IsNot,
    ast.IsNot: ast.Is,
    ast.In: ast.NotIn,
    ast.NotIn: ast.In,
}


def _variants(node: ast.AST) -> Iterator[ast.AST | None]:
    """Say every wrong form of one piece of code; ``None`` leaves it out."""
    match node:
        case ast.Compare(left=left, ops=ops, comparators=right):
            for place, op in enumerate(ops):
                wrong = [*ops[:place], OTHER[type(op)](), *ops[place + 1 :]]
                yield ast.Compare(left, wrong, right)
        case ast.UnaryOp(op=ast.Not(), operand=operand):
            yield operand
        case ast.Constant(value=bool(value)):
            yield ast.Constant(not value)
        case ast.Constant(value=int(value)):
            yield ast.Constant(value + 1)
            yield ast.Constant(value - 1)
        case ast.Constant(value=str(value)):
            yield ast.Constant(value + "?")
        case ast.IfExp(body=body, orelse=orelse):
            yield body
            yield orelse
        case ast.Expr(value=ast.Call()) | ast.If() | ast.Raise() | ast.Break():
            yield None


def _skipped(tree: ast.Module) -> set[int]:
    """Say what isn't behaviour: descriptions and types."""
    skipped: set[int] = set()
    for node in ast.walk(tree):
        left_out: list[ast.AST | None] = []
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            left_out = [node]
        elif isinstance(node, (ast.AnnAssign, ast.arg)):
            left_out = [node.annotation]
        elif isinstance(node, ast.FunctionDef):
            left_out = [node.returns]
        for part in left_out:
            if part is not None:
                skipped |= {id(inner) for inner in ast.walk(part)}
    return skipped


class _Put(ast.NodeTransformer):
    def __init__(self, target: ast.AST, wrong: ast.AST | None) -> None:
        self.target = target
        self.wrong = wrong

    def visit(self, node: ast.AST) -> ast.AST:
        if node is not self.target:
            return super().generic_visit(node)
        wrong = ast.Pass() if self.wrong is None else self.wrong
        return ast.copy_location(wrong, node)


def faults(text: str) -> Iterator[tuple[str, str]]:
    """Give every faulty version of a module, with a description."""
    tree = ast.parse(text)
    skipped = _skipped(tree)
    places = list(ast.walk(tree))
    for index, node in enumerate(places):
        if id(node) in skipped:
            continue
        for wrong in _variants(node):
            fresh = copy.deepcopy(tree)
            target = list(ast.walk(fresh))[index]
            changed = ast.fix_missing_locations(_Put(target, wrong).visit(fresh))
            to = "left out" if wrong is None else f"-> {ast.unparse(wrong)}"
            was = ast.unparse(node).splitlines()[0]
            line = getattr(node, "lineno", 0)
            yield f"line {line}: {was} {to}", ast.unparse(changed)


def outcome(path: Path, faulty: str) -> str:
    """Run the unit tests against a copy that holds one fault.

    Only a failing test counts as noticed: not a stop while loading, nor a timeout.
    """
    with tempfile.TemporaryDirectory() as made:
        copied = Path(made) / "src"
        shutil.copytree(SOURCE, copied, ignore=shutil.ignore_patterns("__pycache__"))
        (copied / path.relative_to(SOURCE)).write_text(faulty, encoding="utf-8")
        try:
            done = subprocess.run(
                (*PYTEST, "-o", f"pythonpath={copied}", "tests/units"),
                cwd=ROOT,
                env=CLEAN,
                capture_output=True,
                timeout=30,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return "ran too long"
        return {0: "not noticed", 1: NOTICED}.get(done.returncode, "did not load")


def main() -> int:
    """Try every fault in every module."""
    tried = [
        (path, said, faulty)
        for path in sorted(SOURCE.rglob("*.py"))
        for said, faulty in faults(path.read_text(encoding="utf-8"))
    ]
    clean = SOURCE / "dotmac_core" / "__init__.py"
    if outcome(clean, clean.read_text(encoding="utf-8")) != "not noticed":
        print("the tests already fail without a fault")
        return 1
    with ThreadPoolExecutor(max_workers=max(2, (os.cpu_count() or 4) // 2)) as pool:
        seen = list(pool.map(lambda one: outcome(one[0], one[2]), tried))
    for (path, said, _), what in zip(tried, seen, strict=True):
        if what != NOTICED:
            print(f"{what}: {path.name} {said}")
    print(f"faults: {seen.count(NOTICED)} of {len(seen)} noticed by a test")
    return seen.count(NOTICED) != len(seen)


if __name__ == "__main__":
    sys.exit(main())
