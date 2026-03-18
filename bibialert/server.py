"""
BINALERT - Localhost Server
Run: python server.py
Then open: http://localhost:8000
"""

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from typing import Optional
import asyncio
import os
import re
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# ─── Monitor Imports ───
from binance_square_monitor import BinanceSquareMonitor
from discord_monitor import DiscordMonitor
from x_monitor import XMonitor
from news_monitor import NewsMonitor
from youtube_monitor import YoutubeMonitor

# ─── In-memory database ───
opportunities_db = []
youtube_db = []

# Track which platforms contributed data this scan
platform_status = {
    "telegram":       {"active": False, "last_count": 0},
    "binance_square": {"active": False, "last_count": 0},
    "discord":        {"active": False, "last_count": 0},
    "twitter":        {"active": False, "last_count": 0},
    "news":           {"active": False, "last_count": 0},
    "youtube":        {"active": False, "last_count": 0},
}

# ─── Text Processing Helpers ───
KEYWORDS = [
    "airdrop", "earn", "reward", "campaign", "giveaway",
    "competition", "free", "launchpool", "megadrop", "quest",
    "prize", "bounty", "token", "learn", "voucher", "trading comp"
]

CATEGORY_MAP = {
    "launchpool":   ["launchpool", "launchpad", "megadrop", "stake bnb", "farm"],
    "competitions": ["trading competition", "prize pool", "leaderboard", "trade and share",
                     "share $", "share a total", "trading comp", "compete"],
    "airdrop":      ["airdrop", "snapshot", "token distribution", "claim", "eligible users will",
                     "grab a share", "voucher prize pool", "token voucher"],
    "learn-earn":   ["learn & earn", "learn and earn", "quiz", "educational", "apr", "flexible product",
                     "simple earn", "earn up to"],
    "giveaways":    ["giveaway", "win ", "raffle", "lucky draw", "reward pool", "prize"],
    "bounty":       ["bounty", "testnet", "bug bounty"],
}


def detect_category(text: str) -> str:
    text_lower = text.lower()
    for cat, patterns in CATEGORY_MAP.items():
        if any(p in text_lower for p in patterns):
            return cat
    return "general"


def extract_reward(text: str) -> str:
    patterns = [
        r"\$[\d,]+(?:K|M)?",
        r"[\d,]+\s*(?:USDT|BTC|BNB|ETH|NIGHT|TOKEN|RLUSD|USDC)",
        r"[\d,]+(?:,\d{3})*\s*(?:tokens|points|rewards)",
    ]
    for p in patterns:
        m = re.search(p, text, re.IGNORECASE)
        if m:
            return m.group(0).strip()
    return "See link"


def score_opportunity(opp: dict) -> int:
    score = 50
    reward = opp.get("reward", "")
    nums = re.findall(r"[\d]+", reward.replace(",", ""))
    if nums:
        amount = int(nums[0])
        if "K" in reward.upper() or "M" in reward.upper() or amount > 10000:
            score += 30
        elif amount > 1000:
            score += 20
        elif amount > 100:
            score += 10
    platform = opp.get("platform", "")
    if platform in ("binance_announcements", "binance_square"):
        score += 15
    elif platform == "reddit":
        score += int(min(opp.get("upvotes", 0) / 10, 10))  # up to +10 from upvotes
    cat_bonus = {"launchpool": 15, "airdrop": 12, "competitions": 10, "learn-earn": 8}
    score += cat_bonus.get(opp.get("category", ""), 0)
    return min(100, score)


def posts_to_opportunities(posts: list, id_start: int = 0) -> list:
    """Convert raw monitor posts into structured opportunity dicts."""
    results = []
    seen_links = set()
    for i, post in enumerate(posts):
        text = (post.get("text", "") + " " + post.get("title", "")).strip()
        if not text:
            continue
        link = post.get("link", "")
        if link in seen_links:
            continue
        seen_links.add(link)

        if not any(kw in text.lower() for kw in KEYWORDS):
            continue

        category = detect_category(text)
        reward = extract_reward(text)
        title = post.get("title") or text.split("\n")[0].replace("**", "").strip()[:100]

        difficulty = "Easy"
        text_lower = text.lower()
        if any(w in text_lower for w in ["trade", "volume", "competition", "futures"]):
            difficulty = "Hard"
        elif any(w in text_lower for w in ["quiz", "learn", "kyc", "video"]):
            difficulty = "Medium"

        opp = {
            "id": id_start + len(results) + 1,
            "title": title,
            "platform": post.get("platform", "unknown"),
            "category": category,
            "reward": reward,
            "deadline": "See link",
            "difficulty": difficulty,
            "link": link,
            "project_name": post.get("project_name", ""),
            "score": 0,
            "is_trending": False,
            "timestamp": post.get("timestamp", datetime.utcnow().isoformat()),
            "upvotes": post.get("upvotes", 0),
            "raw_text": text[:300],
        }
        opp["score"] = score_opportunity(opp)
        opp["is_trending"] = opp["score"] >= 80
        results.append(opp)
    
    # Also include YouTube videos as opportunities if they have keywords
    for post in [p for p in posts if p.get("platform") == "youtube"]:
        text = post.get("title", "")
        if any(kw in text.lower() for kw in KEYWORDS):
            category = detect_category(text)
            opp = {
                "id": id_start + len(results) + 1,
                "title": text,
                "platform": "youtube",
                "category": category,
                "reward": "See video",
                "deadline": "See video",
                "difficulty": "Medium" if "learn" in text.lower() else "Easy",
                "link": post.get("link"),
                "project_name": "Binance",
                "score": 70 if category == "learn-earn" else 60,
                "is_trending": False,
                "timestamp": post.get("timestamp"),
                "raw_text": text
            }
            results.append(opp)
            
    return results


# ─── Telegram Scanner ───
async def scan_telegram() -> list:
    api_id = os.getenv("TELEGRAM_API_ID", "")
    api_hash = os.getenv("TELEGRAM_API_HASH", "")

    if not api_id or not api_hash:
        print("  ⚠️  Telegram: TELEGRAM_API_ID / TELEGRAM_API_HASH not set — skipping")
        return []

    try:
        from telethon import TelegramClient
    except ImportError:
        print("  ⚠️  Telethon not installed — run: pip install telethon")
        return []

    TARGET_CHANNELS = [
        "binance_announcements",
        "binanceexchange",
        "BinanceNewsChannel",
        "binancesignals",
    ]

    print("  📡 Scanning Telegram channels...")
    client = TelegramClient("binalert_scanner", int(api_id), api_hash)
    await client.start()

    posts = []
    seen_links = set()

    for channel in TARGET_CHANNELS:
        try:
            async for msg in client.iter_messages(channel, limit=30):
                if not msg.text:
                    continue
                if not any(kw in msg.text.lower() for kw in KEYWORDS):
                    continue
                link = f"https://t.me/{channel}/{msg.id}"
                if link in seen_links:
                    continue
                seen_links.add(link)
                posts.append({
                    "platform": "telegram",
                    "text": msg.text,
                    "link": link,
                    "timestamp": msg.date.isoformat(),
                    "project_name": "Binance",
                })
        except Exception as e:
            print(f"  ⚠️  Telegram @{channel}: {e}")

    await client.disconnect()
    print(f"  ✅ Telegram: {len(posts)} raw posts collected")
    return posts


# ─── Full Scan ───
async def run_full_scan():
    global opportunities_db, youtube_db, platform_status

    print("\n🔍 Starting full platform scan...")

    # Run all monitors in parallel
    results = await asyncio.gather(
        scan_telegram(),
        BinanceSquareMonitor().fetch(),
        DiscordMonitor().fetch(),
        XMonitor().fetch(),
        NewsMonitor().fetch(),
        YoutubeMonitor().fetch(),
        return_exceptions=True,
    )

    platform_keys = ["telegram", "binance_square", "discord", "twitter", "news", "youtube"]
    all_posts = []

    for key, result in zip(platform_keys, results):
        if isinstance(result, Exception):
            print(f"  ❌ {key} scan failed: {result}")
            platform_status[key] = {"active": False, "last_count": 0}
        else:
            count = len(result)
            platform_status[key] = {"active": count > 0, "last_count": count}
            all_posts.extend(result)

    # Convert to structured opportunities, deduplicate
    new_opps = posts_to_opportunities([p for p in all_posts if p.get("platform") != "youtube"])
    new_opps.sort(key=lambda x: x["score"], reverse=True)
    opportunities_db = new_opps
    
    # Store YouTube separately for the specialized section
    youtube_db = [p for p in all_posts if p.get("platform") == "youtube"]

    active_platforms = [k for k, v in platform_status.items() if v["active"]]
    print(f"\n✅ Scan complete! {len(opportunities_db)} opportunities from: {', '.join(active_platforms) or 'none'}\n")


# ─── FastAPI App ───
app = FastAPI(title="BINALERT API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup():
    print("\n🚨 BINALERT Server Starting...")
    await run_full_scan()
    print("🌐 Dashboard: http://localhost:8000\n")


@app.get("/", response_class=HTMLResponse)
async def dashboard():
    with open("dashboard.html", "r", encoding="utf-8") as f:
        return f.read()


@app.get("/api/opportunities")
async def get_opportunities(
    category: Optional[str] = None,
    platform: Optional[str] = None,
    limit: int = Query(default=50, le=100),
):
    data = opportunities_db
    if category and category != "all":
        data = [o for o in data if o.get("category") == category]
    if platform:
        data = [o for o in data if o.get("platform") == platform]
    return data[:limit]


@app.get("/api/opportunities/top")
async def get_top(n: int = 5):
    return sorted(opportunities_db, key=lambda x: x["score"], reverse=True)[:n]


@app.get("/api/opportunities/trending")
async def get_trending():
    return [o for o in opportunities_db if o.get("is_trending")]


@app.get("/api/opportunities/search")
async def search(q: str):
    q = q.lower()
    return [o for o in opportunities_db if q in (o["title"] + o.get("raw_text", "")).lower()]


@app.get("/api/stats")
async def stats():
    return {
        "total": len(opportunities_db),
        "active": len(opportunities_db),
        "trending": len([o for o in opportunities_db if o.get("is_trending")]),
        "platforms": 6,
    }


@app.get("/api/status")
async def get_platform_status():
    """Returns which platforms are active and how many posts each contributed."""
    return {
        "platforms": platform_status,
        "total_opportunities": len(opportunities_db),
        "youtube_latest": youtube_db[0] if youtube_db else None,
        "youtube_count": len(youtube_db),
        "last_scan": datetime.utcnow().isoformat(),
    }


@app.get("/api/youtube/all")
async def get_youtube_all():
    return youtube_db


@app.get("/api/youtube/latest")
async def get_youtube_latest():
    return youtube_db[0] if youtube_db else None


@app.post("/api/scan")
async def trigger_scan():
    await run_full_scan()
    return {
        "status": "done",
        "total": len(opportunities_db),
        "platforms": platform_status,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=False)
