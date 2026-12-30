from importlib.resources import files

import dotmac_core


def test_the_package_says_that_it_is_typed() -> None:
    assert dotmac_core.__doc__
    assert files("dotmac_core").joinpath("py.typed").is_file()
