# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versioning: [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

---

## [0.2.0] — 2026-12-06

**A minor, because two things callers relied on change** (#4, #5): permission checks
are per operator and fail closed, so a scope without `members` grants nobody; and a
recorded `AuditEntry` can no longer be edited. The first release with a git tag and a
GitHub release; 0.1.0 was published to PyPI only.

### Added

- **`py.typed`**: the package's annotations are visible to type checkers. mypy is
  clean on the package; the wheel ships the marker, and CI checks that it does.

### Changed

- Packaging metadata: an SPDX `license = "MIT"` expression with `license-files`,
  keywords, classifiers (Python 3.11 to 3.13, which CI tests; `Topic :: Security`,
  `Typing :: Typed`), and Changelog and Issues links on PyPI. 0.1.0 declared no
  classifiers.

### Fixed

- **`PolicyBundle.can_manage(operator_id)` and `ScopeBundle.has_permission` ignored
  the operator id** (#4). Nothing linked an operator to a scope, so every id, `""`
  included, got any permission some scope in the bundle granted. `OperatorScope` now
  has `members` (operator ids; `admin()` and `read_only()` take `members=` too), and
  both checks count only scopes the operator is a member of. New:
  `OperatorScope.has_member()`, `ScopeBundle.scopes_for()`. **Not additive, and it
  fails closed:** a scope built without `members` now grants nobody, so a caller
  relying on the old answer gets False until it lists its operators.

- **`AuditTrail.query(limit=N)` returned the oldest N matches, not the newest** (#3).
  It took the tail of the newest-first list, so once more than `limit` entries (100 by
  default) matched, the most recent ones were silently dropped. It now returns the
  `limit` most recent matches, newest first. `limit=0` returns none; it used to
  return every entry.

- **`AuditEntry` is immutable, as documented** (#5). It was a plain dataclass, and
  `all()` / `query()` return the stored objects, so any caller could rewrite the
  trail in place (`entry.action = "tampered"` changed what later queries saw). It is
  now a frozen dataclass, and `metadata` is a deep read-only copy taken at creation,
  nested dicts and lists included; it still reads, compares, pickles and
  `json.dumps` as a dict. **Not additive:** code that edited a recorded entry now
  gets `FrozenInstanceError` or `TypeError`; build a new entry with
  `dataclasses.replace` instead.

---

## [0.1.0] — 2026-05-31

Initial release.

### Added

> Corrected 2026-12-05: the entry as first written described an API that did
> not ship. The list below is checked against the published 0.1.0 wheel, whose
> sources are identical to `main` at the time of correction.

- **Permission constants** — `PERM_MANAGE_AGENTS` (`"agents.manage"`),
  `PERM_MANAGE_EXTENSIONS` (`"extensions.manage"`), `PERM_MANAGE_KEYS`
  (`"keys.manage"`), `PERM_MANAGE_POLICIES` (`"policies.manage"`),
  `PERM_VIEW_AUDIT_TRAIL` (`"audit.view"`), `PERM_MANAGE_TRUST`
  (`"trust.manage"`), `PERM_ADMIN` (`"admin"`, implies all),
  `ALL_PERMISSIONS` (frozenset of all).

- **`OperatorScope`** — dataclass `(id, permissions: list[str], description)`.
  `has_permission(perm)` (True for `PERM_ADMIN` too); `admin()` and
  `read_only()` constructors.

- **`ScopeBundle`** — dataclass `(name, scopes: list[OperatorScope])`.
  `has_permission(operator_id, perm)`, `find_scope(scope_id)`.

- **`PolicyBundle`** — dataclass `(name, approval_rules: list[dict], scopes:
  ScopeBundle | None, description)`. `can_manage(operator_id)`.

- **`PolicyBundleRegistry`** — thread-safe registry of `PolicyBundle` objects.
  `register`, `unregister`, `get`, `list_all`, `len()`.

- **`TrustEntry`** — one trust or block record. Fields: `peer_id`,
  `channel_id`, `trusted` (bool), `granted_by`, `reason`, `granted_at`.

- **`TrustSurface`** — allowlist/blocklist keyed by `(channel_id, peer_id)`,
  deny-by-default unless `default_trusted=True`. `trust(channel_id, peer_id,
  *, granted_by?, reason?)`, `block(...)`, `revoke(channel_id, peer_id)`,
  `is_trusted(channel_id, peer_id)`, `get(channel_id, peer_id)`,
  `list_by_channel(channel_id)`. Thread-safe.

- **`AuditEntry`** — one governance event. Fields: `id` (UUID), `timestamp`
  (UTC datetime), `actor_id`, `action`, `resource`, `outcome`, `metadata`.

- **`AuditTrail(on_record=None, max_in_memory=100_000)`** — append-only
  in-memory log. `record(*, actor_id, action, resource, outcome,
  metadata=None)`. `query(*, actor_id?, action?, resource?, outcome?,
  since?, limit=100)` returns matches most recent first. `all()` returns
  every entry in insertion order. Thread-safe. No delete or update
  operations.

- **28 tests** in `tests/test_governance.py`.

- **No required dependencies** — pure stdlib.

[0.2.0]: https://github.com/Masterplanner25/nodus-governance/releases/tag/v0.2.0
[0.1.0]: https://pypi.org/project/nodus-governance/0.1.0/
