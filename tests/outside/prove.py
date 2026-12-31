"""Run by each package from outside, against what is installed: F01 to F10.

python -I prove.py <package> <folder with app.py> <where our package must be>
"""

import platform
import sys
import unittest
from copy import copy, deepcopy
from importlib import import_module
from pathlib import Path

import dotmac_core
from dotmac_core.conformance import problems
from dotmac_core.fields import (
    MISSING,
    Accepted,
    DefinitionError,
    IsMissing,
    IsNull,
    Rejected,
)
from dotmac_core.kinds import BUILT_IN, Kinds, ReadyKind, UnknownKind
from dotmac_core.record import part_of, record_from, values_of
from dotmac_core.schema import (
    Member,
    RecordError,
    Refused,
    Schema,
    UnknownField,
    schema_of,
)

PACKAGE, FOLDER, INSTALLED = sys.argv[1:]
sys.path.insert(0, FOLDER)
theirs = import_module(PACKAGE)
app = import_module("app")
KINDS = Kinds((*BUILT_IN, theirs.KIND))
CODE = theirs.KIND.code


def built(*, null: bool = False) -> object:
    """Let data choose the kind."""
    return KINDS.build(CODE, {}, null=null).value


class Proof(unittest.TestCase):
    """The same questions for each of the three sources of a field."""

    def setUp(self) -> None:
        """Put the same fields in a record, a module and data."""
        members = (
            Member("value", built()),
            Member("maybe", built(null=True)),
            Member("filled", built(), default=app.GOOD[1]),
            Member("both", built(null=True), default=None),
        )
        full = schema_of(app.Sample).extended("more", schema_of(app.Added))
        self.full = full.extended("custom", Schema("Custom", members))
        self.sources = ("", "more.", "custom.")

    def given(self, value: object, name: str = "value") -> dict[str, object]:
        """Give what is needed, with one value said by its full name."""
        fine = {f"{source}value": app.GOOD[0] for source in self.sources}
        none = {f"{source}maybe": None for source in self.sources}
        return {**fine, **none, name: value}

    def test_it_is_the_installed_package(self) -> None:
        for module in (dotmac_core, theirs):
            assert Path(module.__file__).is_relative_to(INSTALLED), module.__file__

    def test_the_kind_has_no_problems(self) -> None:
        assert problems(built(), good=app.GOOD, wrong=app.WRONG) == ()

    def test_good_values_from_every_source(self) -> None:
        for good in app.GOOD:
            for source in self.sources:
                name = f"{source}value"
                answer = record_from(app.Sample, self.given(good, name), self.full)
                assert isinstance(answer, Accepted), answer
                values = values_of(answer.value)
                assert values.of(name) == good
                assert values.read_by(name, built()) == good
                given = {one.name: one.given for one in values.items}
                assert given[name]
                assert not given[f"{source}filled"]
                more = part_of(answer.value, "more", app.Added)
                assert more.value == (good if source == "more." else app.GOOD[0])
                assert app.added(answer.value) == more.value
                assert answer.value.value == (good if source == "" else app.GOOD[0])
            assert app.make(good).value == good

    def test_the_same_fault_from_every_source(self) -> None:
        for wrong in (*app.WRONG, None, MISSING):
            fault = built().validate(wrong)
            assert isinstance(fault, Rejected)
            for source in self.sources:
                name = f"{source}value"
                answer = record_from(app.Sample, self.given(wrong, name), self.full)
                assert answer == Rejected((Refused(name, fault.errors),)), answer
            with self.assertRaises(RecordError) as refused:
                app.make(wrong)
            assert refused.exception.errors == (Refused("value", fault.errors),)

    def test_a_default_that_is_said_counts_as_given(self) -> None:
        default = app.GOOD[1]
        assert app.make(app.GOOD[0]).filled == default
        for source in self.sources:
            name = f"{source}filled"
            said = record_from(app.Sample, self.given(default, name), self.full)
            left = record_from(app.Sample, self.given(app.GOOD[0]), self.full)
            assert said.value == left.value
            for answer, given in ((said, True), (left, False)):
                found = values_of(answer.value).items
                assert [one.given for one in found if one.name == name] == [given]

    def test_null_only_where_it_is_allowed(self) -> None:
        for source in self.sources:
            for one in ("value", "maybe", "filled", "both"):
                name = f"{source}{one}"
                answer = record_from(app.Sample, self.given(None, name), self.full)
                if one in {"maybe", "both"}:
                    assert values_of(answer.value).of(name) is None
                else:
                    assert answer == Rejected((Refused(name, (IsNull(),)),))

    def test_a_record_is_like_every_other(self) -> None:
        good, other = app.GOOD
        one, same = (
            record_from(app.Sample, self.given(good), self.full).value for _ in "ab"
        )
        assert one == same
        assert hash(one) == hash(same)
        assert copy(one) == deepcopy(one) == one
        assert repr(good) not in repr(one)
        for source in self.sources:
            given = self.given(other, f"{source}value")
            assert record_from(app.Sample, given, self.full).value != one

    def test_what_is_needed_cannot_be_left_out(self) -> None:
        for source in self.sources:
            for one in ("value", "maybe"):
                given = self.given(app.GOOD[0])
                del given[f"{source}{one}"]
                answer = record_from(app.Sample, given, self.full)
                assert answer == Rejected((Refused(f"{source}{one}", (IsMissing(),)),))

    def test_what_an_application_does_not_allow_does_not_exist(self) -> None:
        assert Kinds(BUILT_IN).build(CODE, {}) == Rejected((UnknownKind(CODE),))
        said = KINDS.build(CODE, {"unknown": 1})
        assert said == Rejected((UnknownField("unknown"),))
        for source in self.sources:
            given = self.given(1, f"{source}x")
            answer = record_from(app.Sample, given, self.full)
            assert answer == Rejected((UnknownField(f"{source}x"),))
        for wrong in ((theirs.KIND, theirs.KIND), (ReadyKind("text", built()),)):
            with self.assertRaises(DefinitionError):
                Kinds(wrong)


if __name__ == "__main__":
    # Said for the release check: the Python, and each test by its name.
    sys.stderr.write(f"python {platform.python_version()}\n")
    unittest.main(argv=["prove", "-v"])
