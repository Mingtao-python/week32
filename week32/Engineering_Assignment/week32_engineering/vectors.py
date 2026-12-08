from __future__ import annotations

import math
import random
import time
from typing import Iterable, Sequence


def euclidean(a: Sequence[float], b: Sequence[float]) -> float:
    if len(a) != len(b):
        raise ValueError("vectors must have equal dimensions")
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    if len(a) != len(b):
        raise ValueError("vectors must have equal dimensions")
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def exact_top_k(
    query: Sequence[float],
    vectors: Iterable[Sequence[float]],
    k: int = 5,
    measure: str = "cosine",
) -> tuple[list[tuple[int, float]], float]:
    if k < 1:
        raise ValueError("k must be positive")
    if measure not in {"cosine", "euclidean"}:
        raise ValueError("measure must be cosine or euclidean")
    start = time.perf_counter()
    rankings = []
    for index, vector in enumerate(vectors):
        if len(query) != len(vector):
            raise ValueError("vectors must have equal dimensions")
        score = cosine(query, vector) if measure == "cosine" else euclidean(query, vector)
        rankings.append((index, score))
    reverse = measure == "cosine"
    rankings.sort(key=lambda item: item[1], reverse=reverse)
    elapsed = time.perf_counter() - start
    return rankings[:k], elapsed


def deterministic_vectors(count: int = 50, dimensions: int = 8, seed: int = 32):
    rng = random.Random(seed)
    return [[rng.uniform(-1.0, 1.0) for _ in range(dimensions)] for _ in range(count)]
