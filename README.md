# nodus-governance

**Operator governance for Nodus AI systems: scopes, policy bundles, trust
surfaces, and an append-only audit trail.**

Provides the management-plane primitives for controlling what operators can
do, which approval rules apply, which channel peers are trusted, and an
in-memory log of governance decisions. No required external
dependencies — pure stdlib.

> **Status:** v0.1.0 — published on [PyPI](https://pypi.org/project/nodus-governance/) (the only release).

---

## Install

```bash
pip install nodus-governance
```

---

## What it provides

| Component | Purpose |
|---|---|
| `OperatorScope` / `ScopeBundle` | Named permission sets for operators |
| `PolicyBundle` / `PolicyBundleRegistry` | Named approval rules + scope bundles |
| `TrustSurface` / `TrustEntry` | Allowlist/blocklist of peers, keyed by `(channel_id, peer_id)` |
| `AuditTrail` / `AuditEntry` | Append-only governance event log with multi-field query |

---

## Scopes and permissions

```python
from nodus_governance import (
    OperatorScope, ScopeBundle,
    PERM_ADMIN, PERM_MANAGE_POLICIES, PERM_VIEW_AUDIT_TRAIL,
)

# A scope is an id, a list of permission strings, and the operators it is granted to
auditor = OperatorScope(
    id="auditor",
    permissions=[PERM_VIEW_AUDIT_TRAIL],
    description="Can read the audit trail",
    members=["dana"],
)
print(auditor.has_permission(PERM_VIEW_AUDIT_TRAIL))  # True
print(auditor.has_permission(PERM_ADMIN))             # False

# Convenience constructors
admin = OperatorScope.admin(members=["root"])  # id="admin", permissions=["admin"]
read_only = OperatorScope.read_only()          # id="read-only", permissions=["audit.view"]
print(admin.has_permission(PERM_MANAGE_POLICIES))  # True: PERM_ADMIN implies every permission

# Collect scopes into a named bundle, and ask per operator
bundle = ScopeBundle(name="ops", scopes=[auditor, admin])
print(bundle.find_scope("admin"))  # OperatorScope | None
print(bundle.has_permission("dana", PERM_VIEW_AUDIT_TRAIL))  # True: dana is in auditor
print(bundle.has_permission("dana", PERM_MANAGE_POLICIES))   # False
print(bundle.has_permission("eve", PERM_VIEW_AUDIT_TRAIL))   # False: eve is in no scope
print([s.id for s in bundle.scopes_for("root")])
```

Output:

```
True
False
True
OperatorScope(id='admin', permissions=['admin'], description='Full admin', members=['root'])
True
False
False
['admin']
```

`ScopeBundle.has_permission(operator_id, permission)` returns True only if a
scope that lists `operator_id` in its `members` grants the permission. It fails
closed: an operator in no scope, an empty id, or a scope with no `members` gets
False. In 0.1.0 the operator id was ignored, so every id got any permission some
scope in the bundle granted (#4).

### Permission constants

| Constant | String value |
|---|---|
| `PERM_MANAGE_AGENTS` | `"agents.manage"` |
| `PERM_MANAGE_EXTENSIONS` | `"extensions.manage"` |
| `PERM_MANAGE_KEYS` | `"keys.manage"` |
| `PERM_MANAGE_POLICIES` | `"policies.manage"` |
| `PERM_VIEW_AUDIT_TRAIL` | `"audit.view"` |
| `PERM_MANAGE_TRUST` | `"trust.manage"` |
| `PERM_ADMIN` | `"admin"` (implies all permissions) |

`ALL_PERMISSIONS` is a `frozenset` of all seven.

---

## PolicyBundle and registry

```python
from nodus_governance import (
    OperatorScope, ScopeBundle, PolicyBundle, PolicyBundleRegistry,
)

policy = PolicyBundle(
    name="standard",
    # Plain dicts shaped like nodus-approvals rules; not validated here
    approval_rules=[{"action": "agent.run", "mode": "require"}],
    scopes=ScopeBundle(name="ops", scopes=[OperatorScope.admin(members=["operator-1"])]),
    description="Default policy",
)
print(policy.can_manage("operator-1"))  # True: operator-1 is in a scope granting policies.manage
print(policy.can_manage("intruder"))    # False: in no scope

registry = PolicyBundleRegistry()
registry.register(policy)               # replaces any bundle with the same name

print(registry.get("standard").name)    # PolicyBundle | None
print(len(registry.list_all()))         # list[PolicyBundle]
print(registry.unregister("standard"))  # True if it was registered
```

Output:

```
True
False
standard
1
True
```

`can_manage()` returns False when the bundle has no `scopes`, and otherwise asks
`ScopeBundle.has_permission` for that operator.

---

## TrustSurface

One `TrustSurface` holds entries for every channel; each call names the
channel and the peer.

```python
from nodus_governance import TrustSurface

surface = TrustSurface()  # default_trusted=False: unknown peers are untrusted

surface.trust("slack", "U123", granted_by="ops@example.com", reason="verified team member")
surface.block("slack", "U999", reason="known spam account")

print(surface.is_trusted("slack", "U123"))    # True
print(surface.is_trusted("slack", "U999"))    # False (blocked)
print(surface.is_trusted("slack", "U456"))    # False (unknown, deny-by-default)
print(surface.is_trusted("discord", "U123"))  # False (trust is per channel)

entry = surface.get("slack", "U123")          # TrustEntry | None
print(entry.trusted, entry.granted_by)
print(len(surface.list_by_channel("slack")))
print(surface.revoke("slack", "U123"))        # True if an entry was removed
print(surface.is_trusted("slack", "U123"))    # False again
```

Output:

```
True
False
False
False
True ops@example.com
2
True
False
```

`TrustEntry` fields: `peer_id`, `channel_id`, `trusted` (True = allowed,
False = blocked), `granted_by`, `reason`, `granted_at` (UTC `datetime`).
Pass `TrustSurface(default_trusted=True)` to trust unknown peers instead.

---

## AuditTrail

```python
from nodus_governance import AuditTrail

trail = AuditTrail()

trail.record(
    actor_id="operator-1",
    action="policy.applied",
    resource="agent-run:abc",
    outcome="success",
    metadata={"policy": "standard"},
)
trail.record(
    actor_id="operator-2",
    action="peer.blocked",
    resource="slack:U999",
    outcome="success",
)

# Filters are keyword-only and ANDed; results are most recent first
entries = trail.query(action="policy.applied")
entries = trail.query(actor_id="operator-1", outcome="success")
print([e.action for e in trail.query()])

entry = entries[0]
print(entry.id)         # UUID str
print(entry.actor_id, entry.action, entry.resource, entry.outcome, entry.metadata)
print(entry.timestamp)  # datetime (UTC)

print(len(trail), [e.action for e in trail.all()])  # all(): insertion order
```

Example output (the id and timestamp differ on every run):

```
['peer.blocked', 'policy.applied']
3870d8d6-7b1f-4e2d-8d94-294461f31e07
operator-1 policy.applied agent-run:abc success {'policy': 'standard'}
2026-12-05 23:52:14.592388+00:00
2 ['policy.applied', 'peer.blocked']
```

`query()` also takes `resource=`, `since=` (a `datetime`; a naive one is
treated as UTC) and `limit=` (default 100): it returns the `limit` most recent
matches, and `limit=0` returns none. (0.1.0 returned the *oldest* `limit`
matches, and every entry at `limit=0`; #3.)

`AuditTrail(on_record=callback, max_in_memory=100_000)`: `on_record` is called
with each new `AuditEntry` and is where durable storage belongs; exceptions it
raises are swallowed. The trail keeps the last `max_in_memory` entries and
drops the oldest beyond that.

The trail is **append-only at the API level**: there is no delete or update
method, and entries are read-only (since #5). `AuditEntry` is a frozen dataclass,
so assigning a field raises `dataclasses.FrozenInstanceError`, and its `metadata`
is a deep copy taken when it was recorded that refuses changes (`TypeError`),
nested dicts and lists included. It still behaves as a dict for reading:
`json.dumps`, equality and pickling work. The trail is not tamper-evident (no
hashing or signing); that is a property of where `on_record` persists it.

---

## Design

- **No required dependencies.** Pure stdlib (`threading`, `dataclasses`,
  `datetime`, `uuid`).
- **Thread-safe.** `PolicyBundleRegistry`, `TrustSurface`, and `AuditTrail`
  guard their state with `threading.Lock`. `OperatorScope` and `ScopeBundle`
  are plain dataclasses with no locking.
- **Deny-by-default trust.** `TrustSurface()` treats unknown peers as
  untrusted; a peer is trusted only after `trust()` (or with
  `default_trusted=True`).
- **Append-only audit log.** `AuditTrail` has no delete or update operations.
  Storage is in memory; persist through `on_record`.

---

## Development

```bash
pip install -e ".[dev]"
pytest tests/ -q
```

---

## License

MIT — see [LICENSE](LICENSE).
