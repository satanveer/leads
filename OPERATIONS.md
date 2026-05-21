# Lead Pipeline — Operations Guide

## First-Time Setup

### 1. Clone and install dependencies
```bash
git clone <your-repo>
cd lead-pipeline
pip install -r requirements.txt
```

### 2. Set up Google Places API
1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Create a new project → name it anything
3. Search "Places API" → Enable it
4. Go to Credentials → Create API Key → copy it
5. Go to that key's settings → set a daily quota cap of **50 requests** (protects your free credit)

### 3. Set up Hunter.io (optional but recommended)
1. Sign up at [hunter.io](https://hunter.io) — free, no card needed
2. Dashboard → API → copy your key

### 4. Fill in config.py
```python
GOOGLE_API_KEY = "paste_here"
HUNTER_API_KEY = "paste_here"   # leave empty string "" if skipping
YOUR_NAME      = "Your Name"
```

### 5. First run — initialise the database
```bash
python main.py --init
```
This creates `db/leads.db` with all tables. You'll see:
```
✓ Database initialised at db/leads.db
```

---

## Daily Routine (5 minutes)

### Step 1 — Run the pipeline
Pick a city and niche from your target list. Vary them daily — don't repeat the same combo within 30 days.

```bash
python main.py --city "Scottsdale, AZ" --niche "nail salon" --limit 15
```

You'll see live progress:
```
[Stage 1] Searching Google Places...
  Found 18 results → 15 passed filters → 12 new (3 already in DB)
  ✓ 12 leads discovered

[Stage 2] Enriching contact info...
  Bliss Nail Bar         → email: info@blissnail.com  | instagram: @blissnailaz
  Desert Glow Spa        → email: not found           | instagram: @desertglowspa
  Scottsdale Nail Lounge → email: hello@sctnails.com  | instagram: not found
  ...
  ✓ 12 leads enriched (9 emails found, 11 Instagram handles found)

[Stage 3] Generating messages...
  ✓ 12 messages ready

Done. Open dashboard: streamlit run dashboard.py
```

### Step 2 — Open the dashboard
```bash
streamlit run dashboard.py
```
Opens automatically at `localhost:8501` in your browser.

### Step 3 — Work through Ready leads

In the **Pipeline** view you'll see all `Ready` leads as cards. For each one:

1. Check whether they have an email or Instagram (or both)
2. Click **Copy Email** or **Copy DM** — message is copied to clipboard
3. If email: open your email client, paste, send
4. If Instagram only: click the **Instagram →** button, it opens their profile in a new tab, paste the DM and send
5. Come back to the dashboard, change their status to **Contacted**
6. Optionally add a note (e.g. "sent via IG DM", "emailed — no website visible on Google")

That's it. Repeat for all Ready leads.

### Step 4 — Check your Contacted leads
Scroll to the **Contacted** column. Any lead that's been there for 14+ days with no reply → move to **Closed Lost**.

Any lead that replied positively → move to **Closed Won**, add a note with their details.

---

## Choosing Cities and Niches

### Recommended rotation (do one per day)

| Day | City | Niche |
|---|---|---|
| Mon | Scottsdale, AZ | nail salon |
| Tue | Naples, FL | landscaping contractor |
| Wed | Greenwich, CT | hair salon |
| Thu | Palo Alto, CA | day spa |
| Fri | Palm Beach, FL | boutique clothing store |
| Mon | Aspen, CO | yoga studio |
| Tue | Scottsdale, AZ | interior designer |
| Wed | Naples, FL | wedding photographer |

Rotate through `TARGET_MARKETS` and `TARGET_NICHES` in `config.py`. Add any city or niche you want — just follow the same format.

### Good niches to prioritise
These businesses tend to have money and the worst websites:
- Landscaping / hardscaping contractors
- Day spas and nail salons
- Independent boutiques
- Wedding photographers
- Personal trainers / gym studios
- Catering companies

### Avoid
- Any chain or franchise (handled by blocklist automatically)
- Businesses with fewer than 15 reviews (usually too early-stage)
- Businesses with rating below 4.5 (often have other problems)

---

## Reading the Dashboard

### Pipeline view
Four columns: **Ready → Contacted → Closed Won → Closed Lost**

Each card shows:
- Business name, city, niche
- ⭐ Rating + review count
- Email (click to open mail app directly) or "No email found"
- Instagram button (opens profile in browser) or "No Instagram found"
- Copy Email / Copy DM buttons
- Status dropdown
- Notes field

### Table view
Full spreadsheet view. Use filters at the top:
- Filter by city, niche, or status
- Toggle "Has email" or "Has Instagram" to focus outreach
- Click **Export CSV** to download all leads as a spreadsheet

### Stats view
- Total leads in DB
- Email found rate (aim for >60%)
- Instagram found rate (aim for >75%)
- Your conversion funnel: Discovered → Ready → Contacted → Won

---

## Managing the Database

### See what's in the DB
```bash
python main.py --stats
```
Output:
```
Total leads:      142
Ready:             18
Contacted:         54
Closed Won:         3
Closed Lost:       67
Cities covered:     9
Niches covered:     6
```

### Check recent searches (avoid repeating)
```bash
python main.py --search-log
```
Output:
```
2026-05-14  Scottsdale, AZ    nail salon          13 results
2026-05-13  Naples, FL        landscaping         11 results
2026-05-12  Greenwich, CT     hair salon          15 results
```

### Re-run enrichment on leads that had no contact found
Occasionally re-try leads where email and Instagram were both not found — sometimes a business adds contact info later:
```bash
python main.py --stage enrich --retry-empty
```

### Reset a lead's status (if you made a mistake)
Open the dashboard → find the lead → change the status dropdown. Changes save instantly.

---

## Outreach Messages Reference

### Email
**Subject:** `Website idea for [Business Name]`

**Body:**
```
Hi [Business Name] team,

I came across your business on Google — great reviews.

I build clean, modern websites for local businesses in [City]. I'd love to 
put together a free mockup for [Business Name] so you can see exactly what 
it'd look like before deciding anything.

No cost, no commitment — just a look.

Interested?

[Your Name]
```

### Instagram DM
```
Hey [Business Name]! Found you on Google — love the reviews. I build 
websites for local businesses and would love to make a free mockup for 
you. No commitment, just a look. Interested?
```

Both are pre-generated and ready to copy from the dashboard. You never need to type them manually.

---

## Troubleshooting

### "Places API error: REQUEST_DENIED"
→ Your API key is wrong or the Places API isn't enabled. Re-check Step 2 of setup.

### "0 new leads found" every run
→ Either the city+niche combo was already searched (check `--search-log`) or all results are chains. Try a different niche or nearby city.

### Email found rate is very low (<30%)
→ Normal for some niches like landscaping where owners don't publish emails. Prioritise Instagram DM for those leads. It's equally effective.

### "googlesearch rate limit" error
→ You're running enrichment too fast. Add `time.sleep(3)` in `enrich.py` between Instagram lookups. Google's public search blocks rapid automated queries.

### Streamlit won't open
→ Make sure you're in the `lead-pipeline/` directory when running the command. If port is busy: `streamlit run dashboard.py --server.port 8502`

---

## Weekly Review (10 minutes, every Friday)

1. Open dashboard → Stats view
2. Note your email found rate and Instagram found rate
3. Check Contacted leads — anything 14+ days old with no reply → Closed Lost
4. Count Closed Won leads this week — this is your conversion metric
5. If Closed Won = 0 after 4 weeks: review your message template or try a different niche

---

## Quick Reference — All Commands

```bash
# First time only
python main.py --init

# Run full pipeline (most common)
python main.py --city "City, State" --niche "niche" --limit 15

# Run discovery only
python main.py --city "City, State" --niche "niche" --limit 15 --stage discover

# Run enrichment only (on already-discovered leads)
python main.py --stage enrich

# Retry enrichment on leads with no contact found
python main.py --stage enrich --retry-empty

# Generate messages for enriched leads (if you ran stages separately)
python main.py --stage messages

# View stats
python main.py --stats

# View search history
python main.py --search-log

# Open dashboard
streamlit run dashboard.py

# Open dashboard on different port
streamlit run dashboard.py --server.port 8502
```
