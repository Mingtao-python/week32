import sqlite3
import time

import pytest

from week32_engineering.database import SQLiteLab
from week32_engineering.cache import CacheAsideLab
from week32_engineering.vectors import cosine, euclidean, exact_top_k


@pytest.fixture
def lab():
    with SQLiteLab(":memory:", seed=True) as instance:
        yield instance


def test_tenant_name_must_be_nonblank(lab):
    with pytest.raises(ValueError):
        lab.create_tenant(" ")


def test_duplicate_tenant_name_rejected(lab):
    with pytest.raises(sqlite3.IntegrityError):
        lab.create_tenant("Northwind Synthetic")


def test_project_name_must_be_nonblank(lab):
    tenant_id = lab.connection.execute(
        "SELECT tenant_id FROM tenants LIMIT 1"
    ).fetchone()["tenant_id"]
    with pytest.raises(sqlite3.IntegrityError):
        lab.create_project(tenant_id, " ")


def test_project_status_check_rejected(lab):
    tenant_id = lab.connection.execute(
        "SELECT tenant_id FROM tenants LIMIT 1"
    ).fetchone()["tenant_id"]
    with pytest.raises(sqlite3.IntegrityError):
        lab.create_project(tenant_id, "Invalid Status", "deleted")


def test_foreign_key_rejects_missing_tenant(lab):
    with pytest.raises(sqlite3.IntegrityError):
        lab.create_project(999999, "Orphan")


def test_negative_observation_rejected(lab):
    project_id = lab.connection.execute(
        "SELECT project_id FROM projects LIMIT 1"
    ).fetchone()["project_id"]
    with pytest.raises(sqlite3.IntegrityError):
        lab.create_observation(project_id, "latency", -1, "2026-01-01")


def test_unique_project_name_per_tenant(lab):
    tenant_id = lab.connection.execute(
        "SELECT tenant_id FROM tenants LIMIT 1"
    ).fetchone()["tenant_id"]
    lab.create_project(tenant_id, "Unique Name")
    with pytest.raises(sqlite3.IntegrityError):
        lab.create_project(tenant_id, "Unique Name")


def test_parameter_binding_returns_no_unrelated_tenant(lab):
    result = lab.parameter_binding_injection_check(
        "' OR 1=1 --"
    )
    assert result == []


def test_literal_tenant_name_can_be_bound_safely(lab):
    result = lab.parameter_binding_injection_check("Northwind Synthetic")
    assert len(result) == 1


def test_transaction_rolls_back_failed_step(lab):
    evidence = lab.demonstrate_transaction()
    assert evidence["before"] == evidence["after_rollback"]


def test_transaction_commit_changes_state(lab):
    evidence = lab.demonstrate_transaction()
    assert evidence["after_commit"] == evidence["after_rollback"] + 1


def test_cache_miss_then_hit(lab):
    cache = CacheAsideLab(ttl=1)
    calls = {"n": 0}

    def load():
        calls["n"] += 1
        return "source"

    assert cache.get_or_load("k", load) == ("source", "miss")
    assert cache.get_or_load("k", load) == ("source", "hit")
    assert calls["n"] == 1


def test_cache_expiry(lab):
    cache = CacheAsideLab(ttl=0.02)
    cache.set("k", "old")
    time.sleep(0.03)
    assert cache.get("k") is None


def test_stale_cache_is_visible_until_expired(lab):
    cache = CacheAsideLab(ttl=1)
    cache.set("k", "old")
    assert cache.get("k") == "old"
    cache.set("k", "new")
    assert cache.get("k") == "new"


def test_cache_delete(lab):
    cache = CacheAsideLab(ttl=1)
    cache.set("k", "value")
    cache.delete("k")
    assert cache.get("k") is None


def test_unavailable_redis_falls_back_to_memory(lab):
    cache = CacheAsideLab(ttl=1, redis_url="redis://127.0.0.1:1")
    cache.set("k", "fallback")
    assert cache.redis_available is False
    assert cache.get("k") == "fallback"


def test_tenant_list_isolated(lab):
    tenant_ids = [
        row["tenant_id"]
        for row in lab.connection.execute(
            "SELECT tenant_id FROM tenants ORDER BY tenant_id"
        )
    ]
    lists = [lab.list_projects(tenant_id) for tenant_id in tenant_ids]
    assert all(
        row["tenant_id"] == tenant_ids[i]
        for i, rows in enumerate(lists)
        for row in rows
    )


def test_cross_tenant_read_is_rejected(lab):
    tenants = list(
        lab.connection.execute("SELECT tenant_id FROM tenants ORDER BY tenant_id")
    )
    project = lab.connection.execute(
        "SELECT project_id FROM projects WHERE tenant_id=?",
        (tenants[0]["tenant_id"],),
    ).fetchone()
    result = lab.read_project(project["project_id"], tenants[1]["tenant_id"])
    assert result is None


def test_cosine_similarity_identical_vectors(lab):
    assert cosine([1, 0], [1, 0]) == pytest.approx(1.0)


def test_cosine_zero_vector_is_safe(lab):
    assert cosine([0, 0], [1, 1]) == 0.0


def test_euclidean_distance_equal_vectors(lab):
    assert euclidean([1, 2], [1, 2]) == 0.0


def test_dimension_mismatch_rejected(lab):
    with pytest.raises(ValueError):
        exact_top_k([1, 2], [[1, 2, 3]])


def test_top_k_cosine_returns_requested_count(lab):
    vectors = [[1, 0], [0, 1], [1, 1]]
    rankings, elapsed = exact_top_k([1, 0], vectors, k=2, measure="cosine")
    assert len(rankings) == 2
    assert elapsed >= 0


def test_top_k_euclidean_orders_nearest_first(lab):
    vectors = [[0, 0], [1, 0], [3, 0]]
    rankings, elapsed = exact_top_k([0, 0], vectors, k=2, measure="euclidean")
    assert [index for index, _ in rankings] == [0, 1]
    assert elapsed >= 0
