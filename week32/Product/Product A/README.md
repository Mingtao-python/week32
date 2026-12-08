# Week 32 Product A - AI Database System

Product A is a local, synthetic AI database demonstrating persistent relational
metadata, exact vector similarity, tenant authorization, optional cache-aside
behavior, and backup/restore.

## User journeys

1. **Create persistent knowledge**
   - Action: create a tenant, user, and owned document.
   - Persisted state: tenant, owner, document metadata, content, and vector.
   - Restart: reopen the SQLite file and retrieve the same records.

2. **Find authorized knowledge**
   - Action: search a tenant's documents with metadata filtering and cosine top-k.
   - Persisted state: category and owner remain queryable after restart.
   - Negative behavior: a tenant cannot retrieve or search another tenant's data.

## Data decisions

- Relational SQLite stores users, tenants, documents, ownership, categories,
  integrity constraints, and stable IDs.
- A deterministic exact cosine search is implemented in Python over synthetic
  document vectors. Exact search is justified for this small dataset and avoids
  infrastructure complexity while producing reproducible ground truth.
- Redis is optional. It caches serialized lookup results only; SQLite remains
  the source of truth. The product falls back to memory and then to SQLite when
  Redis is unavailable.

## Setup

```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e .
```

Initialize a database:

```powershell
python migrate.py --database product.db
python migrate.py --database product.db --seed
python product_a_cli.py --database product.db list 1
python product_a_cli.py --database product.db search 1 --vector "[1,0,0]" --k 2
python product_a_cli.py --database product.db backup product-backup.db
python product_a_cli.py --database product.db restore product-backup.db
python product_a_cli.py demo
```

## Tests

```powershell
python -m pytest -q
```

The suite covers persistence across reopen, constraints, parameter binding,
cross-tenant retrieval, vector ordering, cache lifecycle, and backup/restore.

## Backup and forced restart

`backup()` performs a SQLite online backup to a destination file. `restore()`
copies that backup over the active database connection. A forced process restart
does not lose committed SQLite records. Cache entries, including Redis entries,
may be lost or stale and are not authoritative.
