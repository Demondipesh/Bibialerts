"""
BINALERT - Automated Scanner Scheduler
Run this alongside the FastAPI server to enable automatic periodic scanning.

Usage:
    python backend/scheduler.py
"""

import asyncio
import aiohttp
import os
from datetime import datetime

API_BASE = os.getenv("BINALERT_API_URL", "http://localhost:8000")
SCAN_INTERVAL = int(os.getenv("SCAN_INTERVAL_MINUTES", "30")) * 60


async def run_scan():
    print(f"\n[{datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}] ⚡ BINALERT Auto-Scan triggered...")
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(f"{API_BASE}/scan", timeout=aiohttp.ClientTimeout(total=120)) as resp:
                result = await resp.json()
                print(
                    f"  ✅ Scanned: {result.get('scanned', 0)} posts | "
                    f"Detected: {result.get('detected', 0)} | "
                    f"New: {result.get('new', 0)}"
                )
    except Exception as e:
        print(f"  ❌ Scan error: {e}")


async def main():
    print(f"🤖 BINALERT Scheduler started — scanning every {SCAN_INTERVAL//60} minutes")
    while True:
        await run_scan()
        print(f"  💤 Next scan in {SCAN_INTERVAL//60} minutes...")
        await asyncio.sleep(SCAN_INTERVAL)


if __name__ == "__main__":
    asyncio.run(main())
