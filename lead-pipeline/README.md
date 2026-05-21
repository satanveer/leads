# Lead Pipeline

A zero-cost, locally-run pipeline that finds small businesses in affluent areas, scrapes contact info, and generates outreach messages — for freelance web designers.

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Get API keys

- **Google Places API** (required) — [console.cloud.google.com](https://console.cloud.google.com). Free $200/month credit, plenty for this tool.
- **Hunter.io** (optional) — [hunter.io](https://hunter.io). 25 free lookups/month. Used as a fallback when website scraping fails.

### 3. Add API keys to `config.py`

```python
GOOGLE_API_KEY = "AIza...your_key_here"
HUNTER_API_KEY = "your_hunter_key_here"
YOUR_NAME = "Alex Chen"                   # will appear in generated email signatures
```

You can also edit target cities, niches, quality thresholds, and the chain blocklist in `config.py` — defaults are already set for affluent web design clients (salons, boutiques, spas, trainers, etc.).

### 4. Create the database

```bash
python main.py --init
```

This creates `db/leads.db` — a single SQLite file with all tables and indexes. You only need to run this once.

## Commands

### Full pipeline (discover + enrich + messages)

```bash
python main.py --city "Scottsdale, AZ" --niche "nail salon" --limit 15
```

This does all 3 stages in one shot: finds businesses on Google Places, scrapes email + Instagram, and generates draft messages.

### Run a single stage

```bash
# Discovery only (find businesses, no scraping)
python main.py --stage discover --city "Palo Alto, CA" --niche "yoga studio" --limit 10

# Enrichment only (scrape contact info for all Discovered leads)
python main.py --stage enrich

# Re-scrape leads that came back empty last time
python main.py --stage enrich --retry-empty

# Generate messages only (for all Enriched leads)
python main.py --stage messages
```

### Stats & history

```bash
python main.py --stats         # lead counts by status, cities/niches covered
python main.py --search-log    # last 50 searches with timestamps
```

## Dashboard

```bash
streamlit run dashboard.py
```

Opens at `http://localhost:8501` with three tabs:

- **Pipeline** — Kanban board with Ready / Contacted / Closed Won / Closed Lost columns. Copy email and DM text with one click, change lead status, add notes.
- **Table** — Filterable table with CSV export. Filter by city, niche, status, and whether email/Instagram was found.
- **Stats** — KPI boxes, conversion funnel chart, breakdowns by city and niche.

## How it works (3 stages)

**Stage 1 — Discover**  
Searches Google Places for the niche in the city. Filters out chains (Great Clips, Supercuts, etc.), low-rated businesses (< 4.5 stars), and leads with fewer than 15 reviews. Deduplicates via place_id. Logs searches to prevent re-running the same city+niche within 30 days.

**Stage 2 — Enrich**  
Finds email (3-tier: scrape website → Google search → Hunter.io fallback) and Instagram handle for each lead.

**Stage 3 — Messages**  
Generates email and Instagram DM templates with the business name, city, and your name — ready to copy and send.

## Daily routine (~5 min)

```bash
# Run a niche
python main.py --city "Scottsdale, AZ" --niche "nail salon" --limit 15

# Open dashboard
streamlit run dashboard.py

# Work through Ready leads → copy message → send manually → mark as Contacted
```

The pipeline never sends messages automatically — you're always in control of what goes out.
