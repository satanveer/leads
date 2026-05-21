# Web Design Lead Gen Pipeline — Full Plan

## What This Is

A locally-run Python pipeline that:
1. Finds small businesses in affluent areas via Google Places
2. Scrapes each business for email + Instagram handle
3. Generates a ready-to-send outreach message per lead
4. Tracks every lead and contact attempt in a local SQLite database
5. Presents everything in a Streamlit dashboard you open each morning

**Cost: $0**
**Runs on: M1 Mac 8GB (no local LLM needed)**
**Daily time investment: ~5 minutes of your time**

---

## Stack

| Layer | Tool | Cost |
|---|---|---|
| Business discovery | Google Places API (Text Search) | Free ($200/month credit, you won't exceed it) |
| Web scraping | Python + requests + BeautifulSoup | Free |
| Instagram finder | googlesearch-python (Google search scrape) | Free |
| Email finder | Regex scrape on contact pages + Hunter.io fallback | Free |
| Storage | SQLite (local file) | Free |
| Dashboard | Streamlit | Free |
| Message generation | Python f-strings (no LLM needed) | Free |

---

## Project Structure

```
lead-pipeline/
├── main.py                  # CLI entry point — runs the full pipeline
├── config.py                # All settings: API keys, cities, niches, limits
├── dashboard.py             # Streamlit UI
├── requirements.txt
├── stages/
│   ├── __init__.py
│   ├── discover.py          # Stage 1: Google Places → raw leads
│   ├── enrich.py            # Stage 2: Email + Instagram scraping
│   └── messages.py          # Stage 3: Generate outreach messages
├── db/
│   ├── __init__.py
│   ├── schema.py            # Table definitions + setup
│   └── leads.db             # SQLite database (auto-created on first run)
└── utils/
    ├── __init__.py
    ├── dedup.py             # Duplicate checking logic
    └── logger.py            # Simple file logger
```

---

## Database Schema

### Table: `leads`

```sql
CREATE TABLE leads (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    place_id          TEXT UNIQUE,           -- Google's unique ID (main dedup key)
    business_name     TEXT NOT NULL,
    category          TEXT,                  -- e.g. "hair salon", "landscaping"
    address           TEXT,
    city              TEXT,
    country           TEXT,
    phone             TEXT,
    website           TEXT,
    rating            REAL,
    review_count      INTEGER,
    email             TEXT,
    email_source      TEXT,                  -- "scraped", "hunter", "not_found"
    instagram_handle  TEXT,
    instagram_url     TEXT,
    email_message     TEXT,
    dm_message        TEXT,
    status            TEXT DEFAULT 'Discovered',
    contacted_at      TEXT,                  -- ISO datetime string
    notes             TEXT,
    created_at        TEXT DEFAULT (datetime('now')),
    updated_at        TEXT DEFAULT (datetime('now'))
);
```

### Table: `search_log`

```sql
CREATE TABLE search_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    city        TEXT,
    niche       TEXT,
    result_count INTEGER,
    searched_at TEXT DEFAULT (datetime('now'))
);
```

**Dedup rule:** Before any insert, check `place_id` exists. If yes, skip.
**Search log rule:** Before any search, check if same `city + niche` was run in last 30 days. Warn user if so.

---

## Lead Status Flow

```
Discovered → Enriched → Ready → Contacted → Closed Won
                                           → Closed Lost
```

| Status | Meaning |
|---|---|
| `Discovered` | Found on Google Maps, no contact info yet |
| `Enriched` | Email and/or Instagram found |
| `Ready` | Message generated, waiting for you to send |
| `Contacted` | You marked it as sent in the dashboard |
| `Closed Won` | They replied and hired you |
| `Closed Lost` | No reply after 2 weeks, or not interested |

**Rule:** Once a lead is `Contacted`, `Closed Won`, or `Closed Lost` — the pipeline never touches it again.

---

## Stage 1 — Business Discovery (`stages/discover.py`)

**Input:** city, niche, limit (max 20)
**Output:** raw lead rows inserted into `leads` table with status `Discovered`

### How it works

Call the Google Places Text Search endpoint:
```
GET https://maps.googleapis.com/maps/api/place/textsearch/json
    ?query={niche}+in+{city}
    &key={GOOGLE_API_KEY}
```

For each result:
- Extract: `place_id`, `name`, `formatted_address`, `rating`, `user_ratings_total`, `formatted_phone_number`, `website`
- Filter out: chains (check against a blocklist — see config), rating < 4.5, review count < 15
- Check `place_id` against `leads` table — skip if already exists
- Insert with status `Discovered`

### Chain blocklist (add to config.py)
```python
CHAIN_BLOCKLIST = [
    "great clips", "supercuts", "sport clips", "regis",
    "mcdonalds", "subway", "starbucks", "dunkin",
    "walmart", "target", "home depot", "lowes",
    "trugreen", "scotts", "lawn doctor",
]
```
Compare lowercased business name against this list before inserting.

### Rate limiting
Add `time.sleep(1)` between each Places API call.

---

## Stage 2 — Contact Enrichment (`stages/enrich.py`)

**Input:** all leads with status `Discovered`
**Output:** `email`, `instagram_handle`, `instagram_url` filled in, status updated to `Enriched`

Run two sub-tasks per lead:

### 2a — Email Finding

**Step 1: Scrape their website**
- If `website` is not null, fetch `{website}/contact` and `{website}/about`
- Parse HTML with BeautifulSoup
- Find all `mailto:` links using regex: `r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'`
- Filter out generic emails like `noreply@`, `privacy@`, `support@wordpress`
- Take the first valid result

**Step 2: Google search (if Step 1 fails)**
```python
query = f'"{business_name}" "{city}" email contact'
```
- Use `googlesearch-python` to get top 3 URLs
- Fetch each URL and run the same email regex
- Take the first valid match

**Step 3: Hunter.io (last resort)**
- Only use if website has a domain and Steps 1+2 found nothing
- `GET https://api.hunter.io/v2/domain-search?domain={domain}&api_key={key}&limit=1`
- Extract first email from response

Set `email_source` to `"scraped"`, `"google_search"`, `"hunter"`, or `"not_found"`.

### 2b — Instagram Handle Finding

```python
query = f'"{business_name}" "{city}" site:instagram.com'
```
- Use `googlesearch-python` to get top result
- Parse URL: if it matches `instagram.com/[handle]/` extract the handle
- Construct full URL: `https://www.instagram.com/{handle}/`
- Store both `instagram_handle` and `instagram_url`

If no result found, set both to `null`.

### Rate limiting
`time.sleep(2)` between each enrichment call to avoid IP rate limits.

---

## Stage 3 — Message Generation (`stages/messages.py`)

**Input:** all leads with status `Enriched`
**Output:** `email_message` and `dm_message` filled in, status updated to `Ready`

No LLM. Pure Python f-strings. Simple, fast, effective.

### Email template
```python
EMAIL_SUBJECT = "Website idea for {business_name}"

EMAIL_BODY = """Hi {business_name} team,

I came across your business on Google — great reviews.

I build clean, modern websites for local businesses in {city}. I'd love to put together a free mockup for {business_name} so you can see exactly what it'd look like before deciding anything.

No cost, no commitment — just a look.

Interested?

{your_name}"""
```

### Instagram DM template
```python
DM_BODY = """Hey {business_name}! Found you on Google — love the reviews. I build websites for local businesses and would love to make a free mockup for you. No commitment, just a look. Interested?"""
```

Both get saved to the `leads` table. Status set to `Ready`.

---

## Stage 4 — Dashboard (`dashboard.py`)

Built with Streamlit. Runs locally at `localhost:8501`.

### Views

**Pipeline view (default)**
- Four columns: Ready | Contacted | Closed Won | Closed Lost
- Each lead shows as a card: name, city, rating, email (mailto link), Instagram (external link button)
- "Copy Email" button → copies full email to clipboard
- "Copy DM" button → copies DM to clipboard
- Status dropdown to move lead between stages
- Notes text field per lead

**Table view**
- Full sortable table of all leads
- Filter by: city, niche, status, has_email, has_instagram
- Export to CSV button

**Stats view**
- Total leads discovered
- Enrichment rate (% with email found, % with Instagram found)
- Contact rate (Contacted / Ready)
- Leads by city and niche

---

## config.py — All Settings

```python
# API Keys
GOOGLE_API_KEY = "your_key_here"
HUNTER_API_KEY = "your_key_here"   # optional

# Your details (injected into messages)
YOUR_NAME = "Your Name"

# Target markets — rotate daily
TARGET_MARKETS = [
    "Scottsdale, AZ, USA",
    "Naples, FL, USA",
    "Greenwich, CT, USA",
    "Palo Alto, CA, USA",
    "Palm Beach, FL, USA",
    "Aspen, CO, USA",
    "South Kensington, London, UK",
    "Double Bay, Sydney, Australia",
    "Ponsonby, Auckland, New Zealand",
    "Westmount, Montreal, Canada",
]

# Business niches to target
TARGET_NICHES = [
    "hair salon",
    "nail salon",
    "landscaping contractor",
    "boutique clothing store",
    "interior designer",
    "personal trainer",
    "yoga studio",
    "day spa",
    "wedding photographer",
    "catering company",
]

# Pipeline settings
MAX_LEADS_PER_RUN = 15
MIN_RATING = 4.5
MIN_REVIEWS = 15
SEARCH_COOLDOWN_DAYS = 30       # Don't re-search same city+niche within this window
CONTACT_EXPIRY_DAYS = 14        # Mark as Closed Lost if no reply after this many days

# Chain blocklist
CHAIN_BLOCKLIST = [
    "great clips", "supercuts", "sport clips",
    "mcdonalds", "subway", "starbucks",
    "walmart", "target", "home depot",
    "trugreen", "lawn doctor",
]
```

---

## requirements.txt

```
requests==2.31.0
beautifulsoup4==4.12.3
googlesearch-python==1.2.3
streamlit==1.35.0
pandas==2.2.2
pyperclip==1.8.2
```

---

## Guardrails Summary

| Guardrail | How it's enforced |
|---|---|
| No duplicate businesses | `place_id` UNIQUE constraint in SQLite |
| No repeat searches | `search_log` table — 30-day cooldown per city+niche |
| No re-contacting leads | Status lock — pipeline skips anything not `Discovered` or `Enriched` |
| No chain businesses | Blocklist checked at discovery time |
| No IP bans | `time.sleep()` between all external calls |
| No auto-sending | Pipeline stops at `Ready` — you send manually |

---

## CLI Usage

```bash
# Run full pipeline for one city + niche
python main.py --city "Scottsdale, AZ" --niche "nail salon" --limit 15

# Run discovery only (no enrichment)
python main.py --city "Naples, FL" --niche "landscaping" --limit 15 --stage discover

# Run enrichment on already-discovered leads
python main.py --stage enrich

# Open dashboard
streamlit run dashboard.py
```

---

## Free API Setup

### Google Places API
1. Go to console.cloud.google.com
2. Create a new project
3. Enable "Places API"
4. Create an API key under Credentials
5. Set a daily quota limit of 50 requests in the API console (safety cap)
6. Paste key into `config.py`

### Hunter.io (optional)
1. Sign up at hunter.io (free — 25 searches/month)
2. Go to Dashboard → API → copy your API key
3. Paste into `config.py`

---

## What You Do Each Morning (5 minutes)

1. Run `python main.py --city "..." --niche "..." --limit 15`
2. Run `streamlit run dashboard.py`
3. Open `localhost:8501`
4. Go through Ready leads — copy email or DM, send manually, mark as Contacted
5. Check Contacted leads older than 14 days — move to Closed Lost if no reply
