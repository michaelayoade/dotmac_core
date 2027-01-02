"""A right use of the program is a claim of the test: no other road ends a run."""

from pathlib import Path

import pytest
from calls_inside import calls_outside
from fixed import gives, read, refuses, said

HERE = Path(__file__).parent
#: The test files of each row; a row adds its own line.
ROWS = {
    "shared": ("rows.py", "test_rows.py"),
    "K05.1b": (
        "test_world_same.py",
        "test_world_schema.py",
        "test_world_schema_defaults.py",
        "test_world_declared.py",
        "test_world_values.py",
        "test_world_unchangeable.py",
        "test_world_fields.py",
        "test_world_record.py",
        "test_world_choice_field.py",
        "test_world_integer_field.py",
        "test_world_text_field.py",
        "test_world_decimal_field.py",
        "test_world_date_field.py",
        "test_world_datetime_field.py",
        "test_world_nullable.py",
        "test_same.py",
        "test_same_k07a.py",
        "test_schema.py",
        "test_record.py",
        "test_record_k06b.py",
        "test_choice_field.py",
        "test_integer_field.py",
        "test_text_field.py",
        "test_decimal_field.py",
        "test_date_field.py",
        "test_datetime_field.py",
        "test_nullable.py",
        "test_written_type.py",
        "test_written_init.py",
        "test_written_init_k15a.py",
        "test_any_written_type.py",
        "test_gone_types.py",
        "test_wrong_objects.py",
        "test_wrong_objects_k06c.py",
        "test_schema_extension.py",
        "test_carried.py",
        "test_self_holding.py",
        "test_self_holding_k06a.py",
        "test_boolean_field.py",
        "test_uuid_field.py",
        "test_k051b_promises.py",
        "row_k05_data.py",
    ),
    "K05.1c": (
        "test_kinds.py",
        "test_world_kinds.py",
        "test_world_kinds_crossed.py",
        "test_conformance.py",
        "test_world_conformance.py",
        "test_world_conformance_crossed.py",
        "row_k05_kinds.py",
        "row_k05_conformance.py",
    ),
    "K06a": ("test_doctype.py", "test_world_doctype.py", "row_k06a.py"),
    "K06b": ("test_snapshot.py", "test_world_snapshot.py", "row_k06b.py"),
    "K06c": ("test_description_first_use.py",),
    "K07a": (
        "test_link.py",
        "test_world_link.py",
        "test_world_unchangeable_k07a.py",
        "row_k07a.py",
    ),
    "K07b": (
        "test_structure.py",
        "test_structure_first_use.py",
        "test_world_structure.py",
        "row_k07b.py",
    ),
    "K08a": ("test_registry.py", "test_world_registry.py", "row_k08a.py"),
    "K08b": (
        "graph_other.py",
        "row_k08b.py",
        "test_graph.py",
        "test_world_graph.py",
        "test_world_graph_in.py",
    ),
    "K11a": (
        "row_k11a.py",
        "hostile.py",
        "foreign_signs.py",
        "near_texts.py",
        "test_actor_texts.py",
        "test_actor_neighbours.py",
        "test_actor_promises.py",
        "test_actor_many.py",
        "test_actor_two_issuers.py",
        "test_actor_at_once.py",
        "test_actor_hands_on.py",
        "test_actor_two_directories.py",
        "test_access_interrupted.py",
        "test_actor_withdrawal.py",
        "interleaved.py",
        "test_interleaved_walk.py",
        "test_actor_interleaved.py",
        "promise_parts.py",
        "test_actor_host.py",
        "lets_in_access.py",
        "pickled.py",
        "test_actor.py",
        "test_actor_crossing.py",
        "test_actor_paper.py",
        "test_world_actor.py",
        "walk.py",
        "test_worlds_actor.py",
        "test_access_questions.py",
    ),
    "K11b": (
        "row_k11b.py",
        "test_context_host.py",
        "test_context_texts.py",
        "test_context_neighbours.py",
        "test_context_promises.py",
        "test_context_interleaved.py",
        "test_context_states_apart.py",
        "test_context_two_gates.py",
        "test_context_named_person.py",
        "test_access_interrupted.py",
        "test_context.py",
        "test_context_crossing.py",
        "test_context_paper.py",
        "test_world_context.py",
        "test_worlds_context.py",
        "test_access_questions.py",
    ),
    "K15a": (
        "test_lifecycle.py",
        "test_lifecycle_first_use.py",
        "test_world_lifecycle.py",
        "row_k15a.py",
    ),
    "K19a": ("test_module.py", "test_assembly.py", "made_k19a.py", "row_k19a.py"),
    "D-133": (
        "test_outside_input.py",
        "test_every_exception.py",
    ),
}


@pytest.mark.parametrize("name", [name for files in ROWS.values() for name in files])
def test_every_call_of_the_program_is_a_claim(name: str) -> None:
    found = calls_outside(HERE / name)
    assert found == []


SAMPLE = """\
import pytest
from dotmac_core.registry import Registry

MADE = Registry(())
LATE = gives(Registry, ())


@pytest.mark.parametrize("one", [Registry(())])
def test_one(one, two=Registry(())):
    Registry(())
    gives(Registry, (Registry(()),))
    said(lambda: Registry(()))
    gives(Registry, ()).find("a.b")
    with pytest.raises(ValueError):
        Registry(())
    kept = lambda: Registry(())


@pytest.fixture
def held():
    return gives(Registry, ())


def made():
    return Registry(())


def test_two():
    gives(made)


def test_properties(w):
    w.registry.doctypes
    read(w.registry, "doctypes")
    gives(lambda: w.registry.doctypes)


def test_operators(w):
    one = gives(Registry, ())
    one == w
    one[w]
    hash(w)
    repr(w)
    f"{one}"
    one is w
    gives(eq, one, w)


def of(two: Registry) -> bool:
    return two != 1


def test_asserts(w):
    assert said(w, 1) == "made"
    answer = said(w, 1)
    assert answer == "made"
"""


def test_what_the_check_refuses(tmp_path: Path) -> None:
    path = tmp_path / "test_sample.py"
    path.write_text(SAMPLE, encoding="utf-8")
    lines = {int(one.split(":")[1]) for one in gives(calls_outside, path)}
    wrong = {4, 5, 8, 9, 10, 11, 13, 14, 15, 16, 21}
    wrong |= {33, 40, 41, 42, 43, 44, 50, 54}
    assert lines == wrong


class OtherError(Exception):
    """Not the kind that is waited for."""


def _raise(kind: type[Exception]) -> None:
    raise kind


@pytest.mark.parametrize(
    ("call", "words"),
    [
        (lambda: _raise(OtherError), "AssertionError: OtherError, not the refusal"),
        (lambda: None, "AssertionError: made, not refused"),
    ],
    ids=["another", "none"],
)
def test_what_refuses_takes(call: object, words: str) -> None:
    answer = said(refuses, ValueError, call)
    assert answer == words


def test_the_refusal_that_is_waited_for_is_given() -> None:
    answer = refuses(ValueError, _raise, ValueError)
    assert type(answer) is ValueError


def test_what_read_gives() -> None:
    answer = read(1 + 2j, "real")
    assert answer == 1.0
