import pytest

from product_b.dataset import generate_dataset
from product_b.retrieval import cosine, filter_first, vector_first
from product_b.benchmark import recall_at_k


def test_dataset_is_reproducible():
    first, first_queries = generate_dataset(count=100, seed=761)
    second, second_queries = generate_dataset(count=100, seed=761)
    assert first == second
    assert first_queries == second_queries


def test_dataset_has_expected_tenants():
    records, _ = generate_dataset(count=800, tenant_count=8, seed=761)
    counts = {tenant_id: sum(r.tenant_id == tenant_id for r in records) for tenant_id in range(8)}
    assert counts == {tenant_id: 100 for tenant_id in range(8)}


def test_dataset_has_categories():
    records, _ = generate_dataset(count=400, category_count=4, seed=761)
    assert {record.category for record in records} == {
        "category-0", "category-1", "category-2", "category-3"
    }


def test_cosine_identical_vectors():
    assert cosine((1.0, 0.0), (1.0, 0.0)) == pytest.approx(1.0)


def test_cosine_dimension_mismatch():
    records, queries = generate_dataset(count=40, seed=761)
    with pytest.raises(ValueError):
        cosine((1.0, 0.0), records[0].vector)


def test_filter_first_returns_tenant_only():
    records, queries = generate_dataset(count=400, seed=761)
    results, elapsed = filter_first(queries[3], records, tenant_id=3, k=10)
    assert len(results) == 10
    assert elapsed >= 0
    assert all(next(r for r in records if r.record_id == record_id).tenant_id == 3
               for record_id, _ in results)


def test_vector_first_returns_requested_count_or_fewer():
    records, queries = generate_dataset(count=400, seed=761)
    results, elapsed = vector_first(
        queries[3], records, tenant_id=3, k=10, oversampling=3
    )
    assert len(results) <= 10
    assert elapsed >= 0
    assert all(next(r for r in records if r.record_id == record_id).tenant_id == 3
               for record_id, _ in results)


def test_vector_first_can_underfill():
    records, queries = generate_dataset(count=800, seed=761)
    results, _ = vector_first(
        queries[7], records, tenant_id=7, k=10, oversampling=1
    )
    assert len(results) <= 10
    assert len(results) < 10


def test_filter_first_is_exact_baseline():
    records, queries = generate_dataset(count=200, seed=761)
    first, _ = filter_first(queries[2], records, tenant_id=2, k=5)
    scores = [score for _, score in first]
    assert scores == sorted(scores, reverse=True)


def test_recall_zero_for_no_overlap():
    assert recall_at_k([1, 2], [3, 4]) == 0.0


def test_recall_full_for_complete_overlap():
    assert recall_at_k([1, 2, 3], [1, 2, 3]) == 1.0


def test_recall_is_bounded():
    assert 0.0 <= recall_at_k([1], [1, 2]) <= 1.0


def test_vector_first_k_must_be_positive():
    records, queries = generate_dataset(count=40, seed=761)
    results, elapsed = vector_first(queries[0], records, tenant_id=0, k=0)
    assert results == []
