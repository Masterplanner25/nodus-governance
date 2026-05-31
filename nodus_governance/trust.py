"""TrustSurface — allowlist/blocklist + pairing management across channels."""
from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


@dataclass
class TrustEntry:
    """One trusted or blocked identity on a channel.

    Attributes
    ----------
    peer_id:     Platform-native peer ID.
    channel_id:  Which channel this trust applies to.
    trusted:     True = allowed; False = blocked.
    granted_by:  Operator who granted/blocked.
    reason:      Optional human-readable rationale.
    granted_at:  UTC timestamp.
    """

    peer_id: str
    channel_id: str
    trusted: bool = True
    granted_by: Optional[str] = None
    reason: Optional[str] = None
    granted_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class TrustSurface:
    """Manage channel-level peer allowlists and blocklists.

    Each ``(channel_id, peer_id)`` pair has at most one trust entry.
    Unknown peers are treated as untrusted by default.

    Usage::

        surface = TrustSurface()
        surface.trust("slack", "U123", granted_by="ops@example.com")
        assert surface.is_trusted("slack", "U123") is True
        surface.block("slack", "U999")
        assert surface.is_trusted("slack", "U999") is False
    """

    def __init__(self, default_trusted: bool = False) -> None:
        """
        Args:
            default_trusted: When True, unknown peers are trusted by default.
                             Default: False (deny-by-default).
        """
        self._default_trusted = default_trusted
        self._entries: dict[tuple[str, str], TrustEntry] = {}
        self._lock = threading.Lock()

    def trust(
        self,
        channel_id: str,
        peer_id: str,
        *,
        granted_by: Optional[str] = None,
        reason: Optional[str] = None,
    ) -> TrustEntry:
        """Add or update a trust (allow) entry."""
        entry = TrustEntry(
            peer_id=peer_id, channel_id=channel_id, trusted=True,
            granted_by=granted_by, reason=reason,
        )
        with self._lock:
            self._entries[(channel_id, peer_id)] = entry
        return entry

    def block(
        self,
        channel_id: str,
        peer_id: str,
        *,
        granted_by: Optional[str] = None,
        reason: Optional[str] = None,
    ) -> TrustEntry:
        """Add or update a block (deny) entry."""
        entry = TrustEntry(
            peer_id=peer_id, channel_id=channel_id, trusted=False,
            granted_by=granted_by, reason=reason,
        )
        with self._lock:
            self._entries[(channel_id, peer_id)] = entry
        return entry

    def revoke(self, channel_id: str, peer_id: str) -> bool:
        """Remove the trust entry for *peer_id* on *channel_id*."""
        with self._lock:
            return self._entries.pop((channel_id, peer_id), None) is not None

    def is_trusted(self, channel_id: str, peer_id: str) -> bool:
        """Return True if *peer_id* is allowed on *channel_id*."""
        with self._lock:
            entry = self._entries.get((channel_id, peer_id))
        if entry is None:
            return self._default_trusted
        return entry.trusted

    def get(self, channel_id: str, peer_id: str) -> Optional[TrustEntry]:
        with self._lock:
            return self._entries.get((channel_id, peer_id))

    def list_by_channel(self, channel_id: str) -> list[TrustEntry]:
        with self._lock:
            return [e for (c, _), e in self._entries.items() if c == channel_id]

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)
