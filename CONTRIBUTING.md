# Contributing to nodus-governance

## Setup

```bash
git clone https://github.com/Masterplanner25/nodus-governance.git
cd nodus-governance
pip install -e ".[dev]" ruff==0.17.6
```

## Running tests and lint

```bash
pytest tests/ -q
ruff check .
```

## Code style

- Python 3.11+
- No required external dependencies (stdlib only)
- Type hints on all public functions (the package ships `py.typed`)
- Thread-safe: use `threading.Lock` for all shared state

## Contracts

Each of these is pinned by a test. Changing one is a breaking change, not a feature.

- **`AuditTrail` is append-only** — do not add delete or update operations.
- **`AuditEntry` is immutable** — a frozen dataclass whose `metadata` is a deep
  read-only copy taken at creation. Do not add a way to edit a recorded entry.
- **`TrustSurface` is deny-by-default** — an explicit `trust()` is required, unless
  `default_trusted=True`.
- **Permissions are per operator** — `ScopeBundle.has_permission(operator_id, ...)`
  and `PolicyBundle.can_manage(operator_id)` count only scopes that list the operator
  in `members`, and fail closed (an unknown operator, an empty id, or a scope with no
  members gets False). Do not reintroduce an answer for the bundle as a whole.

## Documentation

The README's examples are run, and their output is pasted verbatim. Run any block you
change.

## Submitting changes

`main` is protected. Every change goes through a pull request, including the
maintainer's.

1. Fork the repo, or create a branch from `main`.
2. Add tests for any new behaviour, and run a new negative test against the unfixed
   code to see it fail.
3. Add an entry under `## [Unreleased]` in `CHANGELOG.md`, in the same PR.
4. Open a pull request saying what changes and why.
5. CI (`.github/workflows/ci.yml`) runs the `test` job. It runs ruff and pytest on
   Python 3.11 and pytest on 3.12 and 3.13. It then builds the wheel and sdist, checks
   them with `twine check`, and imports the installed wheel. The PR can merge only when
   `test` passes and the branch is up to date with `main`. Use "Update branch" on the
   PR if it falls behind.
