"""Run by each package from outside, against what is installed: F01 to F10.

python -I prove.py <package> <folder with app.py> <where our package must be>
"""

import sys
import unittest
from importlib import import_module
from pathlib import Path

import dotmac_core
from dotmac_core.conformance import problems
from dotmac_core.fields import MISSING, Accepted, DefinitionError, IsNull, Rejected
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
            Member("filled", built(), default=app.GOOD[1]),
            Member("maybe", built(null=True), default=None),
        )
        full = schema_of(app.Sample).extended("more", schema_of(app.Added))
        self.full = full.extended("custom", Schema("Custom", members))
        self.sources = ("", "more.", "custom.")

    def given(self, value: object, name: str = "value") -> dict[str, object]:
        """Give what is needed, with one value said by its full name."""
        fine = {f"{source}value": app.GOOD[0] for source in self.sources}
        return {**fine, "maybe": None, name: value}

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
            assert app.make(good).value == good
            assert app.added(answer.value) == app.GOOD[0] or source == "more."
            assert part_of(answer.value, "more", app.Added).value == app.GOOD[0]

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
        for source, default in zip(
            self.sources,
            (app.make(app.GOOD[0]).filled, app.Added.filled.default, app.GOOD[1]),
            strict=True,
        ):
            name = f"{source}filled"
            said = record_from(app.Sample, self.given(default, name), self.full)
            left = record_from(app.Sample, self.given(app.GOOD[0]), self.full)
            assert said.value == left.value
            for answer, given in ((said, True), (left, False)):
                found = values_of(answer.value).items
                assert [one.given for one in found if one.name == name] == [given]

    def test_null_only_where_it_is_allowed(self) -> None:
        for name, allowed in (
            ("both", True),
            ("custom.maybe", True),
            ("filled", False),
        ):
            answer = record_from(app.Sample, self.given(None, name), self.full)
            refused = Rejected((Refused(name, (IsNull(),)),))
            assert isinstance(answer, Accepted) if allowed else answer == refused

    def test_what_an_application_does_not_allow_does_not_exist(self) -> None:
        assert Kinds(BUILT_IN).build(CODE, {}) == Rejected((UnknownKind(CODE),))
        said = KINDS.build(CODE, {"unknown": 1})
        assert said == Rejected((UnknownField("unknown"),))
        answer = record_from(app.Sample, {**self.given(app.GOOD[0]), "custom.x": 1})
        assert isinstance(answer, Rejected)
        for wrong in ((theirs.KIND, theirs.KIND), (ReadyKind("text", built()),)):
            with self.assertRaises(DefinitionError):
                Kinds(wrong)


if __name__ == "__main__":
    unittest.main(argv=["prove", "-q"])
