from __future__ import annotations

import random
from dataclasses import dataclass


@dataclass(frozen=True)
class VectorRecord:
    record_id: int
    tenant_id: int
    category: str
    vector: tuple[float, ...]


def generate_dataset(
    count: int = 2400,
    dimensions: int = 8,
    tenant_count: int = 8,
    seed: int = 761,
    category_count: int = 4,
) -> tuple[list[VectorRecord], list[tuple[float, ...]]]:
    rng = random.Random(seed)
    records = []
    for record_id in range(count):
        tenant_id = record_id % tenant_count
        vector = tuple(
            rng.uniform(-1.0, 1.0)
            for _ in range(dimensions)
        )
        category = f"category-{record_id % category_count}"
        records.append(VectorRecord(record_id, tenant_id, category, vector))

    queries = []
    for tenant_id in range(tenant_count):
        queries.append(tuple(rng.uniform(-1.0, 1.0) for _ in range(dimensions)))
    return records, queries
