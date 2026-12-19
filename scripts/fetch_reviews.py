"""Fetch recent public Groww Google Play reviews into a local SQLite database.

This script is intended to run on the user's Windows computer. It stores only
public review fields and deduplicates records using the Play Store review ID.
"""
from __future__ import annotations

import argparse
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from google_play_scraper import Sort, reviews

APP_ID = "com.nextbillion.groww"
DB_PATH = Path("data/groww_reviews.sqlite3")


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            review_id TEXT PRIMARY KEY,
            review_date TEXT,
            rating INTEGER,
            author TEXT,
            content TEXT,
            fetched_at TEXT NOT NULL
        )
    """)
    conn.commit()


def fetch_latest(count: int):
    collected = []
    token = None
    while len(collected) < count:
        batch, token = reviews(
            APP_ID,
            lang="en",
            country="in",
            sort=Sort.NEWEST,
            count=min(200, count - len(collected)),
            continuation_token=token,
        )
        if not batch:
            break
        collected.extend(batch)
        if token is None:
            break
    return collected


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=200, help="Maximum reviews to fetch per run")
    parser.add_argument("--db", default=str(DB_PATH), help="SQLite database path")
    args = parser.parse_args()

    db_path = Path(args.db)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    fetched_at = datetime.now(timezone.utc).isoformat()

    rows = fetch_latest(max(1, args.count))
    inserted = 0
    with sqlite3.connect(db_path) as conn:
        init_db(conn)
        for item in rows:
            review_id = str(item.get("reviewId") or "")
            if not review_id:
                continue
            review_date = item.get("at")
            if review_date:
                review_date = review_date.astimezone(timezone.utc).isoformat()
            cur = conn.execute(
                """INSERT OR IGNORE INTO reviews
                   (review_id, review_date, rating, author, content, fetched_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    review_id,
                    review_date,
                    item.get("score"),
                    item.get("userName"),
                    item.get("content", ""),
                    fetched_at,
                ),
            )
            inserted += cur.rowcount
        total = conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
        conn.commit()

    print(f"Fetched {len(rows)} reviews; added {inserted} new reviews; {total} unique reviews stored.")
    print(f"Database: {db_path.resolve()}")


if __name__ == "__main__":
    main()
