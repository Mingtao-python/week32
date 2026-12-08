from __future__ import annotations

import json
import math
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from .vectors import cosine_similarity


ROOT = Path(__file__).resolve().parents[1]


class InputError(ValueError):
    pass


class NotAuthorizedError(PermissionError):
    pass


class AIProductDatabase:
    def __init__(self, database: str = ":memory:", seed: bool = False):
        self.database = database
        self.connection = sqlite3.connect(database)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.executescript((ROOT / "schema.sql").read_text(encoding="utf-8"))
        if seed:
            self.seed()

    def close(self) -> None:
        self.connection.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()

    @staticmethod
    def now() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="seconds")

    def seed(self) -> None:
        tenant_id = self.create_tenant("Synthetic Research")
        alice_id = self.create_user(tenant_id, "Alice Synthetic")
        bob_id = self.create_user(tenant_id, "Bob Synthetic")
        self.create_document(
            tenant_id, alice_id, "Vector Basics",
            "Cosine similarity compares vector direction.",
            "education", [1.0, 0.0, 0.2],
        )
        self.create_document(
            tenant_id, bob_id, "Database Backup",
            "A restore should preserve owners and metadata.",
            "operations", [0.1, 1.0, 0.2],
        )
        second_tenant = self.create_tenant("Synthetic Finance")
        charlie_id = self.create_user(second_tenant, "Charlie Synthetic")
        self.create_document(
            second_tenant, charlie_id, "Private Report",
            "Quarterly synthetic financial summary.",
            "finance", [0.0, 0.2, 1.0],
        )

    def create_tenant(self, name: str) -> int:
        if not name or not name.strip():
            raise InputError("tenant name is required")
        cursor = self.connection.execute(
            "INSERT INTO tenants(name,created_at) VALUES (?,?)",
            (name.strip(), self.now()),
        )
        self.connection.commit()
        return int(cursor.lastrowid)

    def create_user(self, tenant_id: int, name: str) -> int:
        if not name or not name.strip():
            raise InputError("user name is required")
        cursor = self.connection.execute(
            "INSERT INTO users(tenant_id,name,created_at) VALUES (?,?,?)",
            (tenant_id, name.strip(), self.now()),
        )
        self.connection.commit()
        return int(cursor.lastrowid)

    def create_document(
        self,
        tenant_id: int,
        owner_id: int,
        title: str,
        content: str,
        category: str,
        vector: Iterable[float],
    ) -> int:
        if not title or not title.strip():
            raise InputError("title is required")
        if not content or not content.strip():
            raise InputError("content is required")
        if not category or not category.strip():
            raise InputError("category is required")
        owner = self.connection.execute(
            "SELECT tenant_id FROM users WHERE user_id=?", (owner_id,)
        ).fetchone()
        if owner is None:
            raise InputError("owner does not exist")
        if owner["tenant_id"] != tenant_id:
            raise InputError("owner must belong to the tenant")
        values = [float(value) for value in vector]
        if not values or not all(math.isfinite(value) for value in values):
            raise InputError("vector must contain finite numeric values")
        cursor = self.connection.execute(
            "INSERT INTO documents"
            "(tenant_id,owner_id,title,content,category,created_at)"
            " VALUES (?,?,?,?,?,?)",
            (tenant_id, owner_id, title.strip(), content.strip(),
             category.strip(), self.now()),
        )
        document_id = int(cursor.lastrowid)
        self.connection.execute(
            "INSERT INTO document_vectors(document_id,dimensions,vector_json)"
            " VALUES (?,?,?)",
            (document_id, len(values), json.dumps(values)),
        )
        self.connection.commit()
        return document_id

    def get_document(self, tenant_id: int, document_id: int):
        return self.connection.execute(
            "SELECT d.*, u.name AS owner_name "
            "FROM documents d JOIN users u ON u.user_id=d.owner_id "
            "WHERE d.document_id=? AND d.tenant_id=?",
            (document_id, tenant_id),
        ).fetchone()

    def list_documents(self, tenant_id: int, category: str | None = None):
        if category:
            return list(
                self.connection.execute(
                    "SELECT d.*, u.name AS owner_name "
                    "FROM documents d JOIN users u ON u.user_id=d.owner_id "
                    "WHERE d.tenant_id=? AND d.category=? "
                    "ORDER BY d.document_id",
                    (tenant_id, category),
                )
            )
        return list(
            self.connection.execute(
                "SELECT d.*, u.name AS owner_name "
                "FROM documents d JOIN users u ON u.user_id=d.owner_id "
                "WHERE d.tenant_id=? ORDER BY d.document_id",
                (tenant_id,),
            )
        )

    def semantic_search(
        self, tenant_id: int, query_vector: Iterable[float], k: int = 5,
        category: str | None = None
    ):
        if k < 1:
            raise InputError("k must be positive")
        query = [float(value) for value in query_vector]
        if not query:
            raise InputError("query vector is required")
        sql = (
            "SELECT d.document_id,d.title,d.content,d.category,d.owner_id,"
            "v.dimensions,v.vector_json "
            "FROM documents d JOIN document_vectors v ON v.document_id=d.document_id "
            "WHERE d.tenant_id=?"
        )
        params: list[object] = [tenant_id]
        if category:
            sql += " AND d.category=?"
            params.append(category)
        rows = self.connection.execute(sql, params).fetchall()
        rankings = []
        for row in rows:
            vector = json.loads(row["vector_json"])
            if len(query) != len(vector):
                continue
            score = cosine_similarity(query, vector)
            rankings.append((row, score))
        rankings.sort(key=lambda item: item[1], reverse=True)
        return [(dict(row), score) for row, score in rankings[:k]]

    def delete_document(self, tenant_id: int, document_id: int) -> None:
        cursor = self.connection.execute(
            "DELETE FROM documents WHERE document_id=? AND tenant_id=?",
            (document_id, tenant_id),
        )
        self.connection.commit()
        if cursor.rowcount == 0:
            raise InputError("document not found in tenant")

    def parameterized_lookup(self, tenant_id: int, title: str):
        return list(
            self.connection.execute(
                "SELECT * FROM documents WHERE tenant_id=? AND title=?",
                (tenant_id, title),
            )
        )

    def backup(self, destination: str) -> None:
        with sqlite3.connect(destination) as target:
            self.connection.backup(target)

    def restore(self, source: str) -> None:
        with sqlite3.connect(source) as source_connection:
            source_connection.backup(self.connection)
