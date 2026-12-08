# Product A Architecture

## Components

- `schema.sql`: tenants, users, documents, document vectors, and indexes
- `product_a/database.py`: SQLite persistence and parameterized operations
- `product_a/vectors.py`: exact cosine similarity
- `product_a/cache.py`: Redis cache-aside with memory fallback
- `migrate.py`: create schema and optionally seed synthetic data
- `product_a_cli.py`: demonstration and recovery commands

## Integrity

Foreign keys enforce tenant and owner relationships. NOT NULL and CHECK
constraints reject blank names/categories and invalid tenant fields. Duplicate
tenant names and malformed owners are rejected. SQL values are always bound with
placeholders.

## Security

Every document and semantic lookup includes `tenant_id`. Cross-tenant document
reads return no row, and semantic search only sees vectors belonging to that
tenant. Database authorization must be extended at a real network boundary.

## Retrieval

The exact cosine implementation computes every candidate in a tenant/category
scope and sorts descending. It is suitable for a synthetic small dataset and
provides reproducible ground truth. It would require an approximate index or
specialized vector database for substantially larger workloads.

## Resilience

SQLite is the source of truth. Redis cache results may expire or be invalidated.
If Redis is unavailable, the product uses memory and continues to return
database-backed values. The cache must never be treated as a backup.

## Limitations

This is a local demonstration, not a public API or multi-process authorization
system. It uses synthetic data only. Redis is optional and no credentials are
required.
