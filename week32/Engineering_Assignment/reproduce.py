import platform
import sqlite3
import time

from week32_engineering.database import SQLiteLab
from week32_engineering.cache import CacheAsideLab
from week32_engineering.vectors import deterministic_vectors, exact_top_k


def run():
    print("Week 32 data-layer laboratory")
    print("Python:", platform.python_version())
    print("SQLite:", sqlite3.sqlite_version)

    with SQLiteLab(":memory:", seed=True) as lab:
        transaction = lab.demonstrate_transaction()
        print("Transaction evidence:", transaction)

        cache = CacheAsideLab(ttl=0.05)
        source_calls = {"n": 0}

        def source():
            source_calls["n"] += 1
            return "database-value"

        print("Cache miss:", cache.get_or_load("item:1", source))
        print("Cache hit:", cache.get_or_load("item:1", source))
        time.sleep(0.06)
        print("Cache expired:", cache.get_or_load("item:1", source))

        vectors = deterministic_vectors(count=50, dimensions=8, seed=32)
        query = [0.5, -0.25, 0.75, 0.1, -0.4, 0.2, 0.6, -0.1]
        cosine_top, cosine_time = exact_top_k(query, vectors, k=5, measure="cosine")
        euclidean_top, euclidean_time = exact_top_k(
            query, vectors, k=5, measure="euclidean"
        )
        print("Cosine top-5:", cosine_top)
        print("Euclidean top-5:", euclidean_top)
        print(
            "Measured ranking time seconds:",
            {"cosine": cosine_time, "euclidean": euclidean_time},
        )
        print(
            "PostgreSQL:",
            "not run; set WEEK32_PG_DSN and implement local server setup",
        )


if __name__ == "__main__":
    run()
