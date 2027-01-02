"""The application of the modules that a host hands over: ``docs/K19a-assembly.md``.

The names of the tests are those of the cases: A1 to A85 in
``docs/kernel-plan/evidence/K19a-cases.md``, A86 to A105 in ``K19a-promises.md``.
"""

import os
import subprocess
import sys
import weakref
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import fields, replace
from functools import cache
from itertools import permutations, product
from operator import eq
from pathlib import Path
from threading import Barrier

import pytest
from fixed import anew, assert_fixed, gives, namesake, refuses, said, told_apart
from made_k19a import (
    STEPS,
    Job,
    Li,
    Node,
    NodeSized,
    NodeUp,
    PlainPoint,
    State,
    Tr,
    a4,
    a5,
    a6,
    a22,
    answer,
    assembled,
    assembly_of,
    bare,
    declared,
    kind,
    life,
    measure,
    misspelt,
    module,
    need,
    no_life,
    node_kind,
    refusal,
    rows_kinds,
    rows_structures,
    sample,
    sample_last,
    separate,
    stranger,
    told,
    way,
)
from rows import ASKED, Listening
from unasked import Watch

import dotmac_core
from dotmac_core.assembly import Assembly, Presence
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import AnyDocType
from dotmac_core.fields import DefinitionError
from dotmac_core.graph import Bond
from dotmac_core.lifecycle import Lifecycle, Move, NoLifecycle
from dotmac_core.link import Link
from dotmac_core.module import Module, Needs
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref
from dotmac_core.structure import Owned, Reverse, Tree
from dotmac_core.text_field import TextField

HERE = Path(__file__).parent


def installed(name: str, *needed: str) -> str:
    return told(name, f"must be installed, needed by {', '.join(needed)}")


def enabled(name: str, *needed: str) -> str:
    return told(name, f"must be enabled, needed by {', '.join(needed)}")


def unfit(name: str, version: int, who: str) -> str:
    return told(name, f"must have a version that fits, not {version}, for {who}")


def once(name: str) -> str:
    return told(name, "must be installed once")


def not_there(name: str) -> str:
    return told(name, "must be installed to be enabled")


def circle(*names: str) -> str:
    return told(", ".join(names), "must not need each other")


def presence(made: Assembly, name: str) -> Presence:
    return gives(made.presence, name)


# Right.


def test_a01_nothing_handed_over_is_nothing() -> None:
    sample()  # the package of ``sample`` is there, and was not handed over
    made = assembled(on=())
    assert answer(made) == {}
    assert presence(made, "sample") is Presence.ABSENT


def test_a02_and_a03_one_module_alone() -> None:
    assert answer(assembled(sample())) == {
        "installed": ("sample",),
        "enabled": ("sample",),
        "keys": ("sample.node",),
    }
    assert answer(assembled(separate())) == {
        "installed": ("separate",),
        "enabled": ("separate",),
        "keys": ("separate.thing",),
    }


def test_a04_an_optional_need_of_what_is_absent() -> None:
    made = a4()
    assert answer(made) == {
        "installed": ("sample",),
        "enabled": ("sample",),
        "keys": ("sample.node",),
        "inactive": (("sample.node", "last", "measure.point"),),
    }
    assert presence(made, "measure") is Presence.ABSENT


OFF = {
    "installed": ("measure", "sample"),
    "enabled": ("sample",),
    "keys": ("sample.node",),
    "inactive": (("sample.node", "last", "measure.point"),),
}
ON = {
    "installed": ("measure", "sample"),
    "enabled": ("measure", "sample"),
    "keys": ("measure.point", "sample.node"),
    "links": (
        ("measure.point", "node", "sample.node"),
        ("sample.node", "last", "measure.point"),
    ),
}


def test_a05_and_a06_installed_is_not_enabled() -> None:
    off, on = a5(), a6()
    assert answer(off) == OFF
    assert presence(off, "measure") is Presence.INSTALLED
    assert answer(on) == ON
    assert presence(on, "measure") is Presence.ENABLED


def test_a07_an_optional_need_makes_no_circle() -> None:
    alpha = bare("alpha", need("beta", optional=True))
    made = assembled(alpha, bare("beta", need("alpha")))
    assert answer(made) == {
        "installed": ("alpha", "beta"),
        "enabled": ("alpha", "beta"),
    }


def test_a08_what_brings_nothing_is_there_and_can_be_needed() -> None:
    made = assembled(bare("measure", version=2), bare("alpha", need("measure", 2)))
    assert answer(made) == {
        "installed": ("alpha", "measure"),
        "enabled": ("alpha", "measure"),
    }
    links = gives(lambda: (made.graph.links, made.graph.inactive))
    assert links == ((), ())


def test_a09a_one_value_in_every_order() -> None:
    wanted = (need("sample"), need("separate"), need("hr", optional=True))
    orders = tuple(permutations(wanted))
    firsts = (rows_kinds(), rows_structures())
    lasts = (tuple(reversed(rows_kinds())), tuple(reversed(rows_structures())))
    samples = [
        module("sample", *doctypes, structures=structures)
        for doctypes, structures in (firsts, lasts)
    ]
    alphas = [bare("alpha", *needs) for needs in (orders[0], orders[-1])]
    beta = bare("beta", need("sample"))
    made = [
        assembled(*given)
        for one, alpha in product(samples, alphas)
        for given in permutations((one, alpha, separate(), beta))
    ]
    assert len(made) == 96
    first = made[0]
    shown, number = gives(repr, first), gives(hash, first)
    for one in made[1:]:
        same = gives(eq, one, first)
        assert same
        again = (gives(repr, one), gives(hash, one))
        assert again == (shown, number)
    parts = answer(first)
    assert parts["enabled"] == ("alpha", "beta", "sample", "separate")
    assert parts["keys"] == ("sample.li", "sample.node", "sample.tr", "separate.thing")
    links = gives(
        lambda: tuple(
            (o.start.key, o.by, o.end.key, o.bond, o.order, o.reverse)
            for o in first.graph.links
        )
    )
    assert links == (
        ("sample.li", "node", "sample.node", Bond.OWNER, "place", "lis"),
        ("sample.tr", "up", "sample.tr", Bond.PARENT, "", ""),
    )


def test_a10_versions_are_numbers() -> None:
    wanted = bare("measure", need("sample", 2, 10))
    for version in (2, 9, 10):
        assembled(sample(version), wanted)
    for version in (1, 11):
        answered = refusal(sample(version), wanted)
        assert answered == unfit("sample", version, "measure (2 to 10)")


def test_a11_two_names_that_differ_in_capitals_are_two() -> None:
    made = assembled(bare("alpha"), bare("Alpha"))
    assert answer(made)["installed"] == ("Alpha", "alpha")


def test_a14_two_strangers_with_one_name_for_their_way_back() -> None:
    alpha, beta = stranger("alpha"), stranger("beta")
    for given in permutations((sample(), alpha, beta)):
        made = assembled(*given)
        got = gives(
            lambda: tuple(
                (o.start.key, o.by, o.end.key, o.reverse)
                for o in made.graph.links  # noqa: B023  # called at once
            )
        )
        assert got == (
            ("alpha.mark", "node", "sample.node", "alpha.notes"),
            ("beta.mark", "node", "sample.node", "beta.notes"),
        )


def test_a15_two_ranges_that_meet() -> None:
    alpha = bare("alpha", need("sample", 1, 1))
    beta = bare("beta", need("sample", 1, 5))
    assembled(sample(), alpha, beta)


def test_a15a_rows_of_one_module_alone() -> None:
    one = module("sample", *rows_kinds(), structures=rows_structures())
    assert answer(assembled(one))["enabled"] == ("sample",)


def test_a15b_ranges_that_do_not_meet_hurt_nobody_while_it_is_absent() -> None:
    alpha = bare("alpha", need("sample", 1, optional=True))
    beta = bare("beta", need("sample", 2, optional=True))
    assert answer(assembled(alpha, beta))["enabled"] == ("alpha", "beta")


def test_a16_and_n1_a_misspelt_target_while_sample_is_absent() -> None:
    made = assembled(misspelt())
    assert answer(made)["inactive"] == (("measure.point", "x", "sample.nod"),)


def test_a17_presence_tells_the_three_apart() -> None:
    made = a5()
    asked = ("sample", "measure", "separate", "custom", "kernel", "Sample")
    got = [presence(made, name) for name in asked]
    absent = [Presence.ABSENT] * 4
    assert got == [Presence.ENABLED, Presence.INSTALLED, *absent]


def test_a18_the_registry_gives_the_doctype_of_the_module() -> None:
    made = assembled(sample())
    defined = gives(lambda: made.graph.registry[Node()])
    assert defined.doctype is node_kind()


def test_a19_all_installed_and_nothing_enabled() -> None:
    made = assembled(sample_last(), measure(), on=())
    assert answer(made) == {"installed": ("measure", "sample")}


def test_a20_another_choice_is_another_assembly() -> None:
    first = a6()
    kept = gives(repr, first)
    off = gives(Assembly, first.installed, enabled=frozenset({"sample"}))
    on = gives(Assembly, off.installed, enabled=frozenset({"sample", "measure"}))
    five, six = a5(), a6()
    same = gives(lambda: (off == five, on == six, first == six, off == first))
    assert same == (True, True, True, False)
    again = gives(repr, first)
    assert again == kept


# Side by side, in turns, and afterwards.


NEW_PROCESS = """
import made_k19a
for make in (made_k19a.a4, made_k19a.a6, made_k19a.a5):
    print(repr(make()))
"""


def new_process(script: str, *extra: Path) -> list[str]:
    """Run a script in a process of its own that finds what this one finds."""
    path = os.pathsep.join([*map(str, extra), str(HERE), *sys.path])
    done = subprocess.run(  # noqa: S603  # a script of this file
        [sys.executable, "-c", script],
        env={**os.environ, "PYTHONPATH": path},
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    return done.stdout.splitlines()


def test_a21_made_in_turns_each_is_as_if_it_were_alone() -> None:
    made = [a4(), a6(), a5(), a4(), a5(), a6()]
    four, six, five = made[0], made[1], made[2]
    for one, twin in ((four, made[3]), (five, made[4]), (six, made[5])):
        same = gives(eq, one, twin)
        assert same
    for one, other in ((four, five), (four, six), (five, six)):
        same = gives(eq, one, other)
        assert not same
    alone = new_process(NEW_PROCESS)
    got = [gives(repr, one) for one in (four, six, five)]
    assert got == alone


def test_a22_two_authors_with_one_name_each_find_their_own_class() -> None:
    first, second = assembled(sample()), a22()
    one = gives(lambda: first.graph.registry[Node()].doctype)
    two = gives(lambda: second.graph.registry[NodeSized()].doctype)
    assert one.record is Node()
    assert two.record is NodeSized()
    rule = told("Node", "must be in the registry")
    answered = said(lambda: first.graph.registry[NodeSized()])
    assert answered == rule
    answered = said(lambda: second.graph.registry[Node()])
    assert answered == rule
    same = gives(lambda: first == second)
    assert not same


def test_a23_two_threads() -> None:
    wanted = [gives(repr, a4()), gives(repr, a6())]
    ready = Barrier(2)

    def many(make: Callable[[], Assembly]) -> set[str]:
        ready.wait()
        return {repr(make()) for _ in range(100)}

    def held(make: Callable[[], Assembly]) -> set[str]:
        return gives(many, make)

    with ThreadPoolExecutor(2) as pool:
        first, second = pool.map(held, (a4, a6))
    assert first == {wanted[0]}
    assert second == {wanted[1]}


def test_a24_what_the_arguments_were_built_from_may_change() -> None:
    modules = [sample(), measure()]
    names = {"sample"}
    made = assembled(*modules, on=names)
    kept = gives(repr, made)
    modules.clear()
    names.add("measure")
    again = gives(repr, made)
    assert again == kept
    assert answer(made)["enabled"] == ("sample",)
    assert_fixed(made)
    assert_fixed(gives(getattr, made, "graph"))
    assert_fixed(measure())
    assert_fixed(need("sample"))
    assert [one.name for one in Presence] == ["ABSENT", "INSTALLED", "ENABLED"]
    for name in ("ABSENT", "INSTALLED", "ENABLED"):
        refuses(AttributeError, setattr, Presence, name, 1)


def heard_record() -> type[Record]:
    def build() -> type[Record]:
        class Heard(Record):
            count: Declared[int] = field(Listening(), default=7)
            text: Declared[str] = field(TextField(max_length=9), default="secret")

        return Heard

    return gives(build)


def test_a25_no_kind_is_asked_and_no_default_is_shown() -> None:
    kinds = [kind(f"{name}.heard", heard_record()) for name in ("m", "n")]
    ASKED.clear()
    modules = [module(name, one) for name, one in zip(("m", "n"), kinds, strict=True)]
    made = assembled(*modules)
    shown = [gives(repr, one) for one in (*modules, made)]
    assert ASKED == []
    for text in shown:
        assert "secret" not in text


def test_a26_an_imported_package_takes_no_part() -> None:
    measure()
    made = assembled(sample())
    assert answer(made)["installed"] == ("sample",)
    assert presence(made, "measure") is Presence.ABSENT


def test_a27_a_refusal_changes_nothing_older() -> None:
    older = assembled(sample())
    alpha = bare("alpha", need("gone"))
    kept = [gives(repr, one) for one in (older, sample(), measure(), alpha)]
    answered = refusal(sample(), measure(), alpha)
    assert answered == installed("gone", "alpha")
    again = [gives(repr, one) for one in (older, sample(), measure(), alpha)]
    assert again == kept
    assembled(sample(), measure())


# Refused between modules.


def sample_for_two() -> Module:
    return sample_last(2, 2)


def refusals() -> dict:
    """A31 to A41: what is handed over, what is on, and the words."""
    versions = (
        sample(),
        bare("beta", need("sample", 4, 4)),
        bare("measure", need("sample", 2, 3)),
    )
    versions_said = unfit("sample", 1, "beta (4 to 4), measure (2 to 3)")
    optional_said = unfit("measure", 1, "sample (2 to 2)")

    def ring(*pairs: tuple[str, str]) -> tuple[Module, ...]:
        needs: dict[str, list[str]] = {}
        for one, other in pairs:
            needs.setdefault(one, []).append(other)
        return tuple(bare(name, *map(need, whom)) for name, whom in needs.items())

    one_circle = ring(
        ("beta", "alpha"), ("beta", "measure"), ("alpha", "beta"), ("measure", "beta")
    )
    two_circles = ring(
        ("sample", "zeta"), ("zeta", "sample"), ("beta", "measure"), ("measure", "beta")
    )
    simple = (bare("sample"), bare("measure", need("sample")))
    return {
        "a31": ((measure(),), None, installed("sample", "measure")),
        "a32": (
            (measure(), stranger("beta"), stranger("alpha")),
            None,
            installed("sample", "alpha", "beta", "measure"),
        ),
        "a33": ((sample(), measure()), {"measure"}, enabled("sample", "measure")),
        "a34": (versions, None, versions_said),
        "a35-off": (versions, (), versions_said),
        "a35-absent": ((measure(),), (), installed("sample", "measure")),
        "a36-on": (
            (sample_for_two(), bare("measure")),
            None,
            optional_said,
        ),
        "a36-off": ((sample_for_two(), bare("measure")), {"sample"}, optional_said),
        "a37": (simple, {"sample", "measur"}, not_there("measur")),
        "a38": (simple, {"sample", "Measure"}, not_there("Measure")),
        "a39-same": ((sample(), sample()), None, once("sample")),
        "a39-equal": (
            (sample(), module("sample", node_kind())),
            None,
            once("sample"),
        ),
        "a39-version": ((sample(), sample(2)), None, once("sample")),
        "a39-three": ((sample(), sample(), sample(2)), None, once("sample")),
        "a40": ((sample(), sample(2)), (), once("sample")),
        "a41-two": (
            ring(("alpha", "beta"), ("beta", "alpha")),
            None,
            circle("alpha", "beta"),
        ),
        "a41-three": (
            ring(("alpha", "beta"), ("beta", "measure"), ("measure", "alpha")),
            None,
            circle("alpha", "beta", "measure"),
        ),
        "a41-leads-in": (
            ring(("beta", "measure"), ("measure", "beta"), ("alpha", "beta")),
            None,
            circle("beta", "measure"),
        ),
        "a41-joined": (one_circle, None, circle("alpha", "beta", "measure")),
        "a41-on": (two_circles, None, circle("beta", "measure")),
        "a41-off": (two_circles, (), circle("beta", "measure")),
    }


CASES = [
    "a31",
    "a32",
    "a33",
    "a34",
    "a35-off",
    "a35-absent",
    "a36-on",
    "a36-off",
    "a37",
    "a38",
    "a39-same",
    "a39-equal",
    "a39-version",
    "a39-three",
    "a40",
    "a41-two",
    "a41-three",
    "a41-leads-in",
    "a41-joined",
    "a41-on",
    "a41-off",
]


def test_every_refusal_between_modules_is_asked() -> None:
    assert list(refusals()) == CASES


@pytest.mark.parametrize("case", CASES)
def test_a31_to_a42_refused_with_the_same_words_in_every_order(case: str) -> None:
    given, on, words = refusals()[case]
    for order in permutations(given):
        answered = refusal(*order, on=on)
        assert answered == words


def later_refusals() -> dict:
    """A46, A50, A59 to A61: what is handed over, what is on, and the words."""
    alpha = bare("alpha", need("sample", 1, 1))
    maybe = bare("alpha", need("sample", 1, 1, optional=True))
    beta = bare("beta", need("sample", 2, 2))
    third = bare("beta", need("measure"))
    absent = bare("alpha", need("measure", optional=True))
    one_key = told("Node", "must have one key, not alpha.x and sample.node")
    target = told("measure.point.x", "must have its target sample.nod")
    lost = told("sample.node.last", "must have its target measure.point")
    both = unfit("sample", 3, "alpha (1 to 1), beta (2 to 2)")
    stranger_x = module("alpha", kind("alpha.x", Node()))
    return {
        "a46": ((sample(), stranger_x), (), one_key),
        "a50": ((sample(), misspelt()), {"sample"}, target),
        "a59": ((sample_last(), bare("measure")), None, lost),
        "a60": ((sample(), alpha, beta), None, unfit("sample", 1, "beta (2 to 2)")),
        "a60a": ((sample(3), alpha, beta), None, both),
        "a60b": ((sample(3), maybe, beta), None, both),
        "a60c": ((maybe, beta), None, installed("sample", "beta")),
        "a61": ((bare("sample"), absent, third), None, installed("measure", "beta")),
    }


LATER = ["a46", "a50", "a59", "a60", "a60a", "a60b", "a60c", "a61"]


def test_every_later_refusal_is_asked_again() -> None:
    assert list(later_refusals()) == LATER


@pytest.mark.parametrize("case", CASES + LATER)
def test_a28_a_refusal_is_the_same_the_third_time(case: str) -> None:
    given, on, words = {**refusals(), **later_refusals()}[case]
    first, second = refusal(*given, on=on), refusal(*given, on=on)
    assert (first, second) == (words, words)
    assembled(sample())
    assert refusal(*given, on=on) == words


def test_a41_the_setting_of_a_circle_is_all_of_it() -> None:
    given = (
        bare("alpha", need("beta")),
        bare("beta", need("measure")),
        bare("measure", need("alpha")),
    )
    on = frozenset({"alpha", "beta", "measure"})
    raised = refuses(DefinitionError, assembly_of, given, on)
    setting = gives(getattr, raised, "setting")
    assert setting == "alpha, beta, measure"


def test_a29_replace_does_not_give_what_was_not_judged() -> None:
    made = a6()
    for change in ({}, {"enabled": frozenset()}, {"installed": ()}):
        answered = said(replace, made, **change)
        assert answered.startswith(("TypeError: ", "ValueError: ")), change
    answered = said(replace, measure(), name="sample")
    assert answered == told("sample", "must not need itself")


def digest(folder: Path) -> dict[str, bytes]:
    return {
        str(one.relative_to(folder)): one.read_bytes()
        for one in sorted(folder.rglob("*.py"))
    }


HANDED_OVER = """
import k19a_outside as theirs
import made_k19a
from dotmac_core.assembly import Assembly

for given in ((), (theirs.MODULE,), ()):
    modules = (made_k19a.sample(), *given)
    made = Assembly(modules, enabled=frozenset(one.name for one in modules))
    print(made.presence("theirs").name)
"""

THEIRS = """
from dotmac_core.module import Module

MODULE = Module(name="theirs", version=1, stores=False)
"""


def test_a30_and_q32_a_package_of_its_own_is_there_when_it_is_handed_over(
    tmp_path: Path,
) -> None:
    """The part of A30 that needs no built wheel; see the evidence of the row."""
    package = tmp_path / "k19a_outside"
    package.mkdir()
    (package / "__init__.py").write_text(THEIRS, "utf-8")
    core = Path(dotmac_core.__file__).parent
    before = digest(core)
    got = new_process(HANDED_OVER, tmp_path)
    assert got == ["ABSENT", "ENABLED", "ABSENT"]
    assert digest(core) == before


def test_a46_one_class_under_two_keys_of_two_modules() -> None:
    alpha = module("alpha", kind("alpha.x", Node()))
    answered = refusal(sample(), alpha, on=())
    rule = "must have one key, not alpha.x and sample.node"
    assert answered == told("Node", rule)


def test_a50_and_n1_a_misspelt_target_is_seen_once_sample_is_there() -> None:
    words = told("measure.point.x", "must have its target sample.nod")
    for on in ({"sample"}, None):
        answered = refusal(sample(), misspelt(), on=on)
        assert answered == words


def test_a59_a_module_without_the_target_is_not_absent() -> None:
    words = told("sample.node.last", "must have its target measure.point")
    for on in (None, {"sample"}):
        answered = refusal(sample_last(), bare("measure"), on=on)
        assert answered == words


def test_a60_only_whom_a_version_does_not_suit_is_named() -> None:
    alpha = bare("alpha", need("sample", 1, 1))
    maybe = bare("alpha", need("sample", 1, 1, optional=True))
    beta = bare("beta", need("sample", 2, 2))
    answered = refusal(sample(), alpha, beta)
    assert answered == unfit("sample", 1, "beta (2 to 2)")
    both = unfit("sample", 3, "alpha (1 to 1), beta (2 to 2)")
    for first in (alpha, maybe):
        answered = refusal(sample(3), first, beta)
        assert answered == both
    answered = refusal(maybe, beta)
    assert answered == installed("sample", "beta")


def test_a61_only_who_requires_it_is_named_for_what_is_absent() -> None:
    alpha = bare("alpha", need("measure", optional=True))
    beta = bare("beta", need("measure"))
    answered = refusal(bare("sample"), alpha, beta)
    assert answered == installed("measure", "beta")


# Two faults at once: the earlier rule, over all modules.


def test_a62_the_rules_of_the_application_in_their_order() -> None:
    zeta = bare("zeta", need("missing"))
    answered = refusal(sample(), sample(), on={"gone"})
    assert answered == once("sample")
    answered = refusal(sample(), zeta, on={"gone"})
    assert answered == not_there("gone")
    answered = refusal(
        sample(), bare("alpha", need("gone")), bare("beta", need("sample", 2))
    )
    assert answered == installed("gone", "alpha")
    answered = refusal(sample(), bare("beta", need("sample", 2)), on={"beta"})
    assert answered == unfit("sample", 1, "beta (2 to 2)")
    ring = (bare("alpha", need("beta")), bare("beta", need("alpha")))
    answered = refusal(*ring, on={"alpha"})
    assert answered == enabled("beta", "alpha")
    answered = refusal(*ring, sample(), misspelt())
    assert answered == circle("alpha", "beta")


def test_a86_only_who_is_on_and_requires_it_is_named() -> None:
    needing = [bare(name, need("sample")) for name in ("alpha", "beta", "gamma")]
    delta = bare("delta", need("sample", optional=True))
    for order in permutations((bare("sample"), *needing, delta), 5):
        answered = refusal(*order, on={"alpha", "gamma", "delta"})
        assert answered == enabled("sample", "alpha", "gamma")


def test_a87_two_faults_of_one_rule_the_lowest_first() -> None:
    twice = (bare("sample"), bare("sample"), bare("alpha"), bare("alpha"))
    in_every_order(once("alpha"), *twice)
    in_every_order(not_there("Gone"), bare("zeta"), on={"zeta", "gone", "Gone"})
    missing = (bare("alpha", need("z")), bare("zeta", need("b")))
    in_every_order(installed("b", "zeta"), *missing)
    for lowest, words in (
        (2, unfit("measure", 1, "zeta (2 to 2)")),
        (1, enabled("measure", "zeta")),
    ):
        given = (
            bare("sample"),
            bare("measure"),
            bare("alpha", need("sample", lowest)),
            bare("zeta", need("measure", lowest)),
        )
        on = None if lowest == 2 else {"alpha", "zeta"}
        in_every_order(words, *given, on=on)


def in_every_order(words: str, *given: Module, on: object = None) -> None:
    for order in permutations(given):
        answered = refusal(*order, on=on)
        assert answered == words


def test_a88_the_earlier_rule_in_the_later_module() -> None:
    in_every_order(
        installed("gone", "beta"),
        bare("sample"),
        bare("alpha", need("sample", 2)),
        bare("beta", need("gone")),
        on=(),
    )
    in_every_order(
        unfit("separate", 1, "beta (2 to 2)"),
        bare("sample"),
        bare("separate"),
        bare("alpha", need("sample")),
        bare("beta", need("separate", 2)),
        on={"alpha"},
    )
    in_every_order(
        enabled("sample", "zeta"),
        bare("alpha", need("beta")),
        bare("beta", need("alpha")),
        bare("sample"),
        bare("zeta", need("sample")),
        on={"alpha", "beta", "zeta"},
    )


def test_a89_who_is_only_led_to_is_not_in_the_circle() -> None:
    given = (
        bare("alpha", need("beta"), need("sample")),
        bare("beta", need("alpha")),
        bare("sample"),
    )
    for on in (None, (), {"sample"}):
        in_every_order(circle("alpha", "beta"), *given, on=on)
    two = (
        bare("alpha", need("beta")),
        bare("beta", need("alpha"), need("measure")),
        bare("measure", need("sample")),
        bare("sample", need("measure")),
    )
    in_every_order(circle("alpha", "beta"), *two, on=())


ENDS = (1, 2, 9, 10, 999999999)


def test_a92_each_version_against_every_pair_of_ranges() -> None:
    ranges = [(low, high) for low in ENDS for high in ENDS if low <= high]
    asked = 0
    for version, one, other in product(ENDS, ranges, ranges):
        given = (
            bare("sample", version=version),
            bare("alpha", need("sample", *one)),
            bare("beta", need("sample", *other)),
        )
        unsuited = ", ".join(
            f"{name} ({low} to {high})"
            for name, (low, high) in (("alpha", one), ("beta", other))
            if not low <= version <= high
        )
        wanted = unfit("sample", version, unsuited) if unsuited else "made"
        answered = refusal(*given)
        assert answered == wanted, (version, one, other)
        asked += 1
    assert asked == 1125


def test_a56_the_two_arguments_have_the_asked_types() -> None:
    wrong_installed = told("installed", "must be a tuple of modules")
    for given in ([sample()], sample(), (node_kind(),), (Module,)):
        answered = said(assembly_of, given, frozenset())
        assert answered == wrong_installed
    wrong_enabled = told("enabled", "must be a frozen set of names")
    for on in (
        {"sample"},
        ("sample",),
        "sample",
        frozenset({""}),
        frozenset({"a b"}),
    ):
        answered = said(assembly_of, (sample(),), on)
        assert answered == wrong_enabled


def test_a97_the_arguments_first_and_the_kept_names_are_names() -> None:
    answered = said(Assembly, [], enabled=set())
    assert answered == told("installed", "must be a tuple of modules")
    for name in ("custom", "kernel"):
        answered = refusal(sample(), on={"sample", name})
        assert answered == not_there(name)


# What the words of the lower rows are said by way of this one.


@cache
def maybe_mark(owner: str, revision: int) -> Module:
    """``alpha`` or ``beta`` of A98: a link to ``measure.point`` and ``notes``."""
    point = PlainPoint()

    def build() -> type[Record]:
        class Mark(Record):
            near: Declared[Ref[point] | None] = field(
                Nullable(Link("measure.point", Ref[point])), default=None
            )

        return Mark

    record = gives(build)
    mark = kind(f"{owner}.mark", record)
    back = way(kind("measure.point", point, revision), "notes", mark, record.near)
    wanted = need("measure", 1, 9, optional=True)
    return module(owner, mark, needs=(wanted,), structures=(back,))


def point_module(revision: int) -> Module:
    return module("measure", kind("measure.point", PlainPoint(), revision))


def test_a98_two_strangers_about_one_absent_doctype() -> None:
    alpha, beta = maybe_mark("alpha", 1), maybe_mark("beta", 1)
    for order in permutations((alpha, beta)):
        made = assembled(*order)
        got = absent_links(made)
        assert got == (
            ("alpha.mark", "measure.point", "alpha.notes"),
            ("beta.mark", "measure.point", "beta.notes"),
        )
    differ = told(
        "measure.point",
        "must be described in one revision, not 1, as measure.point.alpha.notes "
        "says, and 2, as measure.point.beta.notes says",
    )
    for on in (None, {"alpha"}, ()):
        in_every_order(differ, alpha, maybe_mark("beta", 2), on=on)
    there = told(
        "measure.point",
        "must be described in revision 2, not 1, as measure.point.alpha.notes says",
    )
    for on in (None, {"measure"}, ()):
        in_every_order(there, alpha, point_module(2), on=on)


def absent_links(made: Assembly) -> tuple[tuple[str, str, str], ...]:
    return gives(
        lambda: tuple((o.start.key, o.target, o.reverse) for o in made.graph.inactive)
    )


def backs_of(made: Assembly) -> tuple[tuple[str, ...], tuple[object, ...]]:
    return gives(
        lambda: (tuple(o.reverse for o in made.graph.links), made.graph.inactive)
    )


def test_a98_only_the_ways_back_of_what_is_on() -> None:
    given = (sample(), stranger("alpha"), stranger("beta"))
    for on, wanted in (
        ({"sample", "alpha"}, ("alpha.notes",)),
        ({"sample", "beta"}, ("beta.notes",)),
        ({"sample"}, ()),
    ):
        for order in permutations(given):
            got = backs_of(assembled(*order, on=on))
            assert got == (wanted, ())


@cache
def twice_owned() -> Module:
    _, li, _ = rows_kinds()
    owned = rows_structures()[0]
    again = gives(Owned, li, by=read_of(li, "node"), order=read_of(li, "place"))
    return module("sample", node_kind(), li, structures=(owned, again))


def read_of(doctype: AnyDocType, name: str) -> object:
    record = gives(getattr, doctype, "record")
    held = gives(vars, record)
    return held[name]


def lost_link(*, owned_twice: bool = False) -> Module:
    """``sample`` with a link of its own to the misspelt ``sample.nod``."""

    def build() -> type[Record]:
        class Node(Record):
            near: Declared[Ref[Record] | None] = field(
                Nullable(Link("sample.nod", Ref[Record])), default=None
            )

        return Node

    node = kind("sample.node", gives(build))
    if not owned_twice:
        return module("sample", node)
    li = kind("sample.li", Li())
    owned = [gives(Owned, li, by=Li().node, order=Li().place) for _ in range(2)]
    return module("sample", node, li, structures=tuple(owned))


def test_a100_the_words_of_the_lower_rows() -> None:
    owner = told(
        "sample.li", "must be owned once, not again by sample.li.node to sample.node"
    )
    target = told("sample.node.near", "must have its target sample.nod")
    both = lost_link(owned_twice=True)
    for on in (None, ()):
        for given, words in zip(
            (twice_owned(), lost_link(), both), (owner, target, owner), strict=True
        ):
            in_every_order(words, given, bare("zeta"), on=on)
        record = gives(lambda: both.doctypes[1].record)
        x = kind("alpha.x", record)
        alpha = module("alpha", x, needs=(need("sample"),))
        rule = "must have one key, not alpha.x and sample.node"
        for order in permutations((both, alpha)):
            answered = refusal(*order, on=on)
            assert answered == told("Node", rule)


def test_a101_two_assemblies_that_differ_in_one_part_are_not_equal() -> None:
    first, extra = (sample(), separate()), (sample(), separate(), bare("zeta"))

    def make(given: tuple[Module, ...], on: set[str]) -> Assembly:
        return assembled(*given, on=on)

    # The graph follows from what is enabled, so it is told apart with it.
    changes = (
        (first, {"sample"}),
        (extra, {"sample"}),
        (first, {"sample", "separate"}),
        (first, set()),
    )
    told_apart(*((make(*one), make(*one)) for one in changes))


def test_a102_declaring_assembling_and_refusing_ask_no_kind(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    node, li, tr = rows_kinds()
    structures = rows_structures()
    job = kind("sample.job", Job())
    lives = (life(job), no_life(node), no_life(li), no_life(tr))
    watch = Watch(monkeypatch)
    watch.way(Module, "__init__")
    watch.way(Needs, "__init__")
    watch.way(Assembly, "__init__")
    watch.way(Assembly, "presence")
    one = module("sample", job, node, li, tr, structures=structures, lives=lives)
    made = assembled(one, bare("alpha", need("sample", optional=True)))
    assert presence(made, "sample") is Presence.ENABLED
    answered = declared("sample", job, node, lives=())
    assert answered == told("sample.job", "must have a lifecycle, or NoLifecycle")
    answered = declared("sample", job, job)
    assert answered == told("sample.job", "must be there once")
    answered = refusal(bare("alpha", need("sample", 2)), one)
    assert answered == unfit("sample", 1, "alpha (2 to 2)")
    alpha = module("alpha", kind("alpha.x", Node()))
    answered = refusal(sample(), alpha)
    rule = "must have one key, not alpha.x and sample.node"
    assert answered == told("Node", rule)
    answered = refusal(sample(), misspelt())
    assert answered == told("measure.point.x", "must have its target sample.nod")
    again = assembled(one, on=())
    assert again is not made


# Every wrong object in every place.


class Text(str):
    __slots__ = ()


class Number(int):
    pass


class Many(tuple):
    __slots__ = ()


class Some(frozenset):
    pass


class Unclassed:
    """An object that raises when it is asked for its class."""

    @property
    def __class__(self) -> type:
        raise RuntimeError


class Liar:
    """An object that names another class."""

    @property
    def __class__(self) -> type:
        return str


class Gone:
    pass


def gone() -> object:
    return weakref.proxy(Gone())


class Places:
    """The objects that are put everywhere, and where each of them is right."""

    def __init__(self) -> None:
        node = kind("sample.node", NodeUp())
        tree = gives(Tree, node, by=NodeUp().up)
        life_ = no_life(node)
        x = bare("x")
        needed = need("y")
        self.objects: dict[str, object] = {
            "null": None,
            "one": 1,
            "zero": 0,
            "true": True,
            "false": False,
            "float": 1.0,
            "long": 10**5000,
            "name": "x",
            "not a name": "a b",
            "empty": "",
            "reserved": "custom",
            "bytes": b"x",
            "tuple": (),
            "tuple of one": (1,),
            "list": [],
            "dict": {},
            "set": set(),
            "frozen": frozenset(),
            "frozen of x": frozenset({"x"}),
            "frozen of wrong": frozenset({"a b"}),
            "str class": str,
            "int class": int,
            "module class": Module,
            "own text": Text("x"),
            "own number": Number(1),
            "own tuple": Many(()),
            "own frozen": Some(),
            "gone": gone(),
            "unclassed": Unclassed(),
            "liar": Liar(),
            "namesake": namesake(Module),
            "a need": needed,
            "a doctype": node,
            "a structure": tree,
            "a life": life_,
            "a module": x,
        }
        self.x = x
        self.tree = tree
        self.node = node
        self.life = life_


#: The objects that can't stand in a frozen set.
UNHASHABLE = {"list", "dict", "set", "gone"}
#: The names and numbers that a right object may stand for.
NAMES = {"name"}
NUMBERS = {"one"}
BOOLS = {"true", "false"}


def test_a103_every_wrong_object_in_every_place() -> None:  # noqa: C901
    w = Places()
    o = w.objects
    module_args = {"name": "x", "version": 1, "stores": True}
    needs_args = {"module": "x", "lowest": 1, "highest": 999999999}

    def a_module(**given: object) -> str:
        return said(Module, **{**module_args, **given})

    def a_need(**given: object) -> str:
        return said(Needs, **{**needs_args, **given})

    def lowest(one: object) -> str:
        return a_need(lowest=one)

    def highest(one: object) -> str:
        return said(Needs, module="x", lowest=1, highest=one)

    def needs_part(one: object) -> str:
        return a_module(needs=(one,))

    def doctype_part(one: object) -> str:
        lives = (w.life,) if one is w.node else ()
        return a_module(name="sample", doctypes=(one,), lives=lives)

    def structure_part(one: object) -> str:
        doctypes, lives = (w.node,), (w.life,)
        return a_module(
            name="sample", doctypes=doctypes, lives=lives, structures=(one,)
        )

    def life_part(one: object) -> str:
        return a_module(name="sample", doctypes=(w.node,), lives=(one,))

    def installed_part(one: object) -> str:
        return said(Assembly, (one,), enabled=frozenset())

    def all_installed(one: object) -> str:
        return said(Assembly, one, enabled=frozenset())

    def all_enabled(one: object) -> str:
        return said(Assembly, (w.x,), enabled=one)

    def enabled_part(one: object) -> str:
        return said(Assembly, (w.x,), enabled=frozenset({one}))

    made = assembled(w.x)

    def asked(one: object) -> str:
        return said(made.presence, one)

    places: dict[str, tuple[Callable[[object], str], set[str]]] = {
        "Needs.module": (lambda one: a_need(module=one), NAMES),
        "Needs.lowest": (lowest, NUMBERS),
        "Needs.highest": (highest, NUMBERS),
        "Needs.optional": (lambda one: a_need(optional=one), BOOLS),
        "Module.name": (lambda one: a_module(name=one), NAMES),
        "Module.version": (lambda one: a_module(version=one), NUMBERS),
        "Module.stores": (lambda one: a_module(stores=one), BOOLS),
        "Module.needs": (lambda one: a_module(needs=one), {"tuple"}),
        "Module.doctypes": (lambda one: a_module(doctypes=one), {"tuple"}),
        "Module.structures": (lambda one: a_module(structures=one), {"tuple"}),
        "Module.lives": (lambda one: a_module(lives=one), {"tuple"}),
        "a need": (needs_part, {"a need"}),
        "a doctype": (doctype_part, {"a doctype"}),
        "a structure": (structure_part, {"a structure"}),
        "a life": (life_part, {"a life"}),
        "installed": (all_installed, {"tuple"}),
        "a module": (installed_part, {"a module"}),
        "enabled": (all_enabled, {"frozen", "frozen of x"}),
        "an enabled name": (enabled_part, NAMES),
        "presence": (asked, NAMES | {"reserved"}),
    }
    assert len(places) == 20
    wrong = []
    for place, (call, right) in places.items():
        for label in o:
            if place == "an enabled name" and label in UNHASHABLE:
                continue
            got = call(o[label])
            fits = (
                got == "made" if label in right else got.startswith("DefinitionError: ")
            )
            if not fits:
                wrong.append((place, label, got[:80]))
    assert wrong == []


def test_blind_08_an_object_of_a_class_built_on_one_of_ours_is_none() -> None:
    class OwnNeeds(Needs):
        pass

    class OwnModule(Module):
        pass

    class OwnOwned(Owned):
        pass

    class OwnTree(Tree):
        pass

    class OwnWay(Reverse):
        pass

    class OwnLife(Lifecycle):
        pass

    class OwnNoLife(NoLifecycle):
        pass

    node, li, tr = kinds = rows_kinds()
    job = kind("sample.job", Job())
    move = gives(Move, "ready", State.NEW, State.READY)
    own_need = gives(OwnNeeds, module="y", lowest=1, highest=1)
    answered = declared("x", needs=(own_need,))
    assert answered == told("x", "must have a tuple of needs")
    own_module = gives(OwnModule, name="y", version=1, stores=False)
    answered = said(assembly_of, (own_module,), frozenset())
    assert answered == told("installed", "must be a tuple of modules")
    structures = (
        gives(OwnOwned, li, by=Li().node, order=Li().place),
        gives(OwnTree, tr, by=Tr().up),
        gives(OwnWay, node, "lis", li, by=Li().node),
    )
    for structure in structures:
        answered = declared("sample", *kinds, structures=(structure,))
        assert answered == told("sample", "must have a tuple of structures")
    lives = (
        gives(OwnLife, job, Job().state, start=State.NEW, moves=(move,)),
        gives(OwnNoLife, job),
    )
    for one in lives:
        answered = declared("sample", job, lives=(one,))
        assert answered == told("sample", "must have a tuple of lifecycles")


def test_blind_03_what_brings_nothing_and_is_off_is_installed() -> None:
    made = assembled(sample(), bare("measure"), on={"sample"})
    assert presence(made, "measure") is Presence.INSTALLED


def test_blind_05_the_version_of_an_optional_need_of_what_is_off_is_judged() -> None:
    alpha = bare("alpha", need("sample", 2, 2, optional=True))
    answered = refusal(bare("sample"), alpha, on={"sample"})
    assert answered == unfit("sample", 1, "alpha (2 to 2)")


def test_blind_09_presence_compares_names_as_text() -> None:
    made = assembled(sample(), separate(), on={"sample"})
    assert presence(made, anew("sample")) is Presence.ENABLED
    assert presence(made, anew("separate")) is Presence.INSTALLED


def test_blind_09_all_who_need_one_are_named_whatever_object_the_name_is() -> None:
    def both(name: str, lowest: int = 1) -> list[Module]:
        return [bare(who, need(anew(name), lowest)) for who in ("alpha", "beta")]

    answered = refusal(*both("gone"))
    assert answered == installed("gone", "alpha", "beta")
    answered = refusal(bare("sample"), *both("sample", 2))
    assert answered == unfit("sample", 1, "alpha (2 to 2), beta (2 to 2)")
    answered = refusal(bare("sample"), *both("sample"), on={"alpha", "beta"})
    assert answered == enabled("sample", "alpha", "beta")


def test_blind_10_the_graph_cannot_be_given_to_replace() -> None:
    made = a6()
    taken = [one.name for one in gives(fields, made) if one.init]
    assert taken == []
    for name in ("graph", "enabled", "installed"):
        given = {name: gives(getattr, made, name)}
        answered = said(replace, made, **given)
        assert answered.startswith(("TypeError: ", "ValueError: ")), name


def test_blind_12_a_ring_of_five_is_all_of_it() -> None:
    names = ("alpha", "beta", "gamma", "delta", "epsilon")
    after = (*names[1:], names[0])
    ring = [bare(one, need(next_)) for one, next_ in zip(names, after, strict=True)]
    in_every_order(circle(*sorted(names)), *ring, on=())


def test_last_02_one_module_alone_and_off_has_to_fit_too() -> None:
    def build() -> type[Record]:
        class Other(Record):
            up: Declared[Ref["Node"]] = field(Link("sample.node", Ref["Node"]))

        return Other

    claimed = module("sample", node_kind(), kind("sample.x", gives(build)))
    words = (
        told(
            "sample.li",
            "must be owned once, not again by sample.li.node to sample.node",
        ),
        told("sample.node.near", "must have its target sample.nod"),
        told("sample.x.up", "must be written as the class of sample.node"),
        installed("gone", "alpha"),
    )
    given = (twice_owned(), lost_link(), claimed, bare("alpha", need("gone")))
    for one, wanted in zip(given, words, strict=True):
        answered = refusal(one, on=())
        assert answered == wanted


def test_last_03_only_the_very_name_is_there() -> None:
    for on, there in (((), Presence.INSTALLED), (None, Presence.ENABLED)):
        made = assembled(bare("ab"), on=on)
        assert presence(made, "ab") is there
        for other in ("a", "b", "AB", "Ab", "aB", "abc", "xab"):
            assert presence(made, other) is Presence.ABSENT, other


# The sequence test.

NEEDS = (None, True, False)  # no need, an optional one, a required one


def variants() -> dict:
    """Each of three modules with each need of the two others."""
    built = {}
    for name in "abc":
        first, second = (one for one in "abc" if one != name)
        for i, j in product(range(3), repeat=2):
            needs = [
                need(other, optional=NEEDS[at])
                for other, at in ((first, i), (second, j))
                if at
            ]
            built[name, i, j] = bare(name, *needs)
    return built


def reckoned(state: tuple[int, ...], needs: dict[str, set[str]]) -> object:
    """What the paper says comes out, by reckoning on names alone."""
    present = [name for name, at in zip("abc", state, strict=True) if at]
    on = [name for name, at in zip("abc", state, strict=True) if at == 2]
    missing = sorted({y for x in present for y in needs[x] if y not in present})
    if missing:
        who = [x for x in present if missing[0] in needs[x]]
        return installed(missing[0], *who)
    off = sorted({y for x in on for y in needs[x] if y not in on})
    if off:
        return enabled(off[0], *(x for x in on if off[0] in needs[x]))

    def reached(start: str) -> set[str]:
        found, todo = set(), list(needs[start])
        while todo:
            one = todo.pop()
            if one not in found:
                found.add(one)
                todo += needs[one]
        return found

    around = {x: reached(x) for x in present}
    rounding = [x for x in present if x in around[x]]
    if rounding:
        first = rounding[0]
        return circle(
            *(x for x in rounding if first in around[x] and x in around[first])
        )
    return tuple(present), tuple(on)


def attempt(installed_: tuple[Module, ...], on: frozenset[str]) -> object:
    try:
        made = assembly_of(installed_, on)
    except DefinitionError as refused:
        return f"DefinitionError: {refused}"
    return (
        tuple(one.name for one in made.installed),
        tuple(one.name for one in made.enabled),
    )


def test_a105_every_state_of_three_modules() -> None:
    built = variants()
    right = total = 0
    for state in product(range(3), repeat=3):
        present = tuple(name for name, at in zip("abc", state, strict=True) if at)
        on = frozenset(name for name, at in zip("abc", state, strict=True) if at == 2)
        for ab, ac, ba, bc, ca, cb in product(range(3), repeat=6):
            chosen = {"a": (ab, ac), "b": (ba, bc), "c": (ca, cb)}
            needs = {
                name: {
                    other
                    for other, at in zip(
                        (one for one in "abc" if one != name), pair, strict=True
                    )
                    if at == 2
                }
                for name, pair in chosen.items()
            }
            given = tuple(built[(name, *chosen[name])] for name in present)
            wanted = reckoned(state, needs)
            got = gives(attempt, given, on)
            assert got == wanted, (state, chosen)
            total += 1
            right += type(wanted) is tuple
    assert (total, right) == (19683, 8417)


#: What a step answers in a process where nothing else was made.
ONE_STEP = """
import sys, made_k19a
print(repr(made_k19a.STEPS[sys.argv[1]]()))
"""


def alone() -> dict[str, str]:
    """Ask each step in a new process, one process at a time."""
    path = os.pathsep.join([str(HERE), *sys.path])
    got = {}
    for name in STEPS:
        done = subprocess.run(  # noqa: S603  # a script of this file
            [sys.executable, "-c", ONE_STEP, name],
            env={**os.environ, "PYTHONPATH": path},
            capture_output=True,
            text=True,
            check=False,
        )
        assert done.returncode == 0, done.stderr
        got[name] = done.stdout.rstrip("\n")
    return got


def test_a105_every_sequence_of_one_two_and_three_steps() -> None:
    wanted = alone()
    first = {name: gives(step) for name, step in STEPS.items()}
    count = 0
    for length in (1, 2, 3):
        for names in product(STEPS, repeat=length):
            made: list[tuple[str, object]] = []
            for name in names:
                one = gives(STEPS[name])
                made.append((name, one))
                shown = gives(repr, one)
                assert shown == wanted[name], names
                for other, earlier in made:
                    kept = gives(repr, earlier)
                    assert kept == wanted[other], names
                    same = gives(lambda: earlier == first[other])  # noqa: B023
                    assert same, names
                    equal = gives(lambda: earlier == one)  # noqa: B023
                    assert equal is (wanted[other] == wanted[name]), names
            count += 1
    assert count == 819
