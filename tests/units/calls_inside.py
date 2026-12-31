"""Find calls of the program that would end a run elsewhere than in an assertion.

A right use that raises must be a failed claim: it is made by ``gives`` (or ``said``,
``told_apart``, ``again``, ``pytest.raises``), inside a test. The tests are read as a
syntax tree. Not seen: what an operator, ``[...]``, ``hash`` or ``repr`` calls, and a
method that is not named in ``METHODS``.
"""

import ast
from pathlib import Path

#: What runs a callable it is given, and fails by an assertion if that raises.
WRAPPERS = frozenset({"gives", "said", "told_apart", "again"})
#: Public methods of values, which have no imported name of their own.
METHODS = frozenset({"find"})

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


def _name(node: ast.expr) -> str:
    """The last part of what stands before the brackets of a call or decorator."""
    if isinstance(node, ast.Call):
        return _name(node.func)
    if isinstance(node, ast.Attribute):
        return node.attr
    return node.id if isinstance(node, ast.Name) else ""


def _root(node: ast.expr) -> str:
    while isinstance(node, (ast.Attribute, ast.Subscript)):
        node = node.value
    return node.id if isinstance(node, ast.Name) else ""


def _imported(tree: ast.Module) -> set[str]:
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if (node.module or "").split(".")[0] == "dotmac_core":
                names |= {one.asname or one.name for one in node.names}
        elif isinstance(node, ast.Import):
            for one in node.names:
                if one.name.split(".")[0] == "dotmac_core":
                    names.add((one.asname or one.name).split(".")[0])
    return names


def _given(tree: ast.Module) -> set[str]:
    """Functions that are only handed to a wrapper, never called in another place."""
    handed, called = set(), set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if isinstance(node.func, ast.Name):
            called.add(node.func.id)
        if _name(node.func) in WRAPPERS:
            handed |= {one.id for one in node.args if isinstance(one, ast.Name)}
    return handed - called


class _Reader(ast.NodeVisitor):
    def __init__(self, tree: ast.Module) -> None:
        self.imported = _imported(tree)
        self.given = _given(tree)
        self.found: list[tuple[int, str]] = []
        # ``loading``: runs on import or in a fixture, where no wrapper helps.
        self.loading = True
        self.inside = False

    def _within(self, nodes: list, *, loading: bool, inside: bool) -> None:
        before = self.loading, self.inside
        self.loading, self.inside = loading, inside
        for node in nodes:
            self.visit(node)
        self.loading, self.inside = before

    def _ours(self, node: ast.expr) -> bool:
        if _root(node) in self.imported:
            return True
        return isinstance(node, ast.Attribute) and node.attr in METHODS

    def visit_Call(self, node: ast.Call) -> None:
        if self._ours(node.func) and (self.loading or not self.inside):
            self.found.append((node.lineno, ast.unparse(node.func)))
        if self.loading and _name(node.func) in WRAPPERS:
            for one in node.args:
                if isinstance(one, ast.Name | ast.Attribute) and self._ours(one):
                    self.found.append((node.lineno, ast.unparse(one)))
        # An argument runs before its wrapper does; a lambda handed over runs in it.
        wrapper = _name(node.func) in WRAPPERS
        self.visit(node.func)
        for one in [*node.args, *(word.value for word in node.keywords)]:
            if wrapper and isinstance(one, ast.Lambda):
                self._within([one.body], loading=self.loading, inside=True)
            else:
                self.visit(one)

    def visit_Lambda(self, node: ast.Lambda) -> None:
        # One kept for later runs outside whatever stands around it.
        self._within([node.body], loading=False, inside=False)

    def visit_With(self, node: ast.With) -> None:
        raises = any(_name(one.context_expr) == "raises" for one in node.items)
        self._within(node.items, loading=self.loading, inside=self.inside)
        self._within(node.body, loading=self.loading, inside=raises or self.inside)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        marks = {_name(one) for one in node.decorator_list}
        head = [*node.decorator_list, *node.args.defaults, *node.args.kw_defaults]
        self._within([one for one in head if one], loading=True, inside=False)
        # ``override``: the program calls it back, inside the call that asked.
        inside = node.name in self.given or "override" in marks
        self._within(node.body, loading="fixture" in marks, inside=inside)


def calls_outside(path: Path) -> list[str]:
    """Each refused call of one file, with file and line."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    reader = _Reader(tree)
    reader.visit(tree)
    return [f"{path.name}:{line}: {what}" for line, what in sorted(reader.found)]
