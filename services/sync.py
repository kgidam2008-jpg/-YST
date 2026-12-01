import datetime as dt
from core.database import get_conn
from services.youtube_auth import get_subscriptions

def now():
    return dt.datetime.now().astimezone().isoformat(
        timespec="seconds"
    )

def get_state(conn):
    channels = conn.execute("""
        SELECT *
        FROM channels
        ORDER BY channel_id
    """).fetchall()

    history = conn.execute("""
        SELECT id, sync_date, channel_count
        FROM sync_history
        ORDER BY id
    """).fetchall()

    return {
        "channels": [dict(row) for row in channels],
        "history": [dict(row) for row in history]
    }

def preview_subscriptions():
    channels = get_subscriptions()

    remote = {
        channel["channel_id"]: channel
        for channel in channels
    }

    with get_conn() as conn:
        local_state = get_state(conn)

    local = {
        row["channel_id"]: row
        for row in local_state["channels"]
    }

    added = []
    subscribed = []
    unsubscribed = []
    renamed = []
    unchanged = []

    for channel_id, data in remote.items():
        current = local.get(channel_id)
        if current is None:
            added.append(data)
        elif not current["is_active"]:
            subscribed.append(data)
        else:
            unchanged.append(data)
        if current and current["title"] != data["title"]:
            renamed.append({
                "channel_id": channel_id,
                "old_title": current["title"],
                "new_title": data["title"]
            })

    for channel_id, data in local.items():
        if channel_id not in remote and data["is_active"]:
            unsubscribed.append({
                "channel_id": channel_id,
                "title": data["title"],
                "is_archived": data["is_archived"]
            })

    return {
        "checked_at": now(),
        "total": len(remote),
        "local_total": len(local),
        "added": added,
        "subscribed": subscribed,
        "unsubscribed": unsubscribed,
        "renamed": renamed,
        "unchanged": unchanged,
        "counts": {
            "added": len(added),
            "subscribed": len(subscribed),
            "unsubscribed": len(unsubscribed),
            "renamed": len(renamed),
            "unchanged": len(unchanged)
        },
        "snapshot": list(remote.values()),
        "expected_state": local_state
    }

def apply_subscriptions(channels, expected_state=None):
    timestamp = now()

    remote = {
        channel["channel_id"]: channel
        for channel in channels
    }

    added = 0
    subscribed = 0
    unsubscribed = 0
    renamed = 0

    with get_conn() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if expected_state is not None:
            current_state = get_state(conn)
            if current_state != expected_state:
                raise ValueError(
                    "미리보기 이후 YST 데이터가 변경되었습니다.\n"
                    "데이터 보호를 위해 동기화를 중단했습니다.\n"
                    "최신 상태로 다시 미리보기를 진행해 주세요."
                )

        count = conn.execute("""
            SELECT COUNT(*)
            FROM sync_history
        """).fetchone()[0]

        first_sync = count == 0

        if first_sync:
            conn.execute("""
                UPDATE channels
                SET is_active = 0
            """)

        for channel_id, data in remote.items():
            current = conn.execute("""
                SELECT title, is_active
                FROM channels
                WHERE channel_id = ?
            """, (channel_id,)).fetchone()

            if current is None:
                conn.execute("""
                    INSERT INTO channels (
                        channel_id,
                        title,
                        is_active,
                        first_seen,
                        last_seen,
                        thumbnail_url,
                        channel_url
                    )
                    VALUES (?, ?, 1, ?, ?, ?, ?)
                """, (
                    channel_id,
                    data["title"],
                    timestamp,
                    timestamp,
                    data.get("thumbnail_url"),
                    data.get("channel_url")
                ))

                added += 1

                if not first_sync:
                    conn.execute("""
                        INSERT INTO subscription_events (
                            channel_id,
                            title,
                            event_type,
                            event_date,
                            source
                        )
                        VALUES (?, ?, 'SUBSCRIBE', ?, 'youtube_sync')
                    """, (
                        channel_id,
                        data["title"],
                        timestamp
                    ))

                    subscribed += 1

            else:
                if current["title"] != data["title"]:
                    renamed += 1

                conn.execute("""
                    UPDATE channels
                    SET title = ?,
                        is_active = 1,
                        last_seen = ?,
                        thumbnail_url = COALESCE(?, thumbnail_url),
                        channel_url = COALESCE(?, channel_url)
                    WHERE channel_id = ?
                """, (
                    data["title"],
                    timestamp,
                    data.get("thumbnail_url"),
                    data.get("channel_url"),
                    channel_id
                ))

                if not first_sync and not current["is_active"]:
                    conn.execute("""
                        INSERT INTO subscription_events (
                            channel_id,
                            title,
                            event_type,
                            event_date,
                            source
                        )
                        VALUES (?, ?, 'SUBSCRIBE', ?, 'youtube_sync')
                    """, (
                        channel_id,
                        data["title"],
                        timestamp
                    ))

                    subscribed += 1

        if not first_sync:
            current_channels = conn.execute("""
                SELECT channel_id, title
                FROM channels
                WHERE is_active = 1
            """).fetchall()

            for current in current_channels:
                channel_id = current["channel_id"]

                if channel_id not in remote:
                    conn.execute("""
                        UPDATE channels
                        SET is_active = 0,
                            last_seen = ?
                        WHERE channel_id = ?
                    """, (timestamp, channel_id))

                    conn.execute("""
                        INSERT INTO subscription_events (
                            channel_id,
                            title,
                            event_type,
                            event_date,
                            source
                        )
                        VALUES (?, ?, 'UNSUBSCRIBE', ?, 'youtube_sync')
                    """, (
                        channel_id,
                        current["title"],
                        timestamp
                    ))

                    unsubscribed += 1

        conn.execute("""
            INSERT INTO sync_history (
                sync_date,
                channel_count
            )
            VALUES (?, ?)
        """, (
            timestamp,
            len(remote)
        ))

    return {
        "total": len(remote),
        "added": added,
        "subscribed": subscribed,
        "unsubscribed": unsubscribed,
        "renamed": renamed,
        "first_sync": first_sync
    }

def sync_subscriptions():
    channels = get_subscriptions()
    return apply_subscriptions(channels)