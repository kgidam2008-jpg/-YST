import sqlite3 as sql
from contextlib import contextmanager as ctx
from config.settings import DATA_DIR, DB_PATH

@ctx
def get_conn():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sql.connect(DB_PATH)
    conn.row_factory = sql.Row

    try:
        conn.execute("PRAGMA foreign_keys = ON")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def init_db():
    with get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS channels (
                channel_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1,
                first_seen TEXT,
                last_seen TEXT,
                thumbnail_url TEXT,
                custom_name TEXT,
                description TEXT,
                youtube_description TEXT,
                channel_url TEXT,
                is_archived INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS subscription_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id TEXT NOT NULL,
                title TEXT NOT NULL,
                event_type TEXT NOT NULL
                    CHECK(event_type IN ('SUBSCRIBE', 'UNSUBSCRIBE')),
                event_date TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'manual',
                FOREIGN KEY (channel_id)
                    REFERENCES channels(channel_id)
            );

            CREATE TABLE IF NOT EXISTS sync_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sync_date TEXT NOT NULL,
                channel_count INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_event_date
            ON subscription_events(event_date);

            CREATE INDEX IF NOT EXISTS idx_event_channel
            ON subscription_events(channel_id);
        """)

        columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(channels)"
            ).fetchall()
        }

        additions = {
            "thumbnail_url": "TEXT",
            "custom_name": "TEXT",
            "description": "TEXT",
            "youtube_description": "TEXT",
            "channel_url": "TEXT",
            "is_archived": "INTEGER NOT NULL DEFAULT 0",
        }

        for name, data_type in additions.items():
            if name not in columns:
                conn.execute(
                    f"ALTER TABLE channels ADD COLUMN {name} {data_type}"
                )

def get_stats():
    with get_conn() as conn:
        active = conn.execute("""
            SELECT COUNT(*) FROM channels
            WHERE is_active = 1
        """).fetchone()[0]

        subs = conn.execute("""
            SELECT COUNT(*) FROM subscription_events
            WHERE event_type = 'SUBSCRIBE'
        """).fetchone()[0]

        unsubs = conn.execute("""
            SELECT COUNT(*) FROM subscription_events
            WHERE event_type = 'UNSUBSCRIBE'
        """).fetchone()[0]

        archived = conn.execute("""
            SELECT COUNT(*) FROM channels
            WHERE is_archived = 1
        """).fetchone()[0]

        return {
            "active": active,
            "subs": subs,
            "unsubs": unsubs,
            "archived": archived
        }