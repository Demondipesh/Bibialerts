"""
BINALERT - News / Blog Monitor
Uses RSS feeds from major crypto news sites.
"""

import aiohttp
from typing import List, Dict
from datetime import datetime
import xml.etree.ElementTree as ET


RSS_FEEDS = [
    "https://www.binance.com/feed/en/blog",
    "https://cointelegraph.com/rss",
    "https://cryptonews.com/news/feed/",
    "https://decrypt.co/feed",
    "https://www.coindesk.com/arc/outboundfeeds/rss/",
]

OPPORTUNITY_KEYWORDS = [
    "airdrop", "giveaway", "earn", "campaign",
    "reward", "competition", "free", "launchpool", "megadrop",
    "bounty", "trading comp", "prize pool",
]


class NewsMonitor:
    async def fetch(self) -> List[Dict]:
        posts = []
        async with aiohttp.ClientSession() as session:
            for feed_url in RSS_FEEDS:
                try:
                    async with session.get(
                        feed_url,
                        headers={"User-Agent": "BINALERT/1.0"},
                        timeout=aiohttp.ClientTimeout(total=8),
                    ) as resp:
                        if resp.status == 200:
                            xml_content = await resp.text()
                            feed_posts = self._parse_rss(xml_content, feed_url)
                            posts.extend(feed_posts)
                        else:
                            print(f"  News RSS {feed_url}: HTTP {resp.status}")
                except Exception as e:
                    print(f"  News RSS {feed_url} error: {e}")

        # Filter to only opportunity-relevant articles
        filtered = [
            p for p in posts
            if any(kw in (p.get("title", "") + p.get("text", "")).lower() for kw in OPPORTUNITY_KEYWORDS)
        ]
        print(f"  📡 News RSS: found {len(filtered)} relevant articles")
        return filtered

    def _parse_rss(self, xml_str: str, source_url: str) -> List[Dict]:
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
                posts.append({
                    "platform": "news",
                    "title": title,
                    "text": desc[:500],
                    "link": link,
                    "timestamp": pub_date or datetime.utcnow().isoformat(),
                })
        except Exception as e:
            print(f"  RSS parse error ({source_url}): {e}")
        return posts


if __name__ == "__main__":
    import asyncio
    posts = asyncio.run(NewsMonitor().fetch())
    print(f"\n✅ Total news posts: {len(posts)}")
    for p in posts[:5]:
        print(f"  {p['title'][:80]}")
        print(f"  {p['link']}")
