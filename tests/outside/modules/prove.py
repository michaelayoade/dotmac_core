"""Run by the package of a module, against what is installed: A30 and Q32.

python -I prove.py <package> <folder with app.py> <where our package must be>
"""

import platform
import sys
import unittest
from importlib import import_module
from pathlib import Path

import dotmac_core
from dotmac_core.assembly import Presence

PACKAGE, FOLDER, INSTALLED = sys.argv[1:]
sys.path.insert(0, FOLDER)
theirs = import_module(PACKAGE)
app = import_module("app")


class Proof(unittest.TestCase):
    """A module that is installed takes part only when it is handed over."""

    def test_it_is_the_installed_package(self) -> None:
        for module in (dotmac_core, theirs):
            assert Path(module.__file__).is_relative_to(INSTALLED), module.__file__

    def test_it_is_there_only_when_it_is_handed_over(self) -> None:
        for handed_over, wanted in (
            ((), Presence.ABSENT),
            ((theirs.MODULE,), Presence.ENABLED),
            ((), Presence.ABSENT),
        ):
            assert app.application(*handed_over).presence("theirs") is wanted


if __name__ == "__main__":
    # Said for the release check: the Python, and each test by its name.
    sys.stderr.write(f"python {platform.python_version()}\n")
    unittest.main(argv=["prove", "-v"])
