"""nodus-governance tests."""
from datetime import datetime, timezone, timedelta


from nodus_governance import (
    ALL_PERMISSIONS,
    PERM_MANAGE_AGENTS,
    PERM_MANAGE_EXTENSIONS,
    PERM_MANAGE_POLICIES,
    PERM_VIEW_AUDIT_TRAIL,
    AuditTrail,
    OperatorScope,
    PolicyBundle,
    PolicyBundleRegistry,
    ScopeBundle,
    TrustSurface,
)


# ── OperatorScope ─────────────────────────────────────────────────────────────

def test_scope_has_permission_direct():
    s = OperatorScope(id="s1", permissions=[PERM_MANAGE_AGENTS])
    assert s.has_permission(PERM_MANAGE_AGENTS) is True
    assert s.has_permission(PERM_MANAGE_EXTENSIONS) is False


def test_scope_admin_implies_all():
    s = OperatorScope.admin()
    for perm in ALL_PERMISSIONS:
        assert s.has_permission(perm) is True


def test_scope_read_only():
    s = OperatorScope.read_only()
    assert s.has_permission(PERM_VIEW_AUDIT_TRAIL) is True
    assert s.has_permission(PERM_MANAGE_EXTENSIONS) is False


def test_scope_bundle_has_permission():
    bundle = ScopeBundle(
        name="ops",
        scopes=[
            OperatorScope(id="viewer", permissions=[PERM_VIEW_AUDIT_TRAIL]),
            OperatorScope(id="manager", permissions=[PERM_MANAGE_POLICIES]),
        ],
    )
    assert bundle.has_permission("any-op", PERM_VIEW_AUDIT_TRAIL) is True
    assert bundle.has_permission("any-op", PERM_MANAGE_EXTENSIONS) is False


def test_scope_bundle_find_scope():
    bundle = ScopeBundle(name="b", scopes=[OperatorScope(id="s1"), OperatorScope(id="s2")])
    assert bundle.find_scope("s1") is not None
    assert bundle.find_scope("missing") is None


# ── PolicyBundle ──────────────────────────────────────────────────────────────

def test_policy_bundle_creation():
    bundle = PolicyBundle(
        name="default-policy",
        approval_rules=[{"action_pattern": "exec.*", "mode": "require"}],
        description="Require approval for exec actions",
    )
    assert bundle.name == "default-policy"
    assert len(bundle.approval_rules) == 1


def test_policy_bundle_registry():
    reg = PolicyBundleRegistry()
    b = PolicyBundle(name="p1")
    reg.register(b)
    assert reg.get("p1") is b
    assert len(reg) == 1


def test_policy_bundle_registry_unregister():
    reg = PolicyBundleRegistry()
    reg.register(PolicyBundle(name="p1"))
    assert reg.unregister("p1") is True
    assert reg.get("p1") is None
    assert reg.unregister("p1") is False


def test_policy_bundle_list_all():
    reg = PolicyBundleRegistry()
    reg.register(PolicyBundle(name="a"))
    reg.register(PolicyBundle(name="b"))
    assert len(reg.list_all()) == 2


# ── TrustSurface ──────────────────────────────────────────────────────────────

def test_trust_surface_default_untrusted():
    surface = TrustSurface()
    assert surface.is_trusted("slack", "U-unknown") is False


def test_trust_surface_default_trusted():
    surface = TrustSurface(default_trusted=True)
    assert surface.is_trusted("slack", "U-unknown") is True


def test_trust_and_is_trusted():
    surface = TrustSurface()
    surface.trust("slack", "U123", granted_by="ops@")
    assert surface.is_trusted("slack", "U123") is True


def test_block_overrides_trust():
    surface = TrustSurface(default_trusted=True)
    surface.block("slack", "U999", reason="spammer")
    assert surface.is_trusted("slack", "U999") is False


def test_revoke_trust():
    surface = TrustSurface()
    surface.trust("slack", "U123")
    assert surface.revoke("slack", "U123") is True
    assert surface.is_trusted("slack", "U123") is False


def test_revoke_unknown_returns_false():
    assert TrustSurface().revoke("slack", "U-nonexistent") is False


def test_trust_entry_metadata():
    surface = TrustSurface()
    entry = surface.trust("discord", "D456", granted_by="admin", reason="employee")
    assert entry.granted_by == "admin"
    assert entry.reason == "employee"
    assert entry.trusted is True
    assert entry.granted_at is not None


def test_list_by_channel():
    surface = TrustSurface()
    surface.trust("slack", "U1")
    surface.trust("slack", "U2")
    surface.trust("discord", "D1")
    slack_entries = surface.list_by_channel("slack")
    assert len(slack_entries) == 2
    assert all(e.channel_id == "slack" for e in slack_entries)


def test_trust_surface_len():
    surface = TrustSurface()
    surface.trust("slack", "U1")
    surface.block("slack", "U2")
    assert len(surface) == 2


# ── AuditTrail ────────────────────────────────────────────────────────────────

def test_audit_record_creates_entry():
    audit = AuditTrail()
    entry = audit.record(
        actor_id="ops@", action="peer.trusted",
        resource="slack:U123", outcome="success",
    )
    assert entry.actor_id == "ops@"
    assert entry.action == "peer.trusted"
    assert entry.id
    assert entry.timestamp is not None
    assert len(audit) == 1


def test_audit_query_by_actor():
    audit = AuditTrail()
    audit.record(actor_id="alice", action="a", resource="r", outcome="ok")
    audit.record(actor_id="bob", action="b", resource="r", outcome="ok")
    results = audit.query(actor_id="alice")
    assert len(results) == 1
    assert results[0].actor_id == "alice"


def test_audit_query_by_action():
    audit = AuditTrail()
    audit.record(actor_id="ops", action="policy.created", resource="p1", outcome="ok")
    audit.record(actor_id="ops", action="peer.blocked", resource="u1", outcome="ok")
    results = audit.query(action="policy.created")
    assert len(results) == 1


def test_audit_query_by_outcome():
    audit = AuditTrail()
    audit.record(actor_id="ops", action="a", resource="r", outcome="denied")
    audit.record(actor_id="ops", action="b", resource="r", outcome="success")
    denied = audit.query(outcome="denied")
    assert len(denied) == 1
    assert denied[0].outcome == "denied"


def test_audit_query_since():
    audit = AuditTrail()
    now = datetime.now(timezone.utc)
    audit.record(actor_id="ops", action="a", resource="r", outcome="ok")
    results = audit.query(since=now - timedelta(seconds=5))
    assert len(results) == 1


def test_audit_query_limit():
    audit = AuditTrail()
    for i in range(10):
        audit.record(actor_id="ops", action=f"a{i}", resource="r", outcome="ok")
    results = audit.query(limit=3)
    assert len(results) == 3


# closes: #3
def test_audit_query_limit_keeps_the_newest_matches():
    # The count alone passed while the oldest matches came back.
    audit = AuditTrail()
    for i in range(5):
        audit.record(actor_id="ops", action=str(i), resource="r", outcome="ok")
    assert [e.action for e in audit.query()] == ["4", "3", "2", "1", "0"]
    assert [e.action for e in audit.query(limit=2)] == ["4", "3"]
    assert [e.action for e in audit.query(action="1", limit=5)] == ["1"]


# closes: #3
def test_audit_query_limit_zero_returns_nothing():
    # `[-0:]` was the whole list, so limit=0 returned every entry.
    audit = AuditTrail()
    for i in range(3):
        audit.record(actor_id="ops", action=str(i), resource="r", outcome="ok")
    assert audit.query(limit=0) == []
    assert audit.query(limit=-1) == []


def test_audit_on_record_callback():
    callbacks = []
    audit = AuditTrail(on_record=callbacks.append)
    audit.record(actor_id="ops", action="test", resource="r", outcome="ok")
    assert len(callbacks) == 1
    assert callbacks[0].action == "test"


def test_audit_metadata():
    audit = AuditTrail()
    entry = audit.record(
        actor_id="ops", action="peer.trusted", resource="slack:U1",
        outcome="success", metadata={"channel": "slack", "peer": "U1"},
    )
    assert entry.metadata["channel"] == "slack"


def test_audit_all_returns_insertion_order():
    audit = AuditTrail()
    audit.record(actor_id="a", action="first", resource="r", outcome="ok")
    audit.record(actor_id="b", action="second", resource="r", outcome="ok")
    entries = audit.all()
    assert entries[0].action == "first"
    assert entries[1].action == "second"


def test_audit_max_in_memory():
    audit = AuditTrail(max_in_memory=5)
    for i in range(10):
        audit.record(actor_id="ops", action=f"a{i}", resource="r", outcome="ok")
    assert len(audit) == 5
