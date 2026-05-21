from db.schema import get_connection


def place_exists(place_id):
    conn = get_connection()
    cur = conn.execute("SELECT 1 FROM leads WHERE place_id = ?", (place_id,))
    exists = cur.fetchone() is not None
    conn.close()
    return exists


def search_recently_run(city, niche, cooldown_days=30):
    conn = get_connection()
    cur = conn.execute(
        """
        SELECT 1 FROM search_log
        WHERE city = ? AND niche = ?
          AND searched_at >= datetime('now', ? || ' days')
        """,
        (city, niche, f"-{cooldown_days}"),
    )
    recent = cur.fetchone() is not None
    conn.close()
    return recent
