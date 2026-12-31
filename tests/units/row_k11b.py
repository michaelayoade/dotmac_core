"""K11b execution context: the public calls, written by hand from its paper."""

from types import SimpleNamespace

from fixed import gives, read
from lets_in_access import Delegated, clock, delegation, entry, signed_in
from row_k11a import as_it_is, refusing, shaped

from dotmac_core.context import (
    Context,
    Delegation,
    DelegationReason,
    Delegations,
    Gate,
    Line,
    NotDelegated,
    Reach,
)

MODULE = "dotmac_core.context"
#: Each public name and what it has.
MEMBERS = {
    "Reach": {"OWN", "ALL"},
    "Line": {"doctype", "action", "reach", "fields"},
    "Delegation": {
        "id",
        "giver_id",
        "service_id",
        "tenant_id",
        "lines",
        "valid_until",
        "withdrawn",
    },
    "Given": set(),
    "Delegations": {"find"},
    "DelegationReason": {"UNKNOWN", "OTHER_SERVICE", "WITHDRAWN", "EXPIRED", "GIVER"},
    "NotDelegated": {"reason"},
    "Context": {"actor", "correlation_id", "delegation", "origin"},
    "Gate": {"own", "delegated", "made"},
}
#: Each callable and its parameters, as ``rows.MARKS`` says.
HOW = {
    "Line": "*doctype *action *reach *fields",
    "Delegation": (
        "*id *giver_id *service_id *tenant_id *lines *valid_until *withdrawn"
    ),
    "NotDelegated": "reason",
    "Context": "/seal",
    "Gate": "entries delegations clock",
    "Gate.own": "actor correlation_id",
    "Gate.delegated": "actor correlation_id delegation_id",
    "Gate.made": "context",
    "Delegations.find": "self delegation_id",
}


def world() -> SimpleNamespace:
    """The parts of the right calls."""
    desk = gives(entry)
    gate = gives(Gate, (desk,), Delegated(), clock)
    robot = gives(signed_in, desk, "robot")
    grant = gives(delegation)
    context = read(gives(gate.own, robot, read(grant, "id")), "value")
    return SimpleNamespace(
        desk=desk, gate=gate, robot=robot, grant=grant, context=context
    )


def right(w: SimpleNamespace) -> dict[str, tuple[object, dict[str, object]]]:
    """One right call of each, with every parameter."""
    grant_id = read(w.grant, "id")
    line = {
        "doctype": "sample.node",
        "action": "read",
        "reach": Reach.OWN,
        "fields": frozenset(),
    }
    parts = (
        "id",
        "giver_id",
        "service_id",
        "tenant_id",
        "lines",
        "valid_until",
        "withdrawn",
    )
    stored = {name: read(w.grant, name) for name in parts}

    def made(answer: object) -> object:
        """Of a context, what it carries: two are equal only to themselves."""
        context = read(answer, "value")
        return tuple(
            read(context, name) for name in ("actor", "correlation_id", "delegation")
        )

    host = {"entries": (w.desk,), "delegations": Delegated(), "clock": clock}
    own = {"actor": w.robot, "correlation_id": grant_id}
    return {
        "Line": (shaped(Line, as_it_is), line),
        "Delegation": (shaped(Delegation, as_it_is), stored),
        "NotDelegated": (
            shaped(NotDelegated, as_it_is),
            {"reason": DelegationReason.GIVER},
        ),
        "Context": (refusing(Context), {"seal": None}),
        "Gate": (shaped(Gate, type), host),
        "Gate.own": (shaped(w.gate.own, made), own),
        "Gate.delegated": (
            shaped(w.gate.delegated, made),
            {**own, "delegation_id": grant_id},
        ),
        "Gate.made": (shaped(w.gate.made, as_it_is), {"context": w.context}),
        "Delegations.find": (
            shaped(Delegations.find, as_it_is),
            {"self": Delegated(), "delegation_id": grant_id},
        ),
    }
