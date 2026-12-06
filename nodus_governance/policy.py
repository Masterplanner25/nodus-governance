"""PolicyBundle — named set of approval rules + operator scopes."""
from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Optional

from .scope import ScopeBundle


@dataclass
class PolicyBundle:
    """A named governance policy that combines approval rules and operator scopes.

    Attributes
    ----------
    name:          Unique policy bundle name.
    approval_rules: List of ApprovalRule dicts (from nodus-approvals).
                   Stored as plain dicts for loose coupling.
    scopes:        ScopeBundle defining which operators manage this policy.
    description:   Human-readable description.
    """

    name: str
    approval_rules: list[dict] = field(default_factory=list)
    scopes: Optional[ScopeBundle] = None
    description: str = ""

    def can_manage(self, operator_id: str) -> bool:
        """Return True if *operator_id* has MANAGE_POLICIES permission in this bundle.

        Only through a scope that lists *operator_id* in its ``members`` (#4); see
        ``ScopeBundle.has_permission``. False when the bundle has no ``scopes``.
        """
        from .scope import PERM_MANAGE_POLICIES  # noqa: PLC0415
        if self.scopes is None:
            return False
        return self.scopes.has_permission(operator_id, PERM_MANAGE_POLICIES)


class PolicyBundleRegistry:
    """Thread-safe registry of ``PolicyBundle`` objects."""

    def __init__(self) -> None:
        self._bundles: dict[str, PolicyBundle] = {}
        self._lock = threading.Lock()

    def register(self, bundle: PolicyBundle) -> None:
        with self._lock:
            self._bundles[bundle.name] = bundle

    def get(self, name: str) -> Optional[PolicyBundle]:
        with self._lock:
            return self._bundles.get(name)

    def list_all(self) -> list[PolicyBundle]:
        with self._lock:
            return list(self._bundles.values())

    def unregister(self, name: str) -> bool:
        with self._lock:
            return self._bundles.pop(name, None) is not None

    def __len__(self) -> int:
        with self._lock:
            return len(self._bundles)
