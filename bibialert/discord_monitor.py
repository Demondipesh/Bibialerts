"""
BINALERT - Discord Monitor
Reads public Discord channels using a bot token.

Setup:
  1. Go to https://discord.com/developers/applications
  2. Create a new Application → Bot → copy the Bot Token
  3. Enable "Message Content Intent" under Privileged Gateway Intents
  4. Invite the bot to your server with "Read Messages" permission
  5. Copy the channel IDs you want to monitor
  6. Add to .env:
       DISCORD_BOT_TOKEN=your_token_here
       DISCORD_BINANCE_CHANNEL_ID=123456789
       DISCORD_AIRDROP_CHANNEL_ID=987654321
"""

import os
import aiohttp
from typing import List, Dict
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()


OPPORTUNITY_KEYWORDS = [
    "airdrop", "earn", "reward", "campaign", "giveaway",
    "competition", "free", "launchpool", "megadrop", "quest",
    "prize", "bounty", "learn and earn",
]


class DiscordMonitor:
    def __init__(self):
        self.bot_token = os.getenv("DISCORD_BOT_TOKEN", "")
        self.base_url = "https://discord.com/api/v10"
        # Map friendly name → channel ID from env
        self.target_channels = {
            name: cid for name, cid in {
                "binance-announcements": os.getenv("DISCORD_BINANCE_CHANNEL_ID", ""),
                "airdrops":              os.getenv("DISCORD_AIRDROP_CHANNEL_ID", ""),
                "campaigns":             os.getenv("DISCORD_CAMPAIGN_CHANNEL_ID", ""),
            }.items() if cid
        }

    async def fetch(self) -> List[Dict]:
        if not self.bot_token:
            print(
                "  ⚠️  Discord: DISCORD_BOT_TOKEN not set — skipping.\n"
                "     See discord_monitor.py for setup instructions."
            )
            return []

        if not self.target_channels:
            print(
                "  ⚠️  Discord: No channel IDs configured.\n"
                "     Set DISCORD_BINANCE_CHANNEL_ID / DISCORD_AIRDROP_CHANNEL_ID in .env"
            )
            return []

        posts = []
        headers = {"Authorization": f"Bot {self.bot_token}"}

        async with aiohttp.ClientSession(headers=headers) as session:
            for name, channel_id in self.target_channels.items():
                try:
                    async with session.get(
                        f"{self.base_url}/channels/{channel_id}/messages?limit=25",
                        timeout=aiohttp.ClientTimeout(total=8),
                    ) as resp:
                        if resp.status == 200:
                            messages = await resp.json()
                            for msg in messages:
                                content = msg.get("content", "")
                                if not content:
                                    continue
                                content_lower = content.lower()
                                if not any(kw in content_lower for kw in OPPORTUNITY_KEYWORDS):
                                    continue
                                posts.append({
                                    "platform": "discord",
                                    "text": content[:1000],
                                    "link": f"https://discord.com/channels/{channel_id}/{msg['id']}",
                                    "timestamp": msg.get("timestamp", datetime.utcnow().isoformat()),
                                })
                        elif resp.status == 401:
                            print(f"  ❌ Discord: Invalid bot token (401)")
                        elif resp.status == 403:
                            print(f"  ❌ Discord #{name}: Bot lacks permission (403). Check channel permissions.")
                        elif resp.status == 404:
                            print(f"  ❌ Discord #{name}: Channel not found (404). Check channel ID.")
                        else:
                            print(f"  Discord #{name}: HTTP {resp.status}")
                except Exception as e:
                    print(f"  Discord #{name} error: {e}")

        print(f"  📡 Discord: found {len(posts)} opportunity posts")
        return posts


if __name__ == "__main__":
    import asyncio
    posts = asyncio.run(DiscordMonitor().fetch())
    print(f"\n✅ Total Discord posts: {len(posts)}")
    for p in posts[:5]:
        print(f"  {p['text'][:80]}")
        print(f"  {p['link']}")
