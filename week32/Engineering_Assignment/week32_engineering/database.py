from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parents[1]


class SQLiteLab:
    def __init__(self, database: str = ":memory:", seed: bool = False):
        self.connection = sqlite3.connect(database)
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.row_factory = sqlite3.Row
        self.initialize_schema()
        if seed:
            self.seed()

    def initialize_schema(self) -> None:
        sql = (ROOT / "schema.sqlite.sql").read_text(encoding="utf-8")
        self.connection.executescript(sql)

    def close(self) -> None:
        self.connection.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()

    def seed(self) -> None:
        tenants = [("Northwind Synthetic",), ("Aster Synthetic",)]
        self.connection.executemany(
            "INSERT OR IGNORE INTO tenants(name) VALUES (?)", tenants
        )
        north = self.connection.execute(
            "SELECT tenant_id FROM tenants WHERE name=?", (tenants[0][0],)
        ).fetchone()
        aster = self.connection.execute(
            "SELECT tenant_id FROM tenants WHERE name=?", (tenants[1][0],)
        ).fetchone()
        projects = [
            (north["tenant_id"], "Latency Study", "active"),
            (north["tenant_id"], "Cache Trial", "paused"),
            (aster["tenant_id"], "Vector Trial", "active"),
        ]
        self.connection.executemany(
            "INSERT OR IGNORE INTO projects(tenant_id,name,status) VALUES (?,?,?)",
            projects,
        )
        self.connection.commit()

    def create_tenant(self, name: str) -> int:
        if not name or not name.strip():
            raise ValueError("tenant name must not be blank")
        cursor = self.connection.execute(
            "INSERT INTO tenants(name) VALUES (?)", (name.strip(),)
        )
        self.connection.commit()
        return int(cursor.lastrowid)

    def create_project(self, tenant_id: int, name: str, status: str = "active") -> int:
        cursor = self.connection.execute(
            "INSERT INTO projects(tenant_id,name,status) VALUES (?,?,?)",
            (tenant_id, name, status),
        )
        self.connection.commit()
        return int(cursor.lastrowid)

    def read_project(self, project_id: int, tenant_id: int | None = None):
        if tenant_id is None:
            return self.connection.execute(
                "SELECT * FROM projects WHERE project_id=?", (project_id,)
            ).fetchone()
        return self.connection.execute(
            "SELECT * FROM projects WHERE project_id=? AND tenant_id=?",
            (project_id, tenant_id),
        ).fetchone()

    def update_project_status(self, project_id: int, status: str) -> int:
        cursor = self.connection.execute(
            "UPDATE projects SET status=? WHERE project_id=?", (status, project_id)
        )
        self.connection.commit()
        return cursor.rowcount

    def list_projects(self, tenant_id: int) -> list[sqlite3.Row]:
        return list(
            self.connection.execute(
                "SELECT * FROM projects WHERE tenant_id=? ORDER BY project_id",
                (tenant_id,),
            )
        )

    def create_observation(
        self, project_id: int, metric: str, value: float, recorded_at: str
    ) -> int:
        cursor = self.connection.execute(
            "INSERT INTO observations(project_id,metric,value,recorded_at) "
            "VALUES (?,?,?,?)",
            (project_id, metric, value, recorded_at),
        )
        self.connection.commit()
        return int(cursor.lastrowid)

    def demonstrate_transaction(self) -> dict:
        before = self.connection.execute(
            "SELECT COUNT(*) AS n FROM observations"
        ).fetchone()["n"]
        project_id = self.connection.execute(
            "SELECT project_id FROM projects LIMIT 1"
        ).fetchone()[0]
        self.connection.execute("BEGIN")
        try:
            self.connection.execute(
                "INSERT INTO observations(project_id,metric,value,recorded_at)"
                " VALUES (?,?,?,?)",
                (project_id, "committed-step", 1.0, "2026-01-01T00:00:00Z"),
            )
            self.connection.execute(
                "INSERT INTO observations(project_id,metric,value,recorded_at)"
                " VALUES (?,?,?,?)",
                (project_id, "failed-step", -1.0, "2026-01-01T00:00:01Z"),
            )
        except sqlite3.IntegrityError:
            self.connection.rollback()
        after_rollback = self.connection.execute(
            "SELECT COUNT(*) AS n FROM observations"
        ).fetchone()["n"]

        self.connection.execute("BEGIN")
        self.connection.execute(
            "INSERT INTO observations(project_id,metric,value,recorded_at)"
            " VALUES (?,?,?,?)",
            (project_id, "committed-step", 2.0, "2026-01-01T00:00:02Z"),
        )
        self.connection.commit()
        after_commit = self.connection.execute(
            "SELECT COUNT(*) AS n FROM observations"
        ).fetchone()["n"]
        return {
            "before": before,
            "after_rollback": after_rollback,
            "after_commit": after_commit,
        }

    def parameter_binding_injection_check(self, untrusted: str) -> list[sqlite3.Row]:
        return list(
            self.connection.execute(
                "SELECT * FROM tenants WHERE name=?",
                (untrusted,),
            )
        )
