"""Objects that carry a mark are never pickled. Internal.

With the public hooks of ``pickle``, the mark of one object could be put on
another, and ``made`` would take it (D-060). A class says
``__reduce_ex__ = __setstate__ = unpicklable``: the first refuses every
protocol, the second a state from whoever goes around that. ``dataclass`` with
slots keeps a ``__setstate__`` only of the class itself.
"""

from typing import Never


def unpicklable(self: object, *_: object) -> Never:
    """Refuse, whatever was asked."""
    message = f"{type(self).__name__.lower()}: must not be pickled"
    raise TypeError(message)
