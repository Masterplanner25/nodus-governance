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
    """Named set of permissions granted to an operator or operator group.

    Attributes
    ----------
    id:           Unique scope identifier.
    permissions:  List of permission strings (see PERM_* constants).
    description:  Human-readable label.
    """

    id: str
    permissions: list[str] = field(default_factory=list)
    description: str = ""

    def has_permission(self, permission: str) -> bool:
        """Return True if this scope grants *permission* (or ADMIN)."""
        return PERM_ADMIN in self.permissions or permission in self.permissions

    @classmethod
    def admin(cls, scope_id: str = "admin") -> "OperatorScope":
        return cls(id=scope_id, permissions=[PERM_ADMIN], description="Full admin")

    @classmethod
    def read_only(cls, scope_id: str = "read-only") -> "OperatorScope":
        return cls(id=scope_id, permissions=[PERM_VIEW_AUDIT_TRAIL])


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
        """Return True if any scope in the bundle grants *permission*."""
        return any(s.has_permission(permission) for s in self.scopes)

    def find_scope(self, scope_id: str) -> Optional[OperatorScope]:
        return next((s for s in self.scopes if s.id == scope_id), None)
