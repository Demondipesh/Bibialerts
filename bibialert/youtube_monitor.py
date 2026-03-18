"""
BINALERT - YouTube Monitor
Fetches the latest videos from the Binance Youtube channel.
"""

import aiohttp
import feedparser
from typing import List, Dict
from datetime import datetime

class YoutubeMonitor:
    def __init__(self):
        # The known channel ID for Binance
        self.channel_id = "UCfYw6dhiwGBJQY_-Jcs8ozw" 

    async def fetch(self) -> List[Dict]:
        posts = []
        try:
            async with aiohttp.ClientSession() as session:
                feed_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={self.channel_id}"
                
                async with session.get(feed_url, timeout=aiohttp.ClientTimeout(total=8)) as resp:
                    if resp.status == 200:
                        feed_data = await resp.text()
                        feed = feedparser.parse(feed_data)
                        
                        for entry in feed.entries[:10]: # fetch up to 10 recent videos
                            video_id = entry.yt_videoid
                            posts.append({
                                "platform": "youtube",
                                "title": entry.title,
                                "link": entry.link,
                                "video_id": video_id,
                                "timestamp": entry.get("published", datetime.utcnow().isoformat()),
                                "thumbnail": f"https://i.ytimg.com/vi/{video_id}/maxresdefault.jpg",
                                "author": entry.author,
                                "category": "youtube"
                            })
                    else:
                        print(f"  ⚠️  YouTube: Failed to fetch feed, HTTP {resp.status}")
        except Exception as e:
            print(f"  ⚠️  YouTube error: {e}")
        
        print(f"  📡 YouTube: found {len(posts)} recent videos")
        return posts

if __name__ == "__main__":
    import asyncio
    posts = asyncio.run(YoutubeMonitor().fetch())
    for p in posts:
        print(p["title"], p["link"])
