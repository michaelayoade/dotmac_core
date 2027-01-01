"""One line for each thing that was checked."""

from outside_catalogue.show_doctypes import (
    show_description,
    show_doctype_refusals,
    show_identity,
    show_snapshot_refusals,
)


def main() -> None:
    show_identity()
    show_description()
    show_doctype_refusals()
    show_snapshot_refusals()


if __name__ == "__main__":
    main()
