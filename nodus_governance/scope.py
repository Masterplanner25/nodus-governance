"""OperatorScope and ScopeBundle — what operators are permitted to do."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


# Well-known permission strings
PERM_MANAGE_EXTENSIONS  = "extensions.manage"
PERM_MANAGE_AGENTS      = "agents.manage"
PERM_MANAGE_KEYS        = "keys.manage"
PERM_MANAGE_POLICIES    = "policies.manage"
PERM_VIEW_AUDIT_TRAIL   = "audit.view"
PERM_MANAGE_TRUST       = "trust.manage"
PERM_ADMIN              = "admin"   # implies all permissions

ALL_PERMISSIONS: frozenset[str] = frozenset({
    PERM_MANAGE_EXTENSIONS, PERM_MANAGE_AGENTS, PERM_MANAGE_KEYS,
    PERM_MANAGE_POLICIES, PERM_VIEW_AUDIT_TRAIL, PERM_MANAGE_TRUST,
    PERM_ADMIN,
})


@dataclass
class OperatorScope:
    """Named set of permissions granted to the operators listed in ``members``.

    Attributes
    ----------
    id:           Unique scope identifier.
    permissions:  List of permission strings (see PERM_* constants).
    description:  Human-readable label.
    members:      Operator ids this scope is granted to (#4). A scope with no
                  members grants nobody: ``ScopeBundle.has_permission`` and
                  ``PolicyBundle.can_manage`` only count scopes the operator is in.
    """

    id: str
    permissions: list[str] = field(default_factory=list)
    description: str = ""
    members: list[str] = field(default_factory=list)

    def has_permission(self, permission: str) -> bool:
        """Return True if this scope grants *permission* (or ADMIN)."""
        return PERM_ADMIN in self.permissions or permission in self.permissions

    def has_member(self, operator_id: str) -> bool:
        """Return True if this scope is granted to *operator_id*."""
        return bool(operator_id) and operator_id in self.members

    @classmethod
    def admin(cls, scope_id: str = "admin", members: Optional[list[str]] = None) -> "OperatorScope":
        return cls(id=scope_id, permissions=[PERM_ADMIN], description="Full admin",
                   members=list(members or []))

    @classmethod
    def read_only(cls, scope_id: str = "read-only", members: Optional[list[str]] = None) -> "OperatorScope":
        return cls(id=scope_id, permissions=[PERM_VIEW_AUDIT_TRAIL], members=list(members or []))


@dataclass
class ScopeBundle:
    """Named collection of ``OperatorScope`` objects.

    Used in ``PolicyBundle`` to associate a set of approval rules with
    the operator scopes that can administer them.

    Attributes
    ----------
    name:   Bundle name.
    scopes: Ordered list of scopes.
    """

    name: str
    scopes: list[OperatorScope] = field(default_factory=list)

    def has_permission(self, operator_id: str, permission: str) -> bool:
        """Return True if a scope that *operator_id* is a member of grants *permission*.

        #4: this used to ignore *operator_id* and answer for the bundle as a whole,
        so every operator id got the permission whenever any scope granted it. It
        fails closed now: an operator in no scope, an empty id, or a bundle whose
        scopes list no members all get False.
        """
        return any(
            s.has_member(operator_id) and s.has_permission(permission) for s in self.scopes
        )

    def scopes_for(self, operator_id: str) -> list[OperatorScope]:
        """The scopes in this bundle that *operator_id* is a member of."""
        return [s for s in self.scopes if s.has_member(operator_id)]

    def find_scope(self, scope_id: str) -> Optional[OperatorScope]:
        return next((s for s in self.scopes if s.id == scope_id), None)
