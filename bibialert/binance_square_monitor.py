"""
BINALERT - Binance Square Monitor
Fetches Binance official announcements via their public RSS/blog feed.

Note: Binance's internal JSON API (bapi) now requires auth (403).
      We use their public blog RSS feed instead — no credentials needed.
"""

import aiohttp
import xml.etree.ElementTree as ET
from typing import List, Dict
from datetime import datetime

# Binance public RSS / announcement feeds (no auth required)
BINANCE_RSS_FEEDS = [
    "https://www.binance.com/en/support/announcement/rss",   # official announcement RSS
    "https://www.binance.com/feed/en/news",                  # Binance news
]

# Supplementary: CoinTelegraph Binance tag
SUPPLEMENTARY_FEEDS = [
    "https://cointelegraph.com/rss/tag/binance",
]

ANNOUNCEMENT_KEYWORDS = [
    "airdrop", "campaign", "competition", "giveaway",
    "earn", "reward", "megadrop", "launchpool", "learn",
    "bounty", "prize", "voucher", "listing", "trade and",
    "trading comp", "stake", "win",
]


class BinanceSquareMonitor:
    """Fetches Binance announcements from public RSS feeds — no credentials needed."""

    async def fetch(self) -> List[Dict]:
        posts = []
        # 1. Fetch from official profile directly (BAPI)
        profile_posts = await self.fetch_from_profile("binance_square_official")
        posts.extend(profile_posts)
        
        # 2. Add RSS feeds for broader coverage
        posts.extend(await self._fetch_rss(BINANCE_RSS_FEEDS, "binance_square"))
        posts.extend(await self._fetch_rss(SUPPLEMENTARY_FEEDS, "binance_square"))
        
        # Deduplicate by link
        seen = set()
        unique_posts = []
        for p in posts:
            if p['link'] not in seen:
                seen.add(p['link'])
                unique_posts.append(p)
                
        print(f"  📡 Binance Square: {len(unique_posts)} posts collected (Profile + RSS)")
        return unique_posts

    async def fetch_from_profile(self, username: str) -> List[Dict]:
        """Fetches posts from a specific Binance Square profile using internal BAPI."""
        results = []
        try:
            async with aiohttp.ClientSession() as session:
                # 1. Get squareUid from username
                profile_url = "https://www.binance.com/bapi/composite/v3/friendly/pgc/user/client"
                async with session.post(profile_url, json={"username": username}) as resp:
                    if resp.status != 200:
                        return []
                    profile_data = await resp.json()
                    uid = profile_data.get("data", {}).get("squareUid")
                    if not uid:
                        return []

                # 2. Query contents
                content_url = f"https://www.binance.com/bapi/composite/v2/friendly/pgc/content/queryUserProfilePageContentsWithFilter?targetSquareUid={uid}&timeOffset=-1&filterType=ALL"
                async with session.get(content_url) as resp:
                    if resp.status != 200:
                        return []
                    data = await resp.json()
                    raw_items = data.get("data", []) or []
                    
                    for item in raw_items:
                        # Extract title and text
                        content_json = item.get("content", "{}")
                        import json
                        try:
                            content_data = json.loads(content_json)
                            # Binance Square content JSON usually has a "title" and blocks of text
                            title = item.get("title") or content_data.get("title") or "Binance Square Update"
                            text = ""
                            for block in content_data.get("blocks", []):
                                text += block.get("text", "") + " "
                            
                            results.append({
                                "platform": "binance_square",
                                "title": title.strip(),
                                "text": text.strip() or title.strip(),
                                "link": f"https://www.binance.com/en/square/post/{item.get('contentId')}",
                                "timestamp": datetime.fromtimestamp(item.get("publishTime", 0)/1000).isoformat(),
                                "project_name": "Binance",
                            })
                        except:
                            continue
        except Exception as e:
            print(f"  ❌ Binance Square profile fetch error: {e}")
        return results

    async def _fetch_rss(self, feeds: list, platform: str) -> List[Dict]:
        results = []
        async with aiohttp.ClientSession() as session:
            for feed_url in feeds:
                try:
                    async with session.get(
                        feed_url,
                        headers={
                            "User-Agent": "BINALERT/1.0",
                            "Accept": "application/rss+xml, application/xml, text/xml",
                        },
                        timeout=aiohttp.ClientTimeout(total=10),
                    ) as resp:
                        if resp.status == 200:
                            xml_content = await resp.text()
                            parsed = self._parse_rss(xml_content, platform)
                            results.extend(parsed)
                        else:
                            print(f"  Binance RSS {feed_url}: HTTP {resp.status}")
                except Exception as e:
                    print(f"  Binance RSS {feed_url}: {e}")
        return results

    def _parse_rss(self, xml_str: str, platform: str) -> List[Dict]:
        posts = []
        try:
            root = ET.fromstring(xml_str)
            channel = root.find("channel")
            items = channel.findall("item") if channel else root.findall(".//item")
            for item in items[:20]:
                title = item.findtext("title", "")
                desc = item.findtext("description", "")
                link = item.findtext("link", "")
                pub_date = item.findtext("pubDate", "")
                combined = (title + " " + desc).lower()
                if not any(kw in combined for kw in ANNOUNCEMENT_KEYWORDS):
                    continue
                posts.append({
                    "platform": platform,
                    "title": title,
                    "text": desc[:500],
                    "link": link,
                    "timestamp": pub_date or datetime.utcnow().isoformat(),
                    "project_name": "Binance",
                })
        except Exception as e:
            print(f"  Binance RSS parse error: {e}")
        return posts


if __name__ == "__main__":
    import asyncio
    posts = asyncio.run(BinanceSquareMonitor().fetch())
    print(f"\n✅ Total Binance Square posts: {len(posts)}")
    for p in posts[:5]:
        print(f"  {p['title'][:80]}")
        print(f"  {p['link']}")
