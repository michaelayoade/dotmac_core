"""What a link keeps of how it was written: it takes a module of K07a."""

from functools import partial
from importlib import import_module
from typing import ForwardRef, get_type_hints

from apart import apart, gives, twice
from fixed import read, told_apart


def _link_to_a_name(read_as: type[object]) -> object:
    """Make a link to ``"Node"``, after the program read that name as a class."""
    named = ForwardRef("Node")

    def reader() -> None:
        pass

    reader.__annotations__ = {"x": named}
    get_type_hints(reader, localns={"Node": read_as})
    # Brought in here: the module makes fields while it is read.
    links = import_module("dotmac_core.link")
    return links.Link("sample.node", links.Ref[named])


def test_two_links_differ_by_what_was_written_alone() -> None:
    pairs = twice(
        partial(gives, _link_to_a_name, int), partial(gives, _link_to_a_name, str)
    )
    claim = [apart(read(one, "to")) for one, _ in pairs]
    assert claim == [apart("Node")] * 2
    told_apart(*pairs)
