from __future__ import annotations

import math
import time
from typing import Iterable

from .dataset import VectorRecord


def cosine(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    if len(a) != len(b):
        raise ValueError("vector dimensions differ")
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def filter_first(
    query: tuple[float, ...],
    records: Iterable[VectorRecord],
    tenant_id: int,
    k: int = 10,
):
    start = time.perf_counter()
    candidates = [
        (record.record_id, cosine(query, record.vector))
        for record in records
        if record.tenant_id == tenant_id
    ]
    candidates.sort(key=lambda item: item[1], reverse=True)
    elapsed = time.perf_counter() - start
    return candidates[:k], elapsed


def vector_first(
    query: tuple[float, ...],
    records: Iterable[VectorRecord],
    tenant_id: int,
    k: int = 10,
    oversampling: int = 1,
):
    start = time.perf_counter()
    global_candidates = [
        (record.record_id, cosine(query, record.vector), record.tenant_id)
        for record in records
    ]
    global_candidates.sort(key=lambda item: item[1], reverse=True)
    candidate_limit = k * oversampling
    filtered = [
        (record_id, score)
        for record_id, score, record_tenant in global_candidates[:candidate_limit]
        if record_tenant == tenant_id
    ]
    elapsed = time.perf_counter() - start
    return filtered[:k], elapsed
