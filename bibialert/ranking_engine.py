"""
BINALERT - Ranking Engine
Scores opportunities from 1 to 100 based on multiple factors.
"""

import re
from datetime import datetime, timedelta
from typing import List, Dict

PLATFORM_CREDIBILITY = {
    "binance_square": 95,
    "binance_official": 100,
    "reddit": 70,
    "twitter": 65,
    "telegram": 60,
    "discord": 62,
    "news": 80,
    "blog": 72,
    "unknown": 40,
}

CATEGORY_BASE_SCORE = {
    "launchpool": 90,
    "airdrop": 85,
    "learn-earn": 80,
    "competitions": 75,
    "bounty": 70,
    "giveaways": 60,
    "general": 50,
}


class RankingEngine:
    def rank(self, opportunities: List[Dict]) -> List[Dict]:
        scored = []
        for opp in opportunities:
            opp["score"] = self._compute_score(opp)
            opp["is_trending"] = opp["score"] >= 85
            scored.append(opp)
        return sorted(scored, key=lambda x: x["score"], reverse=True)

    def _compute_score(self, opp: Dict) -> int:
        score = 0

        # 1. Category base (0-35 pts)
        cat = opp.get("category", "general")
        score += int(CATEGORY_BASE_SCORE.get(cat, 50) * 0.35)

        # 2. Reward size (0-30 pts)
        score += self._reward_score(opp.get("reward", "Unknown"))

        # 3. Source credibility (0-20 pts)
        platform = opp.get("platform", "unknown").lower().replace(" ", "_")
        cred = PLATFORM_CREDIBILITY.get(platform, 50)
        score += int(cred * 0.20)

        # 4. Urgency / deadline proximity (0-15 pts)
        score += self._urgency_score(opp.get("deadline", ""))

        return min(100, max(1, score))

    def _reward_score(self, reward_str: str) -> int:
        """Parse reward string and return 0-30 score."""
        if not reward_str or reward_str == "Unknown":
            return 5
        nums = re.findall(r"[\d,]+", reward_str.replace(",", ""))
        if not nums:
            return 5
        try:
            amount = int(nums[0])
            if "k" in reward_str.lower():
                amount *= 1000
            if "m" in reward_str.lower():
                amount *= 1_000_000
        except Exception:
            return 5

        if amount >= 1_000_000:
            return 30
        elif amount >= 100_000:
            return 25
        elif amount >= 10_000:
            return 20
        elif amount >= 1_000:
            return 15
        elif amount >= 100:
            return 10
        return 5

    def _urgency_score(self, deadline_str: str) -> int:
        """Higher urgency = higher score (capped at 15)."""
        if not deadline_str or deadline_str == "See link":
            return 7  # neutral
        dl = deadline_str.lower()
        if "hour" in dl:
            return 15
        if "1 day" in dl or "today" in dl:
            return 13
        if "2 day" in dl or "3 day" in dl:
            return 11
        if "week" in dl:
            return 8
        return 6
