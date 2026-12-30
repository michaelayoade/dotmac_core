"""One question for every definition and answer: does it stay as it was made?"""

from dataclasses import FrozenInstanceError, fields

import pytest


def assert_fixed(answer: object) -> None:
    for name in ["extra", *(field.name for field in fields(answer))]:
        with pytest.raises((FrozenInstanceError, TypeError)):
            setattr(answer, name, 1)
    assert not hasattr(answer, "__dict__")
