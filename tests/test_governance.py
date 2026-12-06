"""nodus-governance tests."""
from datetime import datetime, timezone, timedelta

import pytest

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
            OperatorScope(id="viewer", permissions=[PERM_VIEW_AUDIT_TRAIL], members=["vic"]),
            OperatorScope(id="manager", permissions=[PERM_MANAGE_POLICIES], members=["mo"]),
        ],
    )
    assert bundle.has_permission("vic", PERM_VIEW_AUDIT_TRAIL) is True
    assert bundle.has_permission("vic", PERM_MANAGE_POLICIES) is False
    assert bundle.has_permission("mo", PERM_MANAGE_POLICIES) is True
    assert bundle.has_permission("vic", PERM_MANAGE_EXTENSIONS) is False


# #4: has_permission and can_manage ignored the operator id, so any id got a
# permission whenever any scope in the bundle granted it.

def _managed_policy(**scope_kwargs):
    from nodus_governance import PolicyBundle

    return PolicyBundle(
        name="p",
        scopes=ScopeBundle(name="ops", scopes=[
            OperatorScope(id="managers", permissions=[PERM_MANAGE_POLICIES], **scope_kwargs),
        ]),
    )


# closes: #4
def test_can_manage_refuses_an_operator_outside_every_scope():
    policy = _managed_policy(members=["alice"])
    assert policy.can_manage("alice") is True
    assert policy.can_manage("anyone-at-all") is False
    assert policy.can_manage("") is False


# closes: #4
def test_a_scope_without_members_grants_nobody():
    policy = _managed_policy()
    assert policy.can_manage("alice") is False
    bundle = ScopeBundle(name="ops", scopes=[OperatorScope.admin()])
    assert bundle.has_permission("alice", PERM_MANAGE_POLICIES) is False


# closes: #4
def test_admin_membership_implies_every_permission_for_that_operator_only():
    bundle = ScopeBundle(name="ops", scopes=[OperatorScope.admin(members=["root"])])
    assert bundle.has_permission("root", PERM_MANAGE_EXTENSIONS) is True
    assert bundle.has_permission("someone-else", PERM_MANAGE_EXTENSIONS) is False
    assert [s.id for s in bundle.scopes_for("root")] == ["admin"]
    assert bundle.scopes_for("someone-else") == []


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


# #5: AuditEntry was documented immutable but was a plain dataclass, and all()
# / query() return the stored objects, so a caller could rewrite the trail.

def _trail_with_entries():
    audit = AuditTrail()
    for i in range(3):
        audit.record(actor_id="ops", action=str(i), resource="r", outcome="ok",
                     metadata={"n": i, "tags": ["a"], "nested": {"k": i}})
    return audit


# closes: #5
def test_audit_entry_fields_cannot_be_reassigned():
    import dataclasses

    audit = _trail_with_entries()
    for entry in (audit.all()[0], audit.query()[0]):
        with pytest.raises(dataclasses.FrozenInstanceError):
            entry.action = "tampered"
    assert [e.action for e in audit.all()] == ["0", "1", "2"]
    assert len(audit.query(action="0")) == 1


# closes: #5
def test_audit_entry_metadata_is_read_only_all_the_way_down():
    audit = _trail_with_entries()
    meta = audit.all()[0].metadata
    for edit in (
        lambda: meta.__setitem__("n", 99),
        lambda: meta.update(n=99),
        lambda: meta.pop("n"),
        lambda: meta["nested"].__setitem__("k", 99),
        lambda: meta["tags"].append("b"),
    ):
        with pytest.raises(TypeError):
            edit()
    assert audit.all()[0].metadata == {"n": 0, "tags": ["a"], "nested": {"k": 0}}


# closes: #5
def test_audit_entry_is_copied_from_the_callers_metadata():
    audit = AuditTrail()
    source = {"channel": "slack", "tags": ["a"]}
    audit.record(actor_id="o", action="a", resource="r", outcome="ok", metadata=source)
    source["channel"] = "changed"
    source["tags"].append("b")
    assert audit.all()[0].metadata == {"channel": "slack", "tags": ["a"]}


def test_audit_entry_metadata_still_serialises_and_compares():
    # A dict subclass, not a mappingproxy, so persisting it in on_record works.
    import copy
    import json
    import pickle

    captured = []
    audit = AuditTrail(on_record=captured.append)
    entry = audit.record(actor_id="o", action="a", resource="r", outcome="ok",
                         metadata={"k": [1, {"x": 2}]})
    assert json.loads(json.dumps(entry.metadata)) == {"k": [1, {"x": 2}]}
    assert entry.metadata == {"k": [1, {"x": 2}]}
    assert pickle.loads(pickle.dumps(entry)).metadata == entry.metadata
    assert copy.deepcopy(entry).metadata == entry.metadata
    assert captured[0] is entry
