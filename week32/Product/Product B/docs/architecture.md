# Product B Architecture

- `product_b/dataset.py`: deterministic synthetic record and query generator
- `product_b/retrieval.py`: cosine exact baseline and global-postfilter candidates
- `product_b/benchmark.py`: runtime and Recall@k measurement
- `tests/test_product_b.py`: reproducibility and strategy tests
- `benchmark_results.json`: machine-readable measured output

No PostgreSQL database, pgvector extension, credentials, or external service is
used. This is a strategy benchmark, not an upstream index implementation.
