# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versioning: [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

---

## [0.1.0] — 2026-05-31

Initial release — prepared, not yet published.

### Added

- **Permission constants** — `PERM_MANAGE_AGENTS`, `PERM_MANAGE_EXTENSIONS`,
  `PERM_MANAGE_KEYS`, `PERM_MANAGE_POLICIES`, `PERM_VIEW_AUDIT_TRAIL`,
  `PERM_MANAGE_TRUST`, `PERM_ADMIN`, `ALL_PERMISSIONS` (frozenset of all).

- **`OperatorScope`** — named set of permissions. `has(perm)` checks
  membership. Immutable (frozen dataclass).

- **`ScopeBundle`** — collection of `OperatorScope` objects. `get(name)`,
  `list_all()`, `add(scope)`. Thread-safe.

- **`PolicyBundle`** — named approval_rules dict + `ScopeBundle`. Fields:
  `name`, `approval_rules` (action → mode string), `scope_bundle`.

- **`PolicyBundleRegistry`** — thread-safe registry of `PolicyBundle` objects.
  `register`, `unregister`, `get`, `list_all`.

- **`TrustEntry`** — one trust or block record. Fields: `peer_id`, `allowed`
  (bool), `reason`, `recorded_at`.

- **`TrustSurface`** — per-channel allowlist/blocklist with deny-by-default
  option. `allow(peer_id, reason?)`, `block(peer_id, reason?)`,
  `revoke(peer_id)`, `is_allowed(peer_id)`, `get(peer_id)`. Thread-safe.

- **`AuditEntry`** — one immutable governance event. Fields: `id` (UUID),
  `event_type`, `actor_id`, `target_id`, `payload`, `timestamp` (UTC datetime).

- **`AuditTrail`** — append-only log. `record(event_type, actor_id?,
  target_id?, payload?)`. `query(event_type?, actor_id?, target_id?, limit?)`
  returns matching entries in insertion order. Thread-safe. No delete or
  update operations.

- **28 tests** in `tests/test_governance.py`.

- **No required dependencies** — pure stdlib.

[0.1.0]: https://github.com/Masterplanner25/nodus-governance/releases/tag/v0.1.0
