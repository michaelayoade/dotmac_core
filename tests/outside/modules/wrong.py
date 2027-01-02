from outside_modules import MODULE

from dotmac_core.assembly import Assembly
from dotmac_core.module import Module

Module(name="theirs", version=1)  # expect-mypy: call-arg expect-pyright: reportCallIssue
Assembly((MODULE,), enabled={"theirs"})  # expect-mypy: arg-type expect-pyright: reportArgumentType
Assembly([MODULE], enabled=frozenset())  # expect-mypy: arg-type expect-pyright: reportArgumentType
MODULE.version = 2  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
