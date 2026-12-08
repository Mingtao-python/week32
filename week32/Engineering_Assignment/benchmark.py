import platform
import sqlite3
import statistics
import time

from week32_engineering.database import SQLiteLab
from week32_engineering.vectors import deterministic_vectors, exact_top_k


def benchmark_sql(size: int, trials: int = 20):
    with SQLiteLab(":memory:", seed=True) as lab:
        project_id = lab.connection.execute(
            "SELECT project_id FROM projects LIMIT 1"
        ).fetchone()["project_id"]
        lab.connection.executemany(
            "INSERT INTO observations(project_id,metric,value,recorded_at)"
            " VALUES (?,?,?,?)",
            [
                (project_id, f"metric-{i % 10}", i / 10, f"synthetic-{i}")
                for i in range(size)
            ],
        )
        lab.connection.commit()
        timings = []
        for _ in range(trials):
            start = time.perf_counter()
            lab.connection.execute(
                "SELECT metric, AVG(value) FROM observations "
                "WHERE project_id=? GROUP BY metric ORDER BY metric",
                (project_id,),
            ).fetchall()
            timings.append((time.perf_counter() - start) * 1000)
        return statistics.median(timings)


def benchmark_vectors(count: int, trials: int = 20):
    vectors = deterministic_vectors(count=count, dimensions=8, seed=32)
    query = [0.5, -0.25, 0.75, 0.1, -0.4, 0.2, 0.6, -0.1]
    cosine_times = []
    euclidean_times = []
    for _ in range(trials):
        _, elapsed = exact_top_k(query, vectors, k=5, measure="cosine")
        cosine_times.append(elapsed * 1000)
        _, elapsed = exact_top_k(query, vectors, k=5, measure="euclidean")
        euclidean_times.append(elapsed * 1000)
    return statistics.median(cosine_times), statistics.median(euclidean_times)


if __name__ == "__main__":
    print("Environment:")
    print("  Python:", platform.python_version())
    print("  SQLite:", sqlite3.sqlite_version)
    print("  OS:", platform.platform())
    for size in (100, 1000):
        print(f"SQL {size} rows median ms:", benchmark_sql(size))
    for count in (50, 500):
        cosine_ms, euclidean_ms = benchmark_vectors(count)
        print(
            f"Vectors {count} median ms:",
            {"cosine": cosine_ms, "euclidean": euclidean_ms},
        )
