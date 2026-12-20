from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from app.services.geography import from_decimal


class SQLiteRepository:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS items (
                    pk TEXT NOT NULL,
                    sk TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    expires_at INTEGER,
                    PRIMARY KEY (pk, sk)
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_items_pk_sk ON items (pk, sk)")

    def get_item(self, pk: str, sk: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload FROM items WHERE pk = ? AND sk = ?",
                (pk, sk),
            ).fetchone()
        if not row:
            return None
        return json.loads(row["payload"])

    def put_item(self, item: dict[str, Any], *, overwrite: bool = True) -> None:
        payload = json.dumps(item, default=str)
        expires = item.get("expires_at")
        with self._connect() as conn:
            if overwrite:
                conn.execute(
                    """
                    INSERT INTO items (pk, sk, payload, expires_at)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(pk, sk) DO UPDATE SET payload = excluded.payload, expires_at = excluded.expires_at
                    """,
                    (item["PK"], item["SK"], payload, expires),
                )
            else:
                conn.execute(
                    "INSERT OR IGNORE INTO items (pk, sk, payload, expires_at) VALUES (?, ?, ?, ?)",
                    (item["PK"], item["SK"], payload, expires),
                )

    def put_if_newer(self, item: dict[str, Any], timestamp_field: str = "measurement_timestamp") -> bool:
        existing = self.get_item(item["PK"], item["SK"])
        incoming = str(item.get(timestamp_field) or "")
        if existing:
            current = str(existing.get(timestamp_field) or "")
            if current and incoming and incoming < current:
                return False
        self.put_item(item)
        return True

    def query(
        self,
        pk: str,
        *,
        sk_prefix: str | None = None,
        sk_from: str | None = None,
        sk_to: str | None = None,
        limit: int = 500,
        reverse: bool = False,
    ) -> list[dict[str, Any]]:
        sql = "SELECT payload FROM items WHERE pk = ?"
        params: list[Any] = [pk]
        if sk_prefix:
            sql += " AND sk LIKE ?"
            params.append(f"{sk_prefix}%")
        if sk_from:
            sql += " AND sk >= ?"
            params.append(sk_from)
        if sk_to:
            sql += " AND sk <= ?"
            params.append(sk_to)
        sql += " ORDER BY sk DESC LIMIT ?" if reverse else " ORDER BY sk ASC LIMIT ?"
        params.append(max(1, min(limit, 8000)))
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [json.loads(row["payload"]) for row in rows]

    def batch_put(self, items: list[dict[str, Any]]) -> None:
        with self._connect() as conn:
            for item in items:
                conn.execute(
                    """
                    INSERT INTO items (pk, sk, payload, expires_at)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(pk, sk) DO UPDATE SET payload = excluded.payload, expires_at = excluded.expires_at
                    """,
                    (item["PK"], item["SK"], json.dumps(item, default=str), item.get("expires_at")),
                )

    def delete_item(self, pk: str, sk: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM items WHERE pk = ? AND sk = ?", (pk, sk))


def serialize_item(item: dict[str, Any]) -> dict[str, Any]:
    return from_decimal(item)  # type: ignore[return-value]
