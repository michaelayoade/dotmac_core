"""Which run made a list: said by the program itself, never by a file name."""

from __future__ import annotations

import os
import sys
from typing import Final

VERSION: Final = f"{sys.version_info[0]}.{sys.version_info[1]}"


def origin() -> dict[str, str]:
    """Give this Python and, as GitHub tells it, the revision, run and attempt."""
    return {
        "python": VERSION,
        "revision": os.environ.get("GITHUB_SHA", ""),
        "run": os.environ.get("GITHUB_RUN_ID", ""),
        "attempt": os.environ.get("GITHUB_RUN_ATTEMPT", ""),
    }
