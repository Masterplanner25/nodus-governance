"""AuditTrail — immutable append-only governance decision log."""
from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional


def _read_only(*_: Any, **__: Any) -> Any:
    raise TypeError("an audit entry's metadata is read-only")


class _FrozenDict(dict):
    """A ``dict`` that refuses every change.

    A dict subclass rather than ``types.MappingProxyType`` so that what callers
    already do with ``entry.metadata`` keeps working: ``json.dumps`` it, compare it
    to a dict, print it, pickle or deep-copy it.
    """

    __setitem__ = __delitem__ = _read_only
    clear = pop = popitem = setdefault = update = _read_only
    __ior__ = _read_only

    def __reduce__(self):
        return (type(self), (dict(self),))


class _FrozenList(list):
    """A ``list`` that refuses every change; see ``_FrozenDict``."""

    __setitem__ = __delitem__ = __iadd__ = __imul__ = _read_only
    append = extend = insert = pop = remove = clear = sort = reverse = _read_only

    def __reduce__(self):
        return (type(self), (list(self),))


def _freeze(value: Any) -> Any:
    """A deep, read-only copy of *value*'s dicts and lists (#5)."""
    if isinstance(value, dict):
        return _FrozenDict((k, _freeze(v)) for k, v in value.items())
    if isinstance(value, (list, tuple)):
        frozen = [_freeze(v) for v in value]
        return tuple(frozen) if isinstance(value, tuple) else _FrozenList(frozen)
    return value


@dataclass(frozen=True)
class AuditEntry:
    """One immutable governance event in the audit trail.

    Frozen (#5): assigning to a field raises ``dataclasses.FrozenInstanceError``,
    and ``metadata`` is a deep read-only copy taken at creation, so neither the
    entry nor anything nested in its metadata can be edited through a reference
    returned by ``record()``, ``all()``, ``query()`` or passed to ``on_record``.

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

    def __post_init__(self) -> None:
        # Frozen, so the copy is written past the dataclass's own __setattr__.
        # Covers entries built directly too, not only through record().
        object.__setattr__(self, "metadata", _freeze(dict(self.metadata or {})))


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
