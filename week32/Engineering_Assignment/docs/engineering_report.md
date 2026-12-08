# Engineering Report

## Environment

- Python 3.12.10
- SQLite 3.49.1
- Windows local environment
- Dependency versions are pinned by `requirements.txt` and `pyproject.toml`

## Data design

The synthetic schema uses `tenants`, `projects`, and `observations`. Projects
belong to one tenant, observations belong to one project, and foreign keys,
uniqueness, NOT NULL, status checks, and non-negative observation values are
enforced. SQLite foreign-key enforcement is enabled with `PRAGMA foreign_keys`.

## Query and transaction evidence

The reproducible run shows an intended failed multi-step transaction:

- Before: 0 observations
- After rollback: 0 observations
- After commit: 1 observation

The failed second insert uses a negative value rejected by the observation
CHECK constraint. The first insert in the same transaction is therefore rolled
back. A subsequent valid insert is committed.

Parameterized CRUD uses `?` placeholders. The injection-like input
`' OR 1=1 --` produces no tenant result, while a literal tenant name produces
the expected row.

## PostgreSQL and Redis status

`schema.postgres.sql` provides equivalent PostgreSQL definitions. PostgreSQL
has not been executed in this environment; that remains an explicit blocker,
not a substitute for required evidence. Run it locally with `psql` and a
non-production synthetic database to complete final acceptance.

Redis was unavailable, and the cache test demonstrated memory fallback. The
source database remained authoritative. Cache miss, hit, expiry, delete,
unavailable-service fallback, and stale-value behavior are covered by tests.

## Vector experiment

The deterministic generator uses seed 32 and eight dimensions. Cosine similarity
ranks by descending dot-product-over-norms; Euclidean ranks by ascending distance.
The 50-vector reproducible run produced different rankings for the fixed query,
demonstrating that measure choice changes nearest-neighbor behavior.

## Security findings

No SQL is assembled from untrusted values. The cross-tenant test requested a
project belonging to tenant A while supplying tenant B and received no row.
This is application-level isolation; production deployments must also enforce
database or row-level authorization at the access boundary.

## Performance and limitations

Timings are local median measurements and must not be generalized to production.
Small SQLite timings include in-memory database effects and no network or
storage costs. Repeat trials and larger synthetic sizes are required before
making deployment decisions.

Measured on Windows 11, Python 3.12.10, and SQLite 3.49.1:

- SQL aggregate query: 100 rows = 0.0407 ms median; 1000 rows = 0.3510 ms median
- Exact vector top-k, 50 vectors: cosine = 0.1740 ms median; Euclidean = 0.1110 ms median
- Exact vector top-k, 500 vectors: cosine = 1.7746 ms median; Euclidean = 1.1420 ms median

## Test summary

The suite contains 24 meaningful automated tests:

- schema, constraint, foreign-key, and uniqueness cases
- parameter binding and tenant isolation cases
- commit and rollback transaction cases
- cache miss, hit, expiry, stale, delete, and unavailable Redis cases
- cosine, Euclidean, mismatch, ordering, and edge cases

The suite passes with `24 passed`.
