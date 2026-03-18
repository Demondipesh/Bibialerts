"""
BINALERT - Telegram Monitor
Fetches recent posts from public Binance Telegram channels.
"""

import os
import asyncio
from typing import List, Dict
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

TARGET_CHANNELS = [
    "binance_announcements",
    "binanceexchange",
    "BinanceNewsChannel",
    "binancesignals",
    "czbinance",
]


async def fetch_channels():
    api_id = os.getenv("TELEGRAM_API_ID", "")
    api_hash = os.getenv("TELEGRAM_API_HASH", "")

    if not api_id or not api_hash:
        print("❌ TELEGRAM_API_ID or TELEGRAM_API_HASH missing in .env file!")
        print("   Open your .env file and make sure both keys are filled in.")
        return

    try:
        from telethon import TelegramClient
    except ImportError:
        print("❌ Telethon not installed. Run: pip install telethon")
        return

    print("🔗 Connecting to Telegram...")
    print("   (First time? It will ask for your phone number + OTP code)\n")

    client = TelegramClient("binalert_scanner", int(api_id), api_hash)
    await client.start()

    print("✅ Connected to Telegram!\n")
    print("📡 Scanning Binance channels...\n")
    print("=" * 60)

    total = 0
    for channel in TARGET_CHANNELS:
        print(f"\n📢 Channel: @{channel}")
        print("-" * 40)
        count = 0
        try:
            async for msg in client.iter_messages(channel, limit=10):
                if not msg.text:
                    continue
                # Only show messages with opportunity keywords
                keywords = ["airdrop","earn","reward","campaign","giveaway",
                           "competition","free","launchpool","megadrop","quest"]
                text_lower = msg.text.lower()
                if any(kw in text_lower for kw in keywords):
                    print(f"  🎯 [{msg.date.strftime('%Y-%m-%d')}]")
                    print(f"     {msg.text[:200]}...")
                    print(f"     Link: https://t.me/{channel}/{msg.id}")
                    print()
                    count += 1
                    total += 1
            if count == 0:
                print("  No opportunity posts found in latest 10 messages.")
        except Exception as e:
            print(f"  ⚠️  Could not read @{channel}: {e}")

    print("=" * 60)
    print(f"\n✅ Scan complete! Found {total} opportunity posts.")
    print("   Run python server.py to start the full API.\n")

    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(fetch_channels())
