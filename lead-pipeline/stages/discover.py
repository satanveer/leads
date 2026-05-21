import time
import requests
import config
from db.schema import get_connection
from utils.dedup import place_exists, search_recently_run
from utils.logger import logger

PLACES_URL = "https://maps.googleapis.com/maps/api/place/textsearch/json"


def run(city, niche, limit=None):
    if limit is None:
        limit = config.MAX_LEADS_PER_RUN

    if search_recently_run(city, niche, config.SEARCH_COOLDOWN_DAYS):
        logger.warning(
            "⚠️  City+niche '%s / %s' was searched in the last %d days. Proceeding anyway.",
            city, niche, config.SEARCH_COOLDOWN_DAYS,
        )

    query = f"{niche} in {city}"
    logger.info("[Stage 1] Searching Google Places for '%s'...", query)

    results = []
    page_token = None
    pages = 0

    while len(results) < limit * 3 and pages < 3:
        params = {
            "query": query,
            "key": config.GOOGLE_API_KEY,
        }
        if page_token:
            params["pagetoken"] = page_token

        resp = requests.get(PLACES_URL, params=params, timeout=15)
        data = resp.json()

        if data.get("status") not in ("OK", "ZERO_RESULTS"):
            logger.error("Places API error: %s — %s", data.get("status"), data.get("error_message", ""))
            break

        for place in data.get("results", []):
            results.append(place)

        page_token = data.get("next_page_token")
        if not page_token:
            break

        pages += 1
        time.sleep(2)

    logger.info("  Found %d total results from Google", len(results))

    inserted = 0
    skipped_chain = 0
    skipped_quality = 0
    skipped_duplicate = 0

    chain_names = [c.lower() for c in config.CHAIN_BLOCKLIST]

    for place in results:
        if inserted >= limit:
            break

        name = place.get("name", "")
        name_lower = name.lower()

        if any(chain in name_lower for chain in chain_names):
            skipped_chain += 1
            continue

        rating = place.get("rating", 0) or 0
        review_count = place.get("user_ratings_total", 0) or 0

        if rating < config.MIN_RATING or review_count < config.MIN_REVIEWS:
            skipped_quality += 1
            continue

        place_id = place.get("place_id", "")
        if not place_id:
            continue

        if place_exists(place_id):
            skipped_duplicate += 1
            continue

        address = place.get("formatted_address", "")
        parts = [p.strip() for p in address.split(",")]
        city_name = parts[-3] if len(parts) >= 3 else city.split(",")[0].strip()
        country = parts[-1] if parts else ""

        conn = get_connection()
        conn.execute(
            """
            INSERT INTO leads (place_id, business_name, category, address, city, country,
                               phone, website, rating, review_count, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Discovered')
            """,
            (
                place_id,
                name,
                niche,
                address,
                city_name,
                country,
                place.get("formatted_phone_number", ""),
                place.get("website", ""),
                rating,
                review_count,
            ),
        )
        conn.commit()
        conn.close()
        inserted += 1

    conn = get_connection()
    conn.execute(
        "INSERT INTO search_log (city, niche, result_count) VALUES (?, ?, ?)",
        (city, niche, inserted),
    )
    conn.commit()
    conn.close()

    logger.info(
        "  %d passed filters → %d new (%d chains skipped, %d quality skipped, %d duplicates)",
        min(len(results), limit), inserted, skipped_chain, skipped_quality, skipped_duplicate,
    )
    logger.info("  ✓ %d leads discovered\n", inserted)

    return inserted
