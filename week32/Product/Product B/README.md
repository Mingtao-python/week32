# Week 32 Product B - Filtered Vector Retrieval Benchmark

This repository adapts pgvector Issue #761 into a reproducible evidence
package. It does not implement or claim to implement a new PostgreSQL index.

## Original issue

- [pgvector/pgvector Issue #761](https://github.com/pgvector/pgvector/issues/761)
- Title: `Enhancement: multicolumn vector index design`
- Opened: January 20, 2025
- Checked: December 8, 2026
- Recorded state: Open

The issue asks whether pgvector could support filtering metadata conditions
inside vector-index search, such as `WHERE column1=value1 AND column2<value2`.
The issue discussion identifies selectivity and tenant/vector correlation as
important factors for recall and runtime.

## Benchmark design

The synthetic generator uses seed `761`, 8 tenants, 8 vector dimensions, and
four categories. Tenant membership is independent of vector position to create
a low-selectivity post-filtering case.

Three candidates are compared:

1. **Exact filter-first baseline**: filter by tenant, then score all authorized
   records, producing the exact top-k ground truth.
2. **Global vector-first 1×**: search the global top-k, then retain authorized
   tenant records.
3. **Global vector-first 3×**: search 3k global candidates, then retain and
   rank authorized tenant records.

Metrics are Recall@k against the exact baseline, median runtime, and p95
runtime over 20 trials.

## Run

```powershell
python -m pip install -r requirements.txt
python -m pip install -e .
python -m pytest -q
python -m product_b.benchmark
```

The benchmark writes [benchmark_results.json](benchmark_results.json).

## Reproducibility and limitations

The benchmark uses a fixed Python random seed and fixed record/query count.
Runtime is measured on a local Windows environment and is not a PostgreSQL or
pgvector benchmark. No HNSW/IVFFlat index or PostgreSQL instance is claimed.
The 1× and 3× strategies model underfilled post-filter candidates; real
database behavior may differ with indexes, selectivity, correlation, workload,
hardware, and relaxed filtering options.
