# Contributing to nodus-governance

## Setup

```bash
git clone https://github.com/Masterplanner25/nodus-governance.git
cd nodus-governance
pip install -e ".[dev]"
```

## Running tests

```bash
pytest tests/ -q
```

## Code style

- Python 3.11+
- No required external dependencies (stdlib only)
- `AuditTrail` is append-only — do not add delete or update operations
- `AuditEntry` is immutable — a frozen dataclass whose `metadata` is a deep
  read-only copy; do not add a way to edit a recorded entry
- `TrustSurface` is deny-by-default — an explicit `trust()` is required (unless `default_trusted=True`)
- Thread-safe: use `threading.Lock` for all shared state

## Submitting changes

1. Fork the repo and create a branch from `main`
2. Add tests for any new behaviour
3. Ensure `pytest tests/ -q` passes
4. Open a pull request with a description of what changes and why
