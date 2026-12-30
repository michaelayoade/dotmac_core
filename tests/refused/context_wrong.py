from datetime import UTC, datetime
from typing import override
from uuid import UUID

from dotmac_core.actor import Actor
from dotmac_core.context import (
    Context,
    Delegation,
    Delegations,
    Gate,
    Given,
    Line,
    Reach,
)
from dotmac_core.fields import Accepted


class Stored(Delegations):
    @override
    def find(self, delegation_id: UUID) -> Given | None:
        return None


def clock() -> datetime:
    return datetime.now(UTC)


def close(context: Context) -> None: ...


def use(gate: Gate, actor: Actor, key: UUID, delegation: Delegation) -> None:
    close()  # expect-mypy: call-arg expect-pyright: reportCallIssue
    close(None)  # expect-mypy: arg-type expect-pyright: reportArgumentType
    close(actor)  # expect-mypy: arg-type expect-pyright: reportArgumentType
    close(gate.own(actor, key))  # expect-mypy: arg-type expect-pyright: reportArgumentType
    gate.own(actor, key, key)  # expect-mypy: call-arg expect-pyright: reportCallIssue
    gate.own(actor)  # expect-mypy: call-arg expect-pyright: reportCallIssue
    gate.own(None, key)  # expect-mypy: arg-type expect-pyright: reportArgumentType
    gate.own(actor, "x")  # expect-mypy: arg-type expect-pyright: reportArgumentType
    gate.delegated(actor, key)  # expect-mypy: call-arg expect-pyright: reportCallIssue
    gate.delegated(actor, key, delegation)  # expect-mypy: arg-type expect-pyright: reportArgumentType
    gate.own(actor, key).value  # expect-mypy: union-attr expect-pyright: reportAttributeAccessIssue expect-pyright: reportUnknownMemberType
    answer = gate.own(actor, key)
    if isinstance(answer, Accepted):
        answer.value.actor = actor  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
        answer.value.delegation = None  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
        answer.value.correlation_id = key  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue
        answer.value.origin = None  # expect-mypy: misc expect-pyright: reportAttributeAccessIssue


Context()  # expect-mypy: call-arg expect-pyright: reportCallIssue
Context("x")  # expect-mypy: arg-type expect-pyright: reportArgumentType
Context(actor=None)  # expect-mypy: call-arg expect-pyright: reportCallIssue
Gate((), Stored())  # expect-mypy: call-arg expect-pyright: reportCallIssue
Gate(("x",), Stored(), clock)  # expect-mypy: arg-type expect-pyright: reportArgumentType
Line(doctype="a.b", action="c", reach="own", fields=frozenset())  # expect-mypy: arg-type expect-pyright: reportArgumentType
Line(doctype="a.b", action="c", reach=Reach.OWN, fields="all")  # expect-mypy: arg-type expect-pyright: reportArgumentType
