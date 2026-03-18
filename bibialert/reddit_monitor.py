"""
BINALERT - Reddit Monitor
Fetches posts from crypto subreddits.

Strategy:
  Primary  — Reddit public JSON endpoint (no credentials needed)
  Secondary — PRAW (Reddit official API) when REDDIT_CLIENT_ID is configured
"""

import os
import aiohttp
from typing import List, Dict
from datetime import datetime


SUBREDDITS = [
    "binance",
    "CryptoAirdrop",
    "Airdrops",
    "CryptoCurrency",
    "BinanceSmartChain",
]

OPPORTUNITY_KEYWORDS = [
    "airdrop", "earn", "reward", "campaign", "giveaway",
    "competition", "free", "launchpool", "megadrop", "quest",
    "prize", "bounty", "token voucher", "learn and earn",
]

HEADERS = {
    "User-Agent": "BINALERT/1.0 (crypto opportunity scanner; contact: binalertbot)",
    "Accept": "application/json",
}


class RedditMonitor:
    def __init__(self):
        self.client_id = os.getenv("REDDIT_CLIENT_ID", "")
        self.client_secret = os.getenv("REDDIT_CLIENT_SECRET", "")
        self.user_agent = "BINALERT/1.0 by /u/binalertbot"

    async def fetch(self) -> List[Dict]:
        """Fetch real posts. Try PRAW if credentials available, else use public JSON endpoint."""
        if self.client_id and self.client_secret:
            result = await self._fetch_praw()
            if result:
                return result

        # Always available: no credentials required
        return await self._fetch_public_json()

    async def _fetch_public_json(self) -> List[Dict]:
        """Fetch from Reddit's public JSON API — no authentication needed."""
        posts = []
        async with aiohttp.ClientSession(headers=HEADERS) as session:
            for sub in SUBREDDITS:
                try:
                    url = f"https://www.reddit.com/r/{sub}/new.json?limit=25&raw_json=1"
                    async with session.get(
                        url,
                        timeout=aiohttp.ClientTimeout(total=8),
                    ) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            children = data.get("data", {}).get("children", [])
                            for child in children:
                                post = child.get("data", {})
                                title = post.get("title", "")
                                text = post.get("selftext", "")
                                combined = (title + " " + text).lower()

                                if not any(kw in combined for kw in OPPORTUNITY_KEYWORDS):
                                    continue
                                if post.get("is_self") is False and not text:
                                    text = title  # link posts: use title as text

                                posts.append({
                                    "platform": "reddit",
                                    "title": title,
                                    "text": text[:1000],
                                    "link": f"https://reddit.com{post.get('permalink', '')}",
                                    "timestamp": datetime.utcfromtimestamp(
                                        post.get("created_utc", 0)
                                    ).isoformat(),
                                    "upvotes": post.get("score", 0),
                                })
                        elif resp.status == 429:
                            print(f"  Reddit rate-limited on r/{sub} — skipping")
                        else:
                            print(f"  Reddit r/{sub}: HTTP {resp.status}")
                except Exception as e:
                    print(f"  Reddit r/{sub} error: {e}")

        print(f"  📡 Reddit: found {len(posts)} opportunity posts (public JSON)")
        return posts

    async def _fetch_praw(self) -> List[Dict]:
        """Authenticated PRAW fetch — higher rate limits."""
        try:
            import praw
        except ImportError:
            print("  ⚠️  PRAW not installed — using public Reddit JSON endpoint")
            return []

        try:
            reddit = praw.Reddit(
                client_id=self.client_id,
                client_secret=self.client_secret,
                user_agent=self.user_agent,
            )
            posts = []
            for sub_name in SUBREDDITS:
                try:
                    subreddit = reddit.subreddit(sub_name)
                    for post in subreddit.new(limit=25):
                        combined = (post.title + " " + post.selftext).lower()
                        if not any(kw in combined for kw in OPPORTUNITY_KEYWORDS):
                            continue
                        posts.append({
                            "platform": "reddit",
                            "title": post.title,
                            "text": post.selftext[:1000],
                            "link": f"https://reddit.com{post.permalink}",
                            "timestamp": datetime.utcfromtimestamp(post.created_utc).isoformat(),
                            "upvotes": post.score,
                        })
                except Exception as e:
                    print(f"  PRAW r/{sub_name} error: {e}")
            print(f"  📡 Reddit (PRAW): found {len(posts)} opportunity posts")
            return posts
        except Exception as e:
            print(f"  ⚠️  PRAW init failed: {e} — falling back to public JSON")
            return []


if __name__ == "__main__":
    import asyncio
    posts = asyncio.run(RedditMonitor().fetch())
    print(f"\n✅ Total Reddit posts: {len(posts)}")
    for p in posts[:5]:
        print(f"  [{p['upvotes']}↑] {p['title'][:80]}")
        print(f"       {p['link']}")
