import datetime as dt
from urllib.parse import urlparse
from core.database import get_conn

def now():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")

def get_channels(include_archived=False):
    with get_conn() as conn:
        if include_archived:
            rows = conn.execute("""
                SELECT *
                FROM channels
                ORDER BY is_archived, title COLLATE NOCASE
            """).fetchall()
        else:
            rows = conn.execute("""
                SELECT *
                FROM channels
                WHERE is_archived = 0
                ORDER BY title COLLATE NOCASE
            """).fetchall()

        return [dict(row) for row in rows]

def parse_channel_url(url):
    url = url.strip()

    if not url:
        raise ValueError("YouTube 채널 URL을 입력해 주세요.")

    if "://" not in url:
        url = "https://" + url

    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()

    if host not in ("youtube.com", "www.youtube.com", "m.youtube.com"):
        raise ValueError("올바른 YouTube 채널 주소가 아닙니다.")

    path = parsed.path.strip("/")

    if not path or path.startswith(("watch", "playlist", "shorts")):
        raise ValueError("채널 페이지 URL을 입력해 주세요.")

    if not path.startswith(("@", "channel/", "c/", "user/")):
        raise ValueError("지원하지 않는 채널 URL 형식입니다.")

    return url

def register_channel(channel_id, title, channel_url=None):
    channel_id = channel_id.strip()
    title = title.strip()
    url = parse_channel_url(channel_url) if channel_url else None
    timestamp = now()

    if not channel_id or not title:
        raise ValueError("채널 ID와 채널명을 입력해 주세요.")

    with get_conn() as conn:
        channel = conn.execute("""
            SELECT is_archived
            FROM channels
            WHERE channel_id = ?
        """, (channel_id,)).fetchone()

        if channel:
            conn.execute("""
                UPDATE channels
                SET title = ?,
                    channel_url = COALESCE(?, channel_url),
                    is_archived = 0,
                    last_seen = ?
                WHERE channel_id = ?
            """, (title, url, timestamp, channel_id))
        else:
            conn.execute("""
                INSERT INTO channels
                (channel_id, title, is_active, first_seen, last_seen, channel_url)
                VALUES (?, ?, 0, ?, ?, ?)
            """, (channel_id, title, timestamp, timestamp, url))

def subscribe_channel(channel_id):
    timestamp = now()

    with get_conn() as conn:
        channel = conn.execute("""
            SELECT title, is_active, is_archived
            FROM channels
            WHERE channel_id = ?
        """, (channel_id,)).fetchone()

        if not channel or channel["is_archived"]:
            raise ValueError("등록된 채널을 찾을 수 없습니다.")

        if channel["is_active"]:
            raise ValueError("이미 구독 중인 채널입니다.")

        conn.execute("""
            UPDATE channels
            SET is_active = 1, last_seen = ?
            WHERE channel_id = ?
        """, (timestamp, channel_id))

        conn.execute("""
            INSERT INTO subscription_events
            (channel_id, title, event_type, event_date, source)
            VALUES (?, ?, 'SUBSCRIBE', ?, 'manual')
        """, (channel_id, channel["title"], timestamp))

def add_channel(channel_id, title, channel_url=None):
    register_channel(channel_id, title, channel_url)
    subscribe_channel(channel_id)

def unsubscribe_channel(channel_id):
    timestamp = now()

    with get_conn() as conn:
        channel = conn.execute("""
            SELECT title FROM channels
            WHERE channel_id = ?
              AND is_active = 1
              AND is_archived = 0
        """, (channel_id,)).fetchone()

        if not channel:
            raise ValueError("구독 중인 채널을 찾을 수 없습니다.")

        conn.execute("""
            UPDATE channels
            SET is_active = 0, last_seen = ?
            WHERE channel_id = ?
        """, (timestamp, channel_id))

        conn.execute("""
            INSERT INTO subscription_events
            (channel_id, title, event_type, event_date, source)
            VALUES (?, ?, 'UNSUBSCRIBE', ?, 'manual')
        """, (channel_id, channel["title"], timestamp))

def delete_channel(channel_id):
    with get_conn() as conn:
        channel = conn.execute("""
            SELECT channel_id FROM channels
            WHERE channel_id = ?
        """, (channel_id,)).fetchone()

        if not channel:
            raise ValueError("삭제할 채널을 찾을 수 없습니다.")

        conn.execute("""
            DELETE FROM subscription_events
            WHERE channel_id = ?
        """, (channel_id,))

        conn.execute("""
            DELETE FROM channels
            WHERE channel_id = ?
        """, (channel_id,))

def archive_channel(channel_id):
    with get_conn() as conn:
        result = conn.execute("""
            UPDATE channels
            SET is_archived = 1
            WHERE channel_id = ? AND is_archived = 0
        """, (channel_id,))

        if result.rowcount == 0:
            raise ValueError("삭제할 채널을 찾을 수 없습니다.")

def restore_channel(channel_id):
    with get_conn() as conn:
        result = conn.execute("""
            UPDATE channels
            SET is_archived = 0
            WHERE channel_id = ? AND is_archived = 1
        """, (channel_id,))

        if result.rowcount == 0:
            raise ValueError("복구할 채널을 찾을 수 없습니다.")

def update_channel(channel_id, custom_name, description):
    with get_conn() as conn:
        conn.execute("""
            UPDATE channels
            SET custom_name = ?, description = ?
            WHERE channel_id = ?
        """, (custom_name.strip(), description.strip(), channel_id))

def delete_event(event_id):
    with get_conn() as conn:
        result = conn.execute("""
            DELETE FROM subscription_events
            WHERE id = ?
        """, (event_id,))

        if result.rowcount == 0:
            raise ValueError("삭제할 기록을 찾을 수 없습니다.")

def get_events(channel_id=None):
    with get_conn() as conn:
        if channel_id:
            rows = conn.execute("""
                SELECT *
                FROM subscription_events
                WHERE channel_id = ?
                ORDER BY event_date DESC
            """, (channel_id,)).fetchall()
        else:
            rows = conn.execute("""
                SELECT *
                FROM subscription_events
                ORDER BY event_date DESC
            """).fetchall()

        return [dict(row) for row in rows]