"""One line for each thing that was checked."""

from outside_catalogue.show_doctypes import (
    show_description,
    show_doctype_refusals,
    show_identity,
    show_snapshot_refusals,
)
from outside_catalogue.show_lifecycle import show_lifecycle, show_lifecycle_refusals
from outside_catalogue.show_links import show_link_refusals, show_links, show_strangers
from outside_catalogue.show_registry import show_registry, show_registry_refusals


def main() -> None:
    show_strangers()
    show_identity()
    show_description()
    show_doctype_refusals()
    show_snapshot_refusals()
    show_links()
    show_link_refusals()
    show_registry()
    show_registry_refusals()
    show_lifecycle()
    show_lifecycle_refusals()


if __name__ == "__main__":
    main()
