import re
import time
from urllib.parse import urlparse, urljoin

import requests
from bs4 import BeautifulSoup
from googlesearch import search as google_search

import config
from db.schema import get_connection
from utils.logger import logger

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
GENERIC_PREFIXES = ["noreply@", "no-reply@", "privacy@", "support@wordpress", "hello@wordpress", "donotreply@"]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}


def _is_valid_email(email):
    if not email:
        return False
    email_lower = email.lower()
    for prefix in GENERIC_PREFIXES:
        if email_lower.startswith(prefix):
            return False
    return True


def _extract_emails_from_html(html):
    found = set()
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup.find_all("a", href=True):
        href = tag["href"]
        if href.startswith("mailto:"):
            addr = href.replace("mailto:", "").split("?")[0].strip().lower()
            if addr:
                found.add(addr)

    text = soup.get_text()
    for match in EMAIL_RE.finditer(text):
        found.add(match.group().lower())

    soup.decompose()
    return found


def _fetch_page(url, timeout=8):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True)
        if resp.status_code == 200:
            return resp.text
    except Exception:
        pass
    return None


def _find_email_scrape(website):
    if not website:
        return None, "not_found"

    base = website if website.startswith("http") else f"https://{website}"
    pages_to_try = [base, urljoin(base, "/contact"), urljoin(base, "/about"), urljoin(base, "/contact-us")]

    for page_url in pages_to_try:
        html = _fetch_page(page_url)
        if html:
            emails = _extract_emails_from_html(html)
            for email in emails:
                if _is_valid_email(email):
                    return email, "scraped"

    return None, "not_found"


def _find_email_google(business_name, city):
    query = f'"{business_name}" "{city}" email contact'
    try:
        urls = list(google_search(query, num_results=3, sleep_interval=1))
    except Exception:
        return None, "not_found"

    for url in urls:
        html = _fetch_page(url)
        if html:
            emails = _extract_emails_from_html(html)
            for email in emails:
                if _is_valid_email(email):
                    return email, "google_search"

    return None, "not_found"


def _find_email_hunter(website):
    if not website or not config.HUNTER_API_KEY or config.HUNTER_API_KEY == "your_key_here":
        return None, "not_found"

    domain = website
    parsed = urlparse(website if "://" in website else f"https://{website}")
    domain = parsed.netloc or parsed.path
    domain = domain.replace("www.", "")

    try:
        resp = requests.get(
            "https://api.hunter.io/v2/domain-search",
            params={"domain": domain, "api_key": config.HUNTER_API_KEY, "limit": 1},
            timeout=10,
        )
        data = resp.json()
        emails = data.get("data", {}).get("emails", [])
        if emails and _is_valid_email(emails[0].get("value", "")):
            return emails[0]["value"], "hunter"
    except Exception:
        pass

    return None, "not_found"


def _find_email(business_name, city, website):
    email, source = _find_email_scrape(website)
    if email:
        return email, source

    email, source = _find_email_google(business_name, city)
    if email:
        return email, source

    email, source = _find_email_hunter(website)
    if email:
        return email, source

    return None, "not_found"


def _find_instagram(business_name, city):
    query = f'"{business_name}" "{city}" site:instagram.com'
    try:
        urls = list(google_search(query, num_results=3, sleep_interval=1))
    except Exception:
        return None, None

    for url in urls:
        match = re.search(r"instagram\.com/([^/?]+)", url)
        if match:
            handle = match.group(1)
            if handle not in ("p", "explore", "reel", "stories", "accounts"):
                return handle, f"https://www.instagram.com/{handle}/"

    return None, None


def run(retry_empty=False):
    conn = get_connection()

    if retry_empty:
        rows = conn.execute(
            "SELECT * FROM leads WHERE status = 'Enriched' AND email IS NULL AND instagram_handle IS NULL"
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM leads WHERE status = 'Discovered'").fetchall()

    if not rows:
        logger.info("[Stage 2] No leads to enrich.")
        conn.close()
        return 0

    logger.info("[Stage 2] Enriching contact info for %d leads...", len(rows))
    enriched = 0
    emails_found = 0
    instagrams_found = 0

    for row in rows:
        business_name = row["business_name"]
        city = row["city"] or ""
        website = row["website"]

        email, email_source = _find_email(business_name, city, website)
        if email:
            emails_found += 1

        time.sleep(1)

        instagram_handle, instagram_url = _find_instagram(business_name, city)
        if instagram_handle:
            instagrams_found += 1

        time.sleep(1)

        conn.execute(
            """
            UPDATE leads
            SET email = ?, email_source = ?, instagram_handle = ?, instagram_url = ?,
                status = 'Enriched', updated_at = datetime('now')
            WHERE id = ?
            """,
            (email, email_source, instagram_handle, instagram_url, row["id"]),
        )
        conn.commit()

        em = email or "not found"
        ig = f"@{instagram_handle}" if instagram_handle else "not found"
        logger.info("  %-30s → email: %-30s | instagram: %s", business_name[:30], em, ig)
        enriched += 1

    conn.close()
    logger.info("  ✓ %d leads enriched (%d emails found, %d Instagram handles found)\n",
                enriched, emails_found, instagrams_found)
    return enriched
