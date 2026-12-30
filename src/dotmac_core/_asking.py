"""Ask a part of the host, and keep nothing of what it raised. Internal."""

from collections.abc import Callable
from contextlib import suppress


def asked[T](ask: Callable[[], T], otherwise: Exception) -> T:
    """Give the answer, or raise ``otherwise`` if the part did not give one."""
    # What the host raised could hold evidence: nothing of it is kept or passed on.
    with suppress(Exception):
        return ask()
    raise otherwise from None
