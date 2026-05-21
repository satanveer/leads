import config
from db.schema import get_connection
from utils.logger import logger

EMAIL_SUBJECT = "Website idea for {business_name}"

EMAIL_BODY = """Hi {business_name} team,

I came across your business on Google — great reviews.

I build clean, modern websites for local businesses in {city}. I'd love to put together a free mockup for {business_name} so you can see exactly what it'd look like before deciding anything.

No cost, no commitment — just a look.

Interested?

{your_name}"""

DM_BODY = "Hey {business_name}! Found you on Google — love the reviews. I build websites for local businesses and would love to make a free mockup for you. No commitment, just a look. Interested?"


def run():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM leads WHERE status = 'Enriched'").fetchall()

    if not rows:
        logger.info("[Stage 3] No leads ready for message generation.")
        conn.close()
        return 0

    logger.info("[Stage 3] Generating messages for %d leads...", len(rows))

    for row in rows:
        business_name = row["business_name"]
        city = row["city"] or ""

        email_msg = EMAIL_BODY.format(
            business_name=business_name,
            city=city,
            your_name=config.YOUR_NAME,
        )

        dm_msg = DM_BODY.format(
            business_name=business_name,
            city=city,
        )

        conn.execute(
            """
            UPDATE leads
            SET email_message = ?, dm_message = ?, status = 'Ready', updated_at = datetime('now')
            WHERE id = ?
            """,
            (email_msg, dm_msg, row["id"]),
        )
        conn.commit()

        logger.info("  ✓ %s — message ready", business_name)

    conn.close()
    logger.info("  ✓ %d messages ready\n", len(rows))
    return len(rows)
