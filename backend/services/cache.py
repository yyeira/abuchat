# -*- encoding:utf-8 -*-
"""SQLite cache for fund NAV and reports."""
import json
import os
import sqlite3
import time
from typing import Any, Optional

from config import CACHE_DIR, DB_PATH, CACHE_TTL_SECONDS


def _ensure_db():
    os.makedirs(CACHE_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS cache (
            cache_key TEXT PRIMARY KEY,
            payload TEXT NOT NULL,
            created_at REAL NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def get_cache(key: str, ttl: int = CACHE_TTL_SECONDS) -> Optional[Any]:
    _ensure_db()
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute(
        "SELECT payload, created_at FROM cache WHERE cache_key = ?", (key,)
    ).fetchone()
    conn.close()
    if not row:
        return None
    payload, created_at = row
    if time.time() - created_at > ttl:
        return None
    return json.loads(payload)


def set_cache(key: str, value: Any) -> None:
    _ensure_db()
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT OR REPLACE INTO cache (cache_key, payload, created_at) VALUES (?, ?, ?)",
        (key, json.dumps(value, ensure_ascii=False), time.time()),
    )
    conn.commit()
    conn.close()
