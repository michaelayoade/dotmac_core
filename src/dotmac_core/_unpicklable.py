"""Objects that carry a mark are never pickled. Internal.

With the public hooks of ``pickle``, the mark of one object could be put on
another, and ``made`` would take it (D-060).
"""

from typing import Never


def _refuse(self: object, *_: object) -> Never:
    message = f"{type(self).__name__.lower()}: must not be pickled"
    raise TypeError(message)


def unpicklable[C: type](kind: C) -> C:
    """Refuse every reduction, and a state from whoever goes around that."""
    # Set from outside: ``dataclass`` with slots gives the class a ``__setstate__``
    # of its own, over one that it inherits.
    for name in ("__reduce_ex__", "__setstate__"):
        setattr(kind, name, _refuse)
    return kind
