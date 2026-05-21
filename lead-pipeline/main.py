import argparse
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db.schema import init_db, get_connection
from utils.logger import logger


def cmd_init():
    created = init_db()
    if created:
        logger.info("✓ Database initialised at db/leads.db")
    else:
        logger.info("Database already exists at db/leads.db")


def cmd_run(city, niche, limit, stage):
    from stages import discover, enrich, messages

    if stage in ("discover", "all"):
        discover.run(city, niche, limit)

    if stage in ("enrich", "all"):
        enrich.run(retry_empty=False)

    if stage in ("messages", "all"):
        messages.run()


def cmd_enrich(retry_empty):
    from stages import enrich
    enrich.run(retry_empty=retry_empty)


def cmd_messages():
    from stages import messages
    messages.run()


def cmd_stats():
    conn = get_connection()

    total = conn.execute("SELECT COUNT(*) as c FROM leads").fetchone()["c"]
    ready = conn.execute("SELECT COUNT(*) as c FROM leads WHERE status = 'Ready'").fetchone()["c"]
    contacted = conn.execute("SELECT COUNT(*) as c FROM leads WHERE status = 'Contacted'").fetchone()["c"]
    won = conn.execute("SELECT COUNT(*) as c FROM leads WHERE status = 'Closed Won'").fetchone()["c"]
    lost = conn.execute("SELECT COUNT(*) as c FROM leads WHERE status = 'Closed Lost'").fetchone()["c"]

    cities = conn.execute("SELECT COUNT(DISTINCT city) as c FROM leads").fetchone()["c"]
    niches = conn.execute("SELECT COUNT(DISTINCT category) as c FROM leads").fetchone()["c"]

    conn.close()

    logger.info("Total leads:      %d", total)
    logger.info("Ready:            %d", ready)
    logger.info("Contacted:        %d", contacted)
    logger.info("Closed Won:       %d", won)
    logger.info("Closed Lost:      %d", lost)
    logger.info("Cities covered:   %d", cities)
    logger.info("Niches covered:   %d", niches)


def cmd_search_log():
    conn = get_connection()
    rows = conn.execute(
        "SELECT searched_at, city, niche, result_count FROM search_log ORDER BY searched_at DESC LIMIT 50"
    ).fetchall()
    conn.close()

    if not rows:
        logger.info("No searches yet.")
        return

    for row in rows:
        logger.info(
            "%-16s  %-20s  %-25s  %d results",
            row["searched_at"][:16],
            row["city"][:20],
            row["niche"][:25],
            row["result_count"],
        )


def main():
    parser = argparse.ArgumentParser(description="Web Design Lead Gen Pipeline")
    parser.add_argument("--init", action="store_true", help="Initialise the database")
    parser.add_argument("--stage", choices=["discover", "enrich", "messages", "all"], default="all",
                        help="Which stage to run")
    parser.add_argument("--city", type=str, help="City to search (e.g. 'Scottsdale, AZ')")
    parser.add_argument("--niche", type=str, help="Business niche (e.g. 'nail salon')")
    parser.add_argument("--limit", type=int, default=None, help="Max leads to discover")
    parser.add_argument("--retry-empty", action="store_true", help="Retry enrichment on leads with no contact found")
    parser.add_argument("--stats", action="store_true", help="Show pipeline stats")
    parser.add_argument("--search-log", action="store_true", help="Show search history")

    args = parser.parse_args()

    if args.init:
        cmd_init()
        return

    if args.stats:
        cmd_stats()
        return

    if args.search_log:
        cmd_search_log()
        return

    if args.stage == "enrich":
        cmd_enrich(args.retry_empty)
        return
    elif args.stage == "messages":
        cmd_messages()
        return

    if not args.city or not args.niche:
        logger.error("--city and --niche are required for discovery. Use --help for usage.")
        sys.exit(1)

    cmd_run(args.city, args.niche, args.limit, args.stage)


if __name__ == "__main__":
    main()
