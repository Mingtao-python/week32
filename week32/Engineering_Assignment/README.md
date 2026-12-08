# Week 32 Engineering Assignment

This repository contains an isolated local data-layer laboratory for SQL integrity,
transactions, Redis cache-aside behavior, exact vector similarity, and security
evidence. It uses synthetic data only.

## Prerequisites

- Python 3.10 or newer
- Optional local Redis on `localhost:6379`
- Optional local PostgreSQL instance

## Setup

```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e .
```

## Reproduction

```powershell
python reproduce.py
python -m pytest -q
python benchmark.py
```

## Project layout

- `week32_engineering/database.py`: parameterized SQLite CRUD and transactions
- `week32_engineering/cache.py`: cache-aside with Redis and memory fallback
- `week32_engineering/vectors.py`: exact cosine and Euclidean top-k
- `schema.sqlite.sql`: SQLite schema and constraints
- `schema.postgres.sql`: PostgreSQL schema for local parity testing
- `tests/test_engineering_lab.py`: automated tests
- `docs/engineering_report.md`: evidence and experiment report

## Safety

No public database or external service is required. All tenants, projects,
vectors, cache keys, and observations are synthetic. SQL values are passed with
bound parameters, and tenant reads include `tenant_id` filters.
