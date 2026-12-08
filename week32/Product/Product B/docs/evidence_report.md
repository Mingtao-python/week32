# Product B Evidence Report

## Issue summary

Product B is a teaching adaptation of pgvector
[Issue #761](https://github.com/pgvector/pgvector/issues/761), which proposes
multicolumn vector-index filtering. The issue was opened January 20, 2025 and
was observed Open on December 8, 2026. This repository makes no claim that a
solution was implemented or accepted upstream.

## Synthetic dataset

- Seed: 761
- Dimensions: 8
- Tenants: 8
- Categories: 4
- Sizes: 1,000 and 5,000 records
- Distribution: equal tenant membership and category modulo distribution
- Tenant membership is intentionally independent of vector position

## Results

| Records | Strategy | Median ms | P95 ms | Recall@10 |
|---:|---|---:|---:|---:|
| 1,000 | Exact filter-first | 0.529 | 0.896 | 1.000 |
| 1,000 | Global vector-first 1x | 3.949 | 6.442 | 0.095 |
| 1,000 | Global vector-first 3x | 4.123 | 6.648 | 0.455 |
| 5,000 | Exact filter-first | 3.232 | 4.299 | 1.000 |
| 5,000 | Global vector-first 1x | 24.634 | 29.614 | 0.125 |
| 5,000 | Global vector-first 3x | 24.640 | 29.250 | 0.410 |

## Failure case

The 1× global vector-first strategy can underfill authorized top-k results
because only 10 global nearest neighbors are considered. With equal tenant
distribution, only about one candidate is expected to belong to a tenant, so
the strategy measured only 9.5% Recall@10 at 1,000 records and 12.5% at 5,000.
The 3× strategy improved recall but still did not match exact filter-first
retrieval.

## Interpretation

The exact filter-first strategy is the safest correctness baseline for this
dataset and is independent of tenant selectivity. A 3× global candidate window
reduces, but does not eliminate, recall loss. These results support the issue's
central concern: filtering interacts with selectivity and candidate generation.

## Recommendation

For this synthetic low-correlation, low-selectivity case, use exact tenant
filter-first retrieval for correctness. Oversampling is a fallback when runtime
is more important than full recall, but it must be tuned with exact-ground-truth
validation. No production pgvector/EXPLAIN or index recommendation is made from
this local Python benchmark.

## Environment

- Windows 11
- Python 3.12.10
- 20 trials
- Fixed seed 761

Local timings include Python list sorting and cosine computation. They do not
generalize to PostgreSQL, SSD storage, network latency, or C-index behavior.
