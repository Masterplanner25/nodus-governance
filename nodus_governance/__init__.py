"""nodus-governance — operator-facing management plane for Nodus.

Scope:
    PERM_* constants        — permission string constants
    ALL_PERMISSIONS         — frozenset of all defined permissions
    OperatorScope           — named set of permissions
    ScopeBundle             — collection of OperatorScope objects

Policy:
    PolicyBundle            — named approval_rules + ScopeBundle
    PolicyBundleRegistry    — thread-safe registry

Trust:
    TrustEntry              — one trust/block record for a channel peer
    TrustSurface            — allowlist/blocklist per (channel_id, peer_id)

Audit:
    AuditEntry              — one immutable governance event
    AuditTrail              — append-only log; record() + query()
"""
from .audit import AuditEntry, AuditTrail
from .policy import PolicyBundle, PolicyBundleRegistry
from .scope import (
    ALL_PERMISSIONS,
    PERM_ADMIN,
    PERM_MANAGE_AGENTS,
    PERM_MANAGE_EXTENSIONS,
    PERM_MANAGE_KEYS,
    PERM_MANAGE_POLICIES,
    PERM_MANAGE_TRUST,
    PERM_VIEW_AUDIT_TRAIL,
    OperatorScope,
    ScopeBundle,
)
from .trust import TrustEntry, TrustSurface

__all__ = [
    # Scope
    "PERM_MANAGE_EXTENSIONS",
    "PERM_MANAGE_AGENTS",
    "PERM_MANAGE_KEYS",
    "PERM_MANAGE_POLICIES",
    "PERM_VIEW_AUDIT_TRAIL",
    "PERM_MANAGE_TRUST",
    "PERM_ADMIN",
    "ALL_PERMISSIONS",
    "OperatorScope",
    "ScopeBundle",
    # Policy
    "PolicyBundle",
    "PolicyBundleRegistry",
    # Trust
    "TrustEntry",
    "TrustSurface",
    # Audit
    "AuditEntry",
    "AuditTrail",
]
