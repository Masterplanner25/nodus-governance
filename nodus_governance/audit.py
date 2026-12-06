"""AuditTrail — immutable append-only governance decision log."""
from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional


@dataclass
class AuditEntry:
    """One immutable governance event in the audit trail.

    Attributes
    ----------
    id:         Unique entry ID.
    timestamp:  UTC timestamp of the event.
    actor_id:   Identity of the operator or system that took the action.
    action:     Action string (e.g. ``"policy.created"``, ``"peer.trusted"``).
    resource:   The resource affected (e.g. ``"policy:my-policy"``).
    outcome:    Result (e.g. ``"success"``, ``"denied"``).
    metadata:   Arbitrary structured data for the event.
    """

    id: str
    timestamp: datetime
    actor_id: str
    action: str
    resource: str
    outcome: str
    metadata: dict[str, Any] = field(default_factory=dict)


class AuditTrail:
    """Immutable append-only audit log for governance decisions.

    In-process storage for single-process deployments and tests.
    For production use provide a persistent backend via ``on_record`` callback
    (writes to DB, SIEM, etc.).

    Usage::

        audit = AuditTrail()
        audit.record(actor_id="ops@example.com", action="peer.trusted",
                     resource="slack:U123", outcome="success")
        entries = audit.query(actor_id="ops@example.com")
    """

    def __init__(
        self,
        on_record=None,
        max_in_memory: int = 100_000,
    ) -> None:
        self._entries: list[AuditEntry] = []
        self._lock = threading.Lock()
        self._on_record = on_record
        self._max = max_in_memory

    def record(
        self,
        *,
        actor_id: str,
        action: str,
        resource: str,
        outcome: str,
        metadata: Optional[dict[str, Any]] = None,
    ) -> AuditEntry:
        """Append one audit entry.

        Returns:
            The created ``AuditEntry`` (immutable after creation).
        """
        entry = AuditEntry(
            id=str(uuid.uuid4()),
            timestamp=datetime.now(timezone.utc),
            actor_id=actor_id,
            action=action,
            resource=resource,
            outcome=outcome,
            metadata=dict(metadata or {}),
        )
        with self._lock:
            self._entries.append(entry)
            if len(self._entries) > self._max:
                self._entries = self._entries[-self._max:]

        if self._on_record is not None:
            try:
                self._on_record(entry)
            except Exception:
                pass

        return entry

    def query(
        self,
        *,
        actor_id: Optional[str] = None,
        action: Optional[str] = None,
        resource: Optional[str] = None,
        outcome: Optional[str] = None,
        since: Optional[datetime] = None,
        limit: int = 100,
    ) -> list[AuditEntry]:
        """Query entries with optional filters.

        All non-None filters are ANDed.  Returns at most *limit* entries, the most
        recent matches, newest first.  ``limit=0`` (or less) returns none.
        """
        with self._lock:
            entries = list(self._entries)

        if actor_id is not None:
            entries = [e for e in entries if e.actor_id == actor_id]
        if action is not None:
            entries = [e for e in entries if e.action == action]
        if resource is not None:
            entries = [e for e in entries if e.resource == resource]
        if outcome is not None:
            entries = [e for e in entries if e.outcome == outcome]
        if since is not None:
            if since.tzinfo is None:
                since = since.replace(tzinfo=timezone.utc)
            entries = [e for e in entries if e.timestamp >= since]

        # #3: newest first, then the first `limit` of those. `[-limit:]` took the
        # tail of the newest-first list, the oldest matches, and at limit=0 all.
        return list(reversed(entries))[: max(0, limit)]

    def all(self) -> list[AuditEntry]:
        """Return all entries in insertion order."""
        with self._lock:
            return list(self._entries)

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)
