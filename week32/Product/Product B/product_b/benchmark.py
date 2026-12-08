from __future__ import annotations

import json
import platform
import statistics
import time
from pathlib import Path

from .dataset import generate_dataset
from .retrieval import filter_first, vector_first


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, round((len(ordered) - 1) * fraction)))
    return ordered[index]


def recall_at_k(actual: list[int], expected: list[int]) -> float:
    if not expected:
        return 0.0
    return len(set(actual) & set(expected)) / len(expected)


def benchmark(size: int, k: int = 10, trials: int = 20):
    records, queries = generate_dataset(count=size, seed=761)
    filter_times = []
    vector_times = []
    vector_times_oversampled = []
    recalls_vector = []
    recalls_oversampled = []
    tenant_ids = list(range(8))

    for trial in range(trials):
        tenant_id = tenant_ids[trial % len(tenant_ids)]
        query = queries[tenant_id]

        baseline, elapsed = filter_first(query, records, tenant_id, k)
        filter_times.append(elapsed)
        baseline_ids = [record_id for record_id, _ in baseline]

        candidate, elapsed = vector_first(
            query, records, tenant_id, k, oversampling=1
        )
        vector_times.append(elapsed)
        recalls_vector.append(
            recall_at_k([record_id for record_id, _ in candidate], baseline_ids)
        )

        oversampled, elapsed = vector_first(
            query, records, tenant_id, k, oversampling=3
        )
        vector_times_oversampled.append(elapsed)
        recalls_oversampled.append(
            recall_at_k(
                [record_id for record_id, _ in oversampled],
                baseline_ids,
            )
        )

    return {
        "size": size,
        "k": k,
        "trials": trials,
        "filter_first_median_ms": statistics.median(filter_times) * 1000,
        "filter_first_p95_ms": percentile([value * 1000 for value in filter_times], 0.95),
        "vector_first_median_ms": statistics.median(vector_times) * 1000,
        "vector_first_p95_ms": percentile([value * 1000 for value in vector_times], 0.95),
        "vector_first_3x_median_ms": statistics.median(vector_times_oversampled) * 1000,
        "vector_first_3x_p95_ms": percentile(
            [value * 1000 for value in vector_times_oversampled], 0.95
        ),
        "vector_first_recall_at_k": statistics.mean(recalls_vector),
        "vector_first_3x_recall_at_k": statistics.mean(recalls_oversampled),
    }


def main():
    results = [benchmark(1000), benchmark(5000)]
    report = {
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
        },
        "issue": {
            "url": "https://github.com/pgvector/pgvector/issues/761",
            "title": "Enhancement: multicolumn vector index design",
            "checked_at": "2026-12-08",
            "state": "Open",
        },
        "seed": 761,
        "dimensions": 8,
        "tenants": 8,
        "category_count": 4,
        "results": results,
    }
    output = Path(__file__).resolve().parents[1] / "benchmark_results.json"
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
