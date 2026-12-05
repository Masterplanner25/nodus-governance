# nodus-governance — Claude instructions

## What this is, and where it sits

Management-plane primitives for operators: permission constants and `OperatorScope` /
`ScopeBundle` (`scope.py`), `PolicyBundle` / `PolicyBundleRegistry` (`policy.py`),
`TrustSurface` / `TrustEntry`, a per-`(channel_id, peer_id)` allowlist and blocklist
(`trust.py`), and `AuditTrail` / `AuditEntry`, an append-only event log (`audit.py`).
Pure stdlib, no required dependencies. Published to **PyPI** as `nodus-governance`
(0.1.0 is the only release).

It is a standalone package in the Nodus ecosystem (listed under Tier 4 in the language
repo's `docs/ecosystem/README.md`, although it depends on nothing):

- It does **not** depend on `nodus-lang`, and it is **not** a registered dependent: the
  language repo's release gate (`C:\dev\Coding Language\tools\nodus_lang_dependents.json`)
  does not run this suite.
- `PolicyBundle.approval_rules` holds plain dicts shaped like nodus-approvals rules, for
  loose coupling; there is no import of `nodus_approvals`.
- `C:\dev\claw` (repo `infinityclaw`) lists it as a dependency but does not import it.

## Running and testing

```powershell
cd C:\dev\nodus-governance
& "C:/dev/Coding Language/.venv/Scripts/python.exe" -m pytest -q
```

The language repo's `.venv` has this package installed editable from this checkout.
**There is no CI in this repo** (no `.github/workflows/`): a local run is the only check
before merge.

Ruff is not configured here and `ruff check .` is not clean (unused imports in
`policy.py` and the tests). It is not a gate in this repo; do not read its output as a
regression you caused.

## Rules

- **The code is the API; the README and the 0.1.0 CHANGELOG entry are not.** Checked
  2026-12-05, every example in the README fails against the code. The real API:
  `OperatorScope(id=, permissions=[...], description=)` with `has_permission()` and the
  `admin()` / `read_only()` constructors; `TrustSurface(default_trusted=False)` with
  `trust()` / `block()` / `revoke()` / `is_trusted()` / `get()`, each taking
  `(channel_id, peer_id)`; `PolicyBundle(name=, approval_rules=[...], scopes=)`;
  `AuditTrail.record(*, actor_id, action, resource, outcome, metadata=None)` and
  `query()` filtering on those fields, returning **most recent first** (the CHANGELOG
  says insertion order). Read the module before writing an example or a test from the
  docs.
- **`AuditTrail` stays append-only, and `TrustSurface` stays deny-by-default** (unknown
  peers untrusted unless `default_trusted=True`). Both are stated as contracts in
  `CONTRIBUTING.md`; a delete or update method on the trail, or flipping the default,
  is a breaking change, not a feature.
- "Append-only" is about the API, not retention: the trail is in-memory and keeps the
  last `max_in_memory` entries (default 100,000), dropping the oldest. Durable storage
  is the caller's `on_record` callback, whose exceptions are swallowed.
- Shared state is guarded with `threading.Lock` (`CONTRIBUTING.md`); keep that for any
  new mutable state.
- `llms.txt` still says "v0.1.0 — prepared, not yet published". It is published.

## Version

One place: `pyproject.toml` (`version =`). There is no `__version__` and no test that pins
it.

## Release

1. `CHANGELOG.md` `[Unreleased]` → `[X.Y.Z] - date`; bump `pyproject.toml`.
2. Run the suite. PR to `main` and merge it (`main` requires a PR).
3. Clear `dist/` (it holds the 0.1.0 build), then from a clean tree:
   `python -m build` → `python -m twine check dist/*`.
4. `python -m twine upload dist/nodus_governance-X.Y.Z*` (account-scoped token in
   `~/.pypirc`). **Never write a token into any file in any repo.**
5. Tag `vX.Y.Z` and create the GitHub release **only after** the upload succeeds. No tag
   or GitHub release exists for 0.1.0, although the CHANGELOG links to one.
6. `pip install nodus-governance==X.Y.Z` in a fresh venv to confirm. PyPI's JSON API and
   simple index lag for minutes after an upload; that is not a failed upload.

## Repo mechanics

- **Default branch is `main`**, and merging requires a PR. Branch, PR, the user merges.
- Commit with the `Co-Authored-By: Claude <model you are running> <noreply@anthropic.com>`
  trailer.
- A commit or PR body with `fix`/`close`/`resolve` before `#N` closes issue N on merge,
  even after "not". Only use them for issues the change resolves.
- `CHANGELOG.md` entries go in `[Unreleased]` in the same PR as the change.
- `Session Handoff Summary.md` at the root is gitignored: local notes on where work
  stopped, never committed.
- Write files containing backslashes with the editor tools, not shell heredocs.
