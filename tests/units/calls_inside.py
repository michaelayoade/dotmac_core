"""Find what would end a run of the tests elsewhere than in an assertion.

A right use that raises must be a failed claim. So in a test a call of the program, a
property of its objects that is read, and an operator, ``[...]``, ``hash`` or ``repr``
on them go through ``gives`` (or ``said``, ``told_apart``, ``again``, ``read``), or
stand in a lambda or a function handed to one of these. A refusal is asked by ``said``
or ``refuses``: ``pytest.raises`` lets another exception through as a crash. An answer
is kept in a name before the ``assert``: pytest explains a failed one by looking at
every object in it, and an object of the test (a reference to something gone) may
raise when it is looked at.

The files are read as a syntax tree, which shows no types. So it does **not** see:

- an operator or ``[...]`` on an object that it can't follow by name: an attribute of
  another object (``world.HERE[x]``), an item of a tuple or dictionary, what a
  function without a return annotation gives, a parameter without one;
- ``bool``, ``len``, iteration, ``in`` a set or dictionary (which asks ``hash``), and
  what ``assert x == y`` asks of a test's own objects;
- ``copy`` and ``deepcopy``, which run ``__copy__`` and ``__deepcopy__``: one that
  raises ends a test as a crash unless the copy goes through ``gives``;
- ``getattr`` called directly, a method or function kept under another name, and
  what a fixture of another file runs;
- an ``assert``, or its message, that names an object of the test which raises when it
  is looked at (a reference to something gone): keep such a one out of the line.

It refuses too much where a test's own object has a method or property of the same
name as one of the core: write that through ``gives`` too.
"""

import ast
import importlib
import pkgutil
from pathlib import Path

import dotmac_core

#: What runs a call it is given, and fails by an assertion if that raises.
WRAPPERS = frozenset({"gives", "said", "told_apart", "again", "refuses", "read"})
#: These call into an object without a call of the program being written.
ASKING = frozenset({"hash", "repr"})

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


def _of_the_core() -> tuple[frozenset[str], frozenset[str]]:
    """Name the public methods and properties of every class of the program."""
    methods, properties = set(), set()
    for one in pkgutil.iter_modules(dotmac_core.__path__):
        module = importlib.import_module(f"dotmac_core.{one.name}")
        for value in vars(module).values():
            if not isinstance(value, type) or value.__module__ != module.__name__:
                continue
            for name, part in vars(value).items():
                if name.startswith("_"):
                    continue
                if isinstance(part, property):
                    properties.add(name)
                elif callable(part) or isinstance(part, classmethod | staticmethod):
                    methods.add(name)
    return frozenset(methods), frozenset(properties)


METHODS, PROPERTIES = _of_the_core()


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


def _modules(tree: ast.Module) -> set[str]:
    """Modules of the tests that are imported whole: their names are not reads."""
    return {
        one.asname or one.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for one in node.names
    }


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


def _bound(target: ast.expr) -> list[str]:
    """The names that are bound; ``made[one] = ...`` binds none."""
    if isinstance(target, ast.Name):
        return [target.id]
    if isinstance(target, ast.Tuple | ast.List):
        return [name for one in target.elts for name in _bound(one)]
    return _bound(target.value) if isinstance(target, ast.Starred) else []


class _Objects:
    """Which names of one function hold an object of the program, as far as shown."""

    def __init__(self, tree: ast.Module, imported: set[str]) -> None:
        self.imported = imported
        #: Functions of the file that say that they give one.
        self.makers = {
            node.name
            for node in ast.walk(tree)
            if isinstance(node, FUNCTIONS) and self._says(node.returns)
        }

    def _says(self, annotation: ast.expr | None) -> bool:
        if annotation is None or _root(annotation) == "type":
            # A class of the test's own records is not an object of the program.
            return False
        if isinstance(annotation, ast.Name):
            return annotation.id in self.imported and annotation.id[:1].isupper()
        return any(
            self._says(part)
            for part in ast.iter_child_nodes(annotation)
            if isinstance(part, ast.expr)
        )

    def holds(self, node: ast.expr, names: set[str]) -> bool:
        if isinstance(node, ast.Name):
            return node.id in names
        if isinstance(node, ast.Attribute | ast.Subscript | ast.Starred):
            return self.holds(node.value, names)
        if isinstance(node, ast.Tuple | ast.List):
            return any(self.holds(one, names) for one in node.elts)
        return isinstance(node, ast.Call) and self._gives_one(node)

    def _gives_one(self, node: ast.Call) -> bool:
        called = node.func
        if _name(called) == "gives" and node.args:
            called = node.args[0]
        if _root(called) in self.imported:
            return True
        if isinstance(called, ast.Attribute):
            return called.attr in METHODS
        return isinstance(called, ast.Name) and called.id in self.makers

    def names(self, function: ast.FunctionDef, outer: set[str]) -> set[str]:
        arguments = [*function.args.args, *function.args.kwonlyargs]
        arguments += filter(None, [function.args.vararg])
        found = outer | {one.arg for one in arguments if self._says(one.annotation)}
        while True:
            more = set(found)
            for node in ast.walk(function):
                if isinstance(node, ast.Assign):
                    targets, value = node.targets, node.value
                elif isinstance(node, ast.For | ast.comprehension):
                    targets, value = [node.target], node.iter
                else:
                    continue
                if self.holds(value, more):
                    more |= {name for target in targets for name in _bound(target)}
            if more == found:
                return found
            found = more


class _Reader(ast.NodeVisitor):
    def __init__(self, tree: ast.Module) -> None:
        self.imported = _imported(tree)
        self.given = _given(tree)
        self.plain = self.imported | _modules(tree)
        self.objects = _Objects(tree, self.imported)
        self.names: set[str] = set()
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

    def _bare(self) -> bool:
        return self.loading or not self.inside

    def _refuse(self, node: ast.AST, what: str) -> None:
        self.found.append((node.lineno, what))

    def _ours(self, node: ast.expr) -> bool:
        if _root(node) in self.imported:
            return True
        return isinstance(node, ast.Attribute) and node.attr in METHODS

    def _asks(self, node: ast.AST, *parts: ast.expr) -> None:
        if self._bare() and any(self.objects.holds(one, self.names) for one in parts):
            self._refuse(node, ast.unparse(node))

    def visit_Call(self, node: ast.Call) -> None:
        name = _name(node.func)
        if name == "raises":
            self._refuse(node, ast.unparse(node.func))
        asking = isinstance(node.func, ast.Name) and name in ASKING
        if self._bare() and (self._ours(node.func) or asking):
            self._refuse(node, ast.unparse(node.func))
        if self.loading and name in WRAPPERS:
            for one in node.args:
                if isinstance(one, ast.Name | ast.Attribute) and self._ours(one):
                    self._refuse(node, ast.unparse(one))
        # A method that is called is told above; do not take it for a property.
        if isinstance(node.func, ast.Attribute):
            self.visit(node.func.value)
        else:
            self.visit(node.func)
        # An argument runs before its wrapper does; a lambda handed over runs in it.
        for one in [*node.args, *(word.value for word in node.keywords)]:
            if name in WRAPPERS and isinstance(one, ast.Lambda):
                self._within([one.body], loading=self.loading, inside=True)
            else:
                self.visit(one)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        # A part of what was imported is a name, not a read of an object.
        read = isinstance(node.ctx, ast.Load) and node.attr in PROPERTIES
        if read and self._bare() and _root(node) not in self.plain:
            self._refuse(node, ast.unparse(node))
        self.generic_visit(node)

    def visit_Compare(self, node: ast.Compare) -> None:
        if not all(isinstance(one, ast.Is | ast.IsNot) for one in node.ops):
            self._asks(node, node.left, *node.comparators)
        self.generic_visit(node)

    def visit_BinOp(self, node: ast.BinOp) -> None:
        # ``(one,) * count`` asks the tuple, not what is in it.
        sides = (node.left, node.right)
        self._asks(node, *(one for one in sides if not isinstance(one, ast.Tuple)))
        self.generic_visit(node)

    def visit_Subscript(self, node: ast.Subscript) -> None:
        # ``DocType[Record]`` is a written type: its base is what was imported.
        if _root(node) not in self.imported:
            self._asks(node, node.value)
        self.generic_visit(node)

    def visit_FormattedValue(self, node: ast.FormattedValue) -> None:
        self._asks(node, node.value)
        self.generic_visit(node)

    def visit_Assert(self, node: ast.Assert) -> None:
        for part in filter(None, (node.test, node.msg)):
            for one in ast.walk(part):
                if isinstance(one, ast.Call) and (
                    _name(one.func) in WRAPPERS or self._ours(one.func)
                ):
                    self._refuse(one, f"in an assert: {ast.unparse(one.func)}")
        self.generic_visit(node)

    def visit_Lambda(self, node: ast.Lambda) -> None:
        # One kept for later runs outside whatever stands around it.
        self._within([node.body], loading=False, inside=False)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        self.visit(node.target)
        if node.value:
            self.visit(node.value)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        marks = {_name(one) for one in node.decorator_list}
        head = [*node.decorator_list, *node.args.defaults, *node.args.kw_defaults]
        self._within([one for one in head if one], loading=True, inside=False)
        # ``override``: the program calls it back, inside the call that asked.
        inside = node.name in self.given or "override" in marks
        outer = self.names
        self.names = self.objects.names(node, outer)
        self._within(node.body, loading="fixture" in marks, inside=inside)
        self.names = outer


def calls_outside(path: Path) -> list[str]:
    """Each refused place of one file, with file and line."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    reader = _Reader(tree)
    reader.visit(tree)
    return [f"{path.name}:{line}: {what}" for line, what in sorted(reader.found)]
