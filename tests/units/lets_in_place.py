"""The part of ``lets_in`` for places and memberships (DEC-026).

It needs ``place`` (K12a) beside what ``lets_in_access.py`` needs. The paper lines
are those of ``work/k12a``. Every call gives things made anew; the subjects, tenants
and the moment are those of ``lets_in_access``.
"""

from collections.abc import Mapping
from dataclasses import replace
from types import MappingProxyType
from typing import Final, override
from uuid import UUID

from lets_in import doctypes, node
from lets_in_access import ADA, A, B

from dotmac_core.snapshot import Ref, Snapshot

# isort: split
# Sorted apart: a tree without ``place`` would take it for another package.
from dotmac_core.place import (
    Found,
    Installation,
    InTenant,
    Membership,
    Memberships,
    Place,
    Tenant,
)

SHARED_ID: Final = UUID(int=7)  # one record ID, in both (K12a line 188)


def places() -> Mapping[str, Place]:
    """Give every kind of place, two tenants for one member (K12a lines 82, 114-116)."""
    return MappingProxyType(
        {"A": InTenant(A), "B": InTenant(B), "the installation": Installation()}
    )


def found(tenant: UUID = A) -> Mapping[str, Found]:
    """Give how Ada may stand in a tenant, every-right too (K12a l. 92-94)."""
    open_tenant = Tenant(id=tenant, active=True)
    member = Membership(tenant_id=tenant, subject_id=ADA, active=True)
    gone = replace(member, active=False)
    every, none = frozenset({ADA}), frozenset[UUID]()
    cases = {
        "member": ((member,), none),
        "withdrawn": ((gone,), none),
        "every right": ((), every),
        "withdrawn and every right": ((gone,), every),
        "member and every right": ((member,), every),
        "no member": ((), none),
    }
    return MappingProxyType(
        {
            name: Found(tenant=open_tenant, memberships=held, every_right=right)
            for name, (held, right) in cases.items()
        }
    )


class Everywhere(Memberships):
    """Ada, Bob and the robot belong to every tenant asked for."""

    @override
    def find(self, tenant_id: UUID, subject_ids: frozenset[UUID]) -> Found:
        held = tuple(
            Membership(tenant_id=tenant_id, subject_id=one, active=True)
            for one in sorted(subject_ids)
        )
        tenant = Tenant(id=tenant_id, active=True)
        return Found(tenant=tenant, memberships=held, every_right=frozenset())


def same_record_in_two_tenants() -> tuple[Snapshot[object], Snapshot[object]]:
    """Give one reference and record, stored in A and in B (K12a lines 188-189)."""
    plain = doctypes()["plain"]
    record = node()()
    reference = Ref(plain, SHARED_ID)
    one, other = (reference.at(plain, 1, record, tenant=tenant) for tenant in (A, B))
    return one, other
