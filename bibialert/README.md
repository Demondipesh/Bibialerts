# 🚨 BINALERT — Crypto Opportunity Alert System

BINALERT is an intelligent alert system that monitors crypto communities and platforms
to detect opportunities where users can earn free crypto: airdrops, competitions,
Learn & Earn campaigns, giveaways, launchpools, and more.

---

## 📁 Project Structure

```
binalert/
├── backend/
│   ├── server.py              # FastAPI REST API
│   ├── opportunity_detector.py  # NLP keyword detection + analysis
│   ├── ranking_engine.py       # Score 1–100 ranking logic
│   └── alert_engine.py         # Telegram / Discord / Email alerts
├── collectors/
│   ├── telegram_monitor.py     # Telethon public channel scraper
│   ├── discord_monitor.py      # Discord bot channel reader
│   ├── x_monitor.py            # Twitter API v2 search
│   ├── reddit_monitor.py       # PRAW subreddit monitor
│   ├── binance_square_monitor.py  # Binance official announcements
│   └── news_monitor.py         # RSS feed aggregator
├── database/
│   └── models.py               # SQLAlchemy ORM models
├── agent/
│   └── command_router.py       # Telegram bot command interface
├── frontend/
│   └── dashboard.html          # Interactive web dashboard
├── requirements.txt
├── .env.example
└── docker-compose.yml
```

---

## ⚙️ Quick Start (Local)

### 1. Clone and install dependencies

```bash
git clone https://github.com/yourname/binalert
cd binalert
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env and fill in your API keys
```

### 3. Start PostgreSQL

```bash
# Option A: Docker
docker run -d \
  --name binalert-db \
  -e POSTGRES_DB=binalert \
  -e POSTGRES_USER=binalert \
  -e POSTGRES_PASSWORD=password \
  -p 5432:5432 \
  postgres:15

# Option B: Local PostgreSQL
createdb binalert
```

### 4. Initialize the database

```bash
python -c "from database.models import init_db; init_db()"
```

### 5. Start the API server

```bash
uvicorn backend.server:app --reload --port 8000
```

### 6. Start the Telegram bot (separate terminal)

```bash
python agent/command_router.py
```

### 7. Open the dashboard

Open `frontend/dashboard.html` directly in your browser, or serve it:

```bash
cd frontend && python -m http.server 3000
# Then open http://localhost:3000/dashboard.html
```

---

## 🐳 Docker Compose (Recommended)

```bash
cp .env.example .env
# Fill in your keys in .env

docker-compose up --build
```

Services:
- API → http://localhost:8000
- Dashboard → http://localhost:3000
- PostgreSQL → localhost:5432

---

## 🔑 API Keys Required

| Service | Where to get | Used for |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | @BotFather on Telegram | Bot commands + alerts |
| `TELEGRAM_API_ID/HASH` | my.telegram.org | Channel monitoring |
| `DISCORD_BOT_TOKEN` | discord.com/developers | Channel reading |
| `DISCORD_WEBHOOK_URL` | Server Settings → Integrations | Alert posting |
| `REDDIT_CLIENT_ID/SECRET` | reddit.com/prefs/apps | Subreddit monitoring |
| `TWITTER_BEARER_TOKEN` | developer.twitter.com | Tweet search |
| SMTP credentials | Gmail App Password | Email alerts |

---

## 🤖 Telegram Bot Commands

| Command | Description |
|---|---|
| `/start` | Welcome screen with quick buttons |
| `/help` | List all commands |
| `/latest` | 5 most recent opportunities |
| `/top` | Top 5 by score |
| `/airdrops` | Active airdrops only |
| `/binance` | Binance-specific events |
| `/competitions` | Trading competitions |
| `/trending` | 🔥 Trending (score ≥ 85) |
| `/search BNB` | Search by keyword |
| `/scan` | Trigger a manual platform scan |
| `/stats` | System statistics |

---

## 📡 API Endpoints

```
GET  /                          System status
GET  /opportunities             All opportunities (filterable)
GET  /opportunities/top?n=5     Top N by score
GET  /opportunities/trending    Trending opportunities
GET  /opportunities/search?q=   Keyword search
GET  /opportunities/{category}  By category
GET  /stats                     Summary statistics
POST /scan                      Trigger manual scan
```

---

## 🔄 Automated Scanning

Set up a cron job to scan every 30 minutes:

```bash
# crontab -e
*/30 * * * * curl -s -X POST http://localhost:8000/scan >> /var/log/binalert.log
```

Or use the built-in scheduler (add to `server.py` startup):

```python
from apscheduler.schedulers.asyncio import AsyncIOScheduler

scheduler = AsyncIOScheduler()
scheduler.add_job(trigger_scan_job, 'interval', minutes=30)
scheduler.start()
```

---

## 🚀 Deployment

### Railway / Render (Recommended for beginners)

1. Push to GitHub
2. Connect repo to Railway or Render
3. Add environment variables in dashboard
4. Deploy — done!

### VPS (DigitalOcean / Hetzner)

```bash
# Install dependencies
sudo apt install python3-pip postgresql nginx

# Use systemd services for API + bot
# See docs/systemd/ for service files

# Nginx reverse proxy for dashboard
sudo nano /etc/nginx/sites-available/binalert
```

### Vercel (Frontend only)

The dashboard is a single HTML file — deploy to Vercel, Netlify, or GitHub Pages.
Update `API_BASE` in the JS to point to your deployed API URL.

---

## 📊 Scoring Logic

Opportunities are scored 1–100 based on:

| Factor | Weight | Notes |
|---|---|---|
| Category base score | 35% | Launchpool=90, Airdrop=85, Learn&Earn=80 |
| Reward size | 30% | $1M+ = max, scaled logarithmically |
| Source credibility | 20% | Binance official=100, Telegram=60 |
| Urgency / deadline | 15% | Hours left = max, weeks = low |

Opportunities scoring ≥ 85 are flagged as **🔥 Trending**.

---

## 📬 Alert Format

```
🚨 BINALERT 🔥 TRENDING Opportunity

📌 Binance MegaDrop: Complete Quests & Earn BNB
🏷 Category: Launchpool
💰 Reward: $10,000,000
🗓 Deadline: 7 days left
🎯 Difficulty: Easy
📊 Score: 97/100
🔗 https://binance.com/megadrop
──────────────────
#BINALERT #LAUNCHPOOL
```

---

## 🛡️ Ethics & Legal

- Only public APIs and public posts are used — no private data scraping
- No authentication bypass or session hijacking
- Rate limits respected on all platforms
- For personal and educational use
- Check each platform's ToS before commercial deployment
