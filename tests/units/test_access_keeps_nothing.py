"""K11a and K11b: ``actor.py`` and ``context.py`` keep nothing between two calls.

DEC-047. The source is read and only what is listed in ``keeps_nothing.py`` is let
through; why that is enough, and what it doesn't see, is said there.
"""

from pathlib import Path
from typing import Final

import pytest
from fixed import gives
from keeps_nothing import ACTOR, ASKING, CONTEXT, Allowed, kept

from dotmac_core import _asking, actor, context

MODULES: Final = {"actor": (actor, ACTOR), "context": (context, CONTEXT)}


def source_of(name: str) -> str:
    module = actor if name == "actor" else context if name == "context" else _asking
    return Path(str(module.__file__)).read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("name", "allowed"),
    [("actor", ACTOR), ("context", CONTEXT), ("_asking", ASKING)],
)
def test_nothing_is_kept_between_two_calls(name: str, allowed: Allowed) -> None:
    found = gives(kept, source_of(name), allowed)
    assert found == []


#: Ways to keep something: what is added to the module, and a function that uses
#: it. Each is added to the real source, which is otherwise let through.
FORMS: Final = {
    "a dict of the module": ("_S: dict = {}", "_S['a'] = evidence"),
    "a list, appended": ("_T: list = []", "_T.append(evidence)"),
    "a method of a held dict": ("_S = dict()", "return _S.setdefault(1, evidence)"),
    "a constant of another kind": ("_S: Final = []", "return _S"),
    "a global name": ("", "global _last\n_last = evidence"),
    "a nonlocal name": ("", "def inside():\n    nonlocal evidence\n    evidence = 1"),
    "a default": ("", "def inside(seen=[]):\n    return seen"),
    "a default of a lambda": ("", "return lambda seen=[]: seen"),
    "an attribute of a function": ("", "_nobody.last = evidence"),
    "an attribute of a class": ("", "Actor.last = evidence"),
    "an attribute of an enum member": ("", "Reason.MISSING.last = evidence"),
    "an attribute of the host": ("", "self._verifier.last = evidence"),
    "an item of the host": ("", "evidence[0] = self"),
    "an item added to": ("", "evidence[0] += 1"),
    "a name added to": ("", "evidence += 1"),
    "the entry, after it is made": ("", "object.__setattr__(self, 'issuer', 'x')"),
    "another object": ("", "object.__setattr__(evidence, 'last', 1)"),
    "a made name given another": (
        "",
        (
            "one = object.__new__(Actor)\none = evidence\n"
            "object.__setattr__(one, 'kind', 1)"
        ),
    ),
    "setattr": ("", "setattr(_nobody, 'last', evidence)"),
    "getattr": ("", "return getattr(_nobody, 'last')"),
    "globals": ("", "return globals()"),
    "vars": ("", "return vars(_nobody)"),
    "the dict of a function": ("", "return _nobody.__dict__"),
    "the defaults of a function": ("", "return _nobody.__defaults__"),
    "exec": ("", "exec('x = 1')"),
    "the import function": ("", "return __import__('sys')"),
    "an import inside": ("", "import sys\nreturn sys"),
    "a cache": (
        "from functools import cache",
        "return evidence",
    ),
    "a context variable": (
        "from contextvars import ContextVar\n_V = ContextVar('v')",
        "_V.set(evidence)",
    ),
    "memory of a thread": ("import threading\n_L = threading.local()", "return _L"),
    "a pop of somebody's set": ("", "known = evidence\nreturn known.pop()"),
    "a method handed on": ("", "return map(evidence.append, ())"),
    "a cache of typing": ("", "return Verifier[evidence]"),
    "a class attribute": (
        "class Held:\n    last: list = []",
        "return Held",
    ),
    "self outside the making": ("", "self.last = evidence"),
    "a dict comprehension": ("", "return {evidence: 1 for _ in ()}"),
    "a dict display": ("", "return {}"),
    "a walrus": ("", "return [(last := one) for one in ()]"),
    "a generator that stays": ("", "yield evidence"),
    "a call of what a call gave": ("", "return type(evidence)()()"),
}


def planted(name: str, form: str) -> str:
    """Give the real source with one form of memory in a function at its end."""
    top, body = FORMS[form]
    inside = "".join(f"    {line}\n" for line in body.splitlines())
    return f"{source_of(name)}\n{top}\n\ndef _form(self, evidence):\n{inside}"


@pytest.mark.parametrize("name", MODULES)
@pytest.mark.parametrize("form", FORMS)
def test_each_form_of_memory_is_refused(form: str, name: str) -> None:
    allowed = MODULES[name][1]
    found = gives(kept, planted(name, form), allowed)
    assert found != []


@pytest.mark.parametrize("name", MODULES)
def test_a_function_that_keeps_nothing_is_let_through(name: str) -> None:
    """What is added is refused for what it does, not for being added."""
    plain = f"{source_of(name)}\n\ndef _form(self, evidence):\n    return evidence\n"
    found = gives(kept, plain, MODULES[name][1])
    assert found == []
