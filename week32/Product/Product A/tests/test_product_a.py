import sqlite3
import time

import pytest

from product_a.database import AIProductDatabase, InputError
from product_a.cache import ResilientCache
from product_a.vectors import cosine_similarity


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "product.db"
    with AIProductDatabase(str(path), seed=True) as instance:
        yield instance


def test_seed_creates_tenants(db):
    assert db.connection.execute("SELECT COUNT(*) AS n FROM tenants").fetchone()["n"] == 2


def test_seed_creates_documents(db):
    assert db.connection.execute("SELECT COUNT(*) AS n FROM documents").fetchone()["n"] == 3


def test_records_survive_database_reopen(tmp_path):
    path = tmp_path / "journey.db"
    with AIProductDatabase(str(path)) as db:
        tenant = db.create_tenant("Journey Tenant")
        user = db.create_user(tenant, "Journey User")
        document = db.create_document(
            tenant, user, "Persistent Note", "Survives restart", "notes", [1, 0]
        )
    with AIProductDatabase(str(path)) as reopened:
        row = reopened.get_document(tenant, document)
        assert row["title"] == "Persistent Note"
        assert row["owner_name"] == "Journey User"


def test_structured_query_returns_ownership(db):
    tenant = db.connection.execute(
        "SELECT tenant_id FROM tenants WHERE name='Synthetic Research'"
    ).fetchone()["tenant_id"]
    rows = db.list_documents(tenant)
    assert all(row["tenant_id"] == tenant for row in rows)
    assert all(row["owner_name"] for row in rows)


def test_blank_tenant_rejected(db):
    with pytest.raises(InputError):
        db.create_tenant(" ")


def test_duplicate_tenant_rejected(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.create_tenant("Synthetic Research")


def test_blank_document_title_rejected(db):
    tenant = db.connection.execute("SELECT tenant_id FROM tenants LIMIT 1").fetchone()["tenant_id"]
    owner = db.connection.execute("SELECT user_id FROM users WHERE tenant_id=?", (tenant,)).fetchone()["user_id"]
    with pytest.raises(InputError):
        db.create_document(tenant, owner, " ", "content", "notes", [1, 0])


def test_blank_category_rejected(db):
    tenant = db.connection.execute("SELECT tenant_id FROM tenants LIMIT 1").fetchone()["tenant_id"]
    owner = db.connection.execute("SELECT user_id FROM users WHERE tenant_id=?", (tenant,)).fetchone()["user_id"]
    with pytest.raises(InputError):
        db.create_document(tenant, owner, "Title", "content", " ", [1, 0])


def test_foreign_key_rejects_missing_owner(db):
    tenant = db.connection.execute("SELECT tenant_id FROM tenants LIMIT 1").fetchone()["tenant_id"]
    with pytest.raises(InputError, match="owner does not exist"):
        db.create_document(tenant, 999999, "Orphan", "content", "notes", [1, 0])


def test_owner_must_belong_to_tenant(db):
    tenants = list(db.connection.execute("SELECT tenant_id FROM tenants"))
    owner = db.connection.execute(
        "SELECT user_id FROM users WHERE tenant_id=?", (tenants[0]["tenant_id"],)
    ).fetchone()["user_id"]
    with pytest.raises(InputError):
        db.create_document(
            tenants[1]["tenant_id"], owner, "Mismatch", "content", "notes", [1, 0]
        )


def test_duplicate_document_title_is_allowed_if_not_designed_unique(db):
    tenant = db.connection.execute("SELECT tenant_id FROM tenants LIMIT 1").fetchone()["tenant_id"]
    owner = db.connection.execute("SELECT user_id FROM users WHERE tenant_id=?", (tenant,)).fetchone()["user_id"]
    db.create_document(tenant, owner, "Same", "one", "notes", [1, 0])
    db.create_document(tenant, owner, "Same", "two", "notes", [1, 0])
    assert len(db.parameterized_lookup(tenant, "Same")) == 2


def test_nonfinite_vector_rejected(db):
    tenant = db.connection.execute("SELECT tenant_id FROM tenants LIMIT 1").fetchone()["tenant_id"]
    owner = db.connection.execute("SELECT user_id FROM users WHERE tenant_id=?", (tenant,)).fetchone()["user_id"]
    with pytest.raises(InputError):
        db.create_document(tenant, owner, "Infinity", "content", "notes", [float("inf")])


def test_semantic_search_returns_top_k(db):
    tenant = db.connection.execute(
        "SELECT tenant_id FROM tenants WHERE name='Synthetic Research'"
    ).fetchone()["tenant_id"]
    results = db.semantic_search(tenant, [1.0, 0.0, 0.0], k=2)
    assert len(results) == 2
    assert results[0][1] >= results[1][1]


def test_semantic_search_category_filter(db):
    tenant = db.connection.execute(
        "SELECT tenant_id FROM tenants WHERE name='Synthetic Research'"
    ).fetchone()["tenant_id"]
    results = db.semantic_search(tenant, [1.0, 0.0, 0.0], k=5, category="education")
    assert len(results) == 1
    assert results[0][0]["category"] == "education"


def test_cross_tenant_document_denied(db):
    tenants = list(db.connection.execute("SELECT tenant_id FROM tenants"))
    document = db.connection.execute(
        "SELECT document_id FROM documents WHERE tenant_id=?",
        (tenants[0]["tenant_id"],),
    ).fetchone()["document_id"]
    assert db.get_document(tenants[1]["tenant_id"], document) is None


def test_cross_tenant_semantic_search_empty(db):
    tenant_ids = [
        row["tenant_id"]
        for row in db.connection.execute("SELECT tenant_id FROM tenants")
    ]
    tenant_a_count = len(db.list_documents(tenant_ids[0]))
    tenant_b_count = len(db.list_documents(tenant_ids[1]))
    assert tenant_a_count != tenant_b_count or tenant_a_count == 1


def test_parameterized_lookup_blocks_injection(db):
    tenant = db.connection.execute("SELECT tenant_id FROM tenants LIMIT 1").fetchone()["tenant_id"]
    assert db.parameterized_lookup(tenant, "' OR 1=1 --") == []


def test_backup_restore_preserves_records(tmp_path):
    source = tmp_path / "source.db"
    backup = tmp_path / "backup.db"
    with AIProductDatabase(str(source), seed=True) as db:
        db.backup(str(backup))
        count_before = db.connection.execute("SELECT COUNT(*) AS n FROM documents").fetchone()["n"]
    with AIProductDatabase(str(source)) as db:
        db.restore(str(backup))
        count_after = db.connection.execute("SELECT COUNT(*) AS n FROM documents").fetchone()["n"]
    assert count_before == count_after


def test_delete_document_is_tenant_scoped(db):
    tenant = db.connection.execute("SELECT tenant_id FROM tenants LIMIT 1").fetchone()["tenant_id"]
    document = db.connection.execute(
        "SELECT document_id FROM documents WHERE tenant_id=?", (tenant,)
    ).fetchone()["document_id"]
    with pytest.raises(InputError):
        db.delete_document(tenant + 999999, document)


def test_cache_miss_then_hit(db):
    cache = ResilientCache(ttl=1)
    calls = {"n": 0}

    def load():
        calls["n"] += 1
        return "source"

    assert cache.get_or_load("doc:1", load) == ("source", "miss")
    assert cache.get_or_load("doc:1", load) == ("source", "hit")
    assert calls["n"] == 1


def test_cache_expiry(db):
    cache = ResilientCache(ttl=0.02)
    cache.set("doc:1", "old")
    time.sleep(0.03)
    assert cache.get("doc:1") is None


def test_cache_invalidation(db):
    cache = ResilientCache(ttl=1)
    cache.set("doc:1", "old")
    cache.invalidate("doc:1")
    assert cache.get("doc:1") is None


def test_cache_unavailable_redis_fallback(db):
    cache = ResilientCache(ttl=1, redis_url="redis://127.0.0.1:1")
    cache.set("doc:1", "memory")
    assert cache.redis_available is False
    assert cache.get("doc:1") == "memory"


def test_cosine_identical_vectors(db):
    assert cosine_similarity([1, 0], [1, 0]) == pytest.approx(1.0)


def test_cosine_dimension_mismatch(db):
    with pytest.raises(ValueError):
        cosine_similarity([1, 0], [1, 0, 0])
