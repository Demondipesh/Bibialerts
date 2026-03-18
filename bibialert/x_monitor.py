"""
BINALERT - X (Twitter) Monitor
Uses Twitter API v2 to search for crypto opportunity tweets.

NOTE: Tweet search requires a PAID X/Twitter API subscription.
  - Free tier: no search access
  - Basic tier ($100/mo): 10,000 tweet reads/month, 7-day search
  - Sign up at: https://developer.twitter.com/en/portal/dashboard

When TWITTER_BEARER_TOKEN is not set, this monitor fetches Binance's
official blog/announcement RSS feed as a fallback source tagged 'twitter'.
"""

import os
import aiohttp
import xml.etree.ElementTree as ET
from typing import List, Dict
from datetime import datetime, timedelta


OPPORTUNITY_KEYWORDS = [
    "airdrop", "earn", "reward", "campaign", "giveaway",
    "competition", "free", "launchpool", "megadrop", "quest",
    "prize", "bounty", "learn and earn", "trading competition",
]

# Twitter v2 search queries (used when Bearer Token is available)
SEARCH_QUERIES = [
    "binance airdrop",
    "binance campaign earn",
    "binance trading competition reward",
    "crypto giveaway -filter:retweets",
    "binance megadrop",
]

# Public RSS fallback — Binance & CoinTelegraph crypto opportunity news
FALLBACK_RSS_FEEDS = [
    "https://cointelegraph.com/rss/category/market-analysis",
    "https://cryptonews.com/news/feed/",
    "https://coinjournal.net/feed/",
]


class XMonitor:
    def __init__(self):
        self.bearer_token = os.getenv("TWITTER_BEARER_TOKEN", "")

    async def fetch(self) -> List[Dict]:
        if self.bearer_token:
            result = await self._fetch_twitter_api()
            if result:
                return result

        # Fallback: Binance RSS as a free alternative source
        print(
            "  ℹ️  X/Twitter: TWITTER_BEARER_TOKEN not set (requires paid Basic tier).\n"
            "     Using crypto RSS feeds as fallback source — tagged as 'twitter'."
        )
        return await self._fetch_rss_fallback()

    async def _fetch_twitter_api(self) -> List[Dict]:
        """Fetch using Twitter v2 API (requires paid Basic tier)."""
        try:
            import tweepy
        except ImportError:
            print("  ⚠️  Tweepy not installed — run: pip install tweepy")
            return []

        client = tweepy.Client(bearer_token=self.bearer_token)
        posts = []
        since = (datetime.utcnow() - timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")

        for query in SEARCH_QUERIES[:3]:  # throttle API calls
            try:
                response = client.search_recent_tweets(
                    query=query + " -is:retweet lang:en",
                    max_results=10,
                    start_time=since,
                    tweet_fields=["created_at", "author_id", "text"],
                )
                if response.data:
                    for tweet in response.data:
                        text_lower = tweet.text.lower()
                        if not any(kw in text_lower for kw in OPPORTUNITY_KEYWORDS):
                            continue
                        posts.append({
                            "platform": "twitter",
                            "text": tweet.text,
                            "link": f"https://twitter.com/i/web/status/{tweet.id}",
                            "timestamp": tweet.created_at.isoformat() if tweet.created_at else datetime.utcnow().isoformat(),
                        })
            except Exception as e:
                err = str(e)
                if "403" in err or "401" in err:
                    print(f"  ❌ Twitter API: Access denied — Basic tier ($100/mo) required for search. Error: {e}")
                else:
                    print(f"  Twitter query '{query}' error: {e}")

        print(f"  📡 X/Twitter API: found {len(posts)} posts")
        return posts

    async def _fetch_rss_fallback(self) -> List[Dict]:
        """Fetch crypto news from RSS feeds as a free fallback, tagged as 'twitter'."""
        posts = []
        async with aiohttp.ClientSession() as session:
            for feed_url in FALLBACK_RSS_FEEDS:
                try:
                    async with session.get(
                        feed_url,
                        headers={"User-Agent": "BINALERT/1.0"},
                        timeout=aiohttp.ClientTimeout(total=8),
                    ) as resp:
                        if resp.status == 200:
                            xml_content = await resp.text()
                            feed_posts = self._parse_rss(xml_content)
                            posts.extend(feed_posts)
                except Exception as e:
                    print(f"  RSS fallback {feed_url} error: {e}")

        print(f"  📡 X/Twitter (RSS fallback): found {len(posts)} relevant posts")
        return posts

    def _parse_rss(self, xml_str: str) -> List[Dict]:
        posts = []
        try:
            root = ET.fromstring(xml_str)
            channel = root.find("channel")
            items = channel.findall("item") if channel else root.findall(".//item")
            for item in items[:15]:
                title = item.findtext("title", "")
                desc = item.findtext("description", "")
                link = item.findtext("link", "")
                pub_date = item.findtext("pubDate", "")
                combined = (title + " " + desc).lower()
                if not any(kw in combined for kw in OPPORTUNITY_KEYWORDS):
                    continue
                posts.append({
                    "platform": "twitter",
                    "title": title,
                    "text": desc[:1000],
                    "link": link,
                    "timestamp": pub_date or datetime.utcnow().isoformat(),
                })
        except Exception as e:
            print(f"  RSS parse error: {e}")
        return posts


if __name__ == "__main__":
    import asyncio
    posts = asyncio.run(XMonitor().fetch())
    print(f"\n✅ Total X/Twitter posts: {len(posts)}")
    for p in posts[:5]:
        title_or_text = p.get("title") or p.get("text", "")
        print(f"  {title_or_text[:80]}")
        print(f"  {p['link']}")
