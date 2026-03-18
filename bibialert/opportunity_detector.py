"""
BINALERT - Opportunity Detection Engine
Uses keyword matching + scoring to identify crypto earning opportunities.
"""

import re
from typing import List, Dict, Any
from datetime import datetime, timedelta
import json


OPPORTUNITY_KEYWORDS = {
    "airdrop": 10,
    "giveaway": 9,
    "free crypto": 10,
    "free tokens": 10,
    "earn rewards": 8,
    "reward pool": 9,
    "trading competition": 9,
    "earn points": 7,
    "quest": 6,
    "learn & earn": 9,
    "learn and earn": 9,
    "campaign": 6,
    "bounty": 8,
    "prize pool": 9,
    "limited time": 5,
    "exclusive reward": 8,
    "staking reward": 7,
    "referral bonus": 7,
    "launchpool": 9,
    "launchpad": 8,
    "megadrop": 10,
    "binance square": 8,
    "web3 quest": 8,
    "nft drop": 8,
    "snapshot": 6,
    "whitelist": 6,
    "testnet reward": 8,
    "community event": 5,
    "creator campaign": 7,
}

CATEGORY_PATTERNS = {
    "airdrop": [r"airdrop", r"free tokens", r"snapshot", r"distribution"],
    "competitions": [r"trading competition", r"prize pool", r"leaderboard", r"rank"],
    "learn-earn": [r"learn.{0,10}earn", r"quiz", r"educational"],
    "giveaways": [r"giveaway", r"win\b", r"raffle", r"lucky draw"],
    "launchpool": [r"launchpool", r"launchpad", r"megadrop", r"new listing"],
    "bounty": [r"bounty", r"bug bounty", r"testnet"],
}

SPAM_PATTERNS = [
    r"100x guaranteed",
    r"pump",
    r"dm me",
    r"not financial advice",
    r"follow and retweet to win",
    r"just bought",
    r"moon",
]


class OpportunityDetector:
    def filter_opportunities(self, posts: List[Dict]) -> List[Dict]:
        """Filter posts that contain crypto earning opportunities."""
        results = []
        for post in posts:
            text = (post.get("text", "") + " " + post.get("title", "")).lower()
            if self._is_spam(text):
                continue
            score = self._keyword_score(text)
            if score >= 8:
                post["_relevance_score"] = score
                results.append(post)
        return results

    def _keyword_score(self, text: str) -> int:
        score = 0
        for keyword, weight in OPPORTUNITY_KEYWORDS.items():
            if keyword in text:
                score += weight
        return score

    def _is_spam(self, text: str) -> bool:
        for pattern in SPAM_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        return False

    def detect_category(self, text: str) -> str:
        text_lower = text.lower()
        for category, patterns in CATEGORY_PATTERNS.items():
            for p in patterns:
                if re.search(p, text_lower, re.IGNORECASE):
                    return category
        return "general"

    def extract_reward(self, text: str) -> str:
        """Extract reward amount from text."""
        patterns = [
            r"\$[\d,]+(?:,\d{3})*(?:\.\d+)?(?:\s*[KMB])?",
            r"[\d,]+(?:,\d{3})*\s*(?:USDT|BTC|BNB|ETH|USD)",
            r"[\d,]+\s*(?:tokens|points|rewards)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(0).strip()
        return "Unknown"

    def extract_deadline(self, text: str) -> str:
        """Extract deadline from text."""
        patterns = [
            r"(?:ends?|deadline|until|expires?)\s+(?:on\s+)?(\w+ \d+|\d+\s+\w+|\d{1,2}/\d{1,2}(?:/\d{2,4})?)",
            r"(\d+)\s*(?:days?|hours?|weeks?)\s+(?:left|remaining)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        return "See link"

    def extract_title(self, text: str, platform: str) -> str:
        """Generate a clean title from post text."""
        # Take first sentence or first 80 chars
        sentences = re.split(r"[.!?\n]", text)
        for s in sentences:
            s = s.strip()
            if len(s) > 15:
                return s[:80].strip()
        return text[:80].strip()

    def analyze(self, post: Dict) -> Dict:
        """Full analysis: extract structured fields from a raw post."""
        text = post.get("text", "") + " " + post.get("title", "")
        platform = post.get("platform", "Unknown")
        category = self.detect_category(text)
        reward = self.extract_reward(text)
        deadline = self.extract_deadline(text)
        title = post.get("title") or self.extract_title(text, platform)
        project_name = post.get("project_name", "")

        return {
            "title": title,
            "platform": platform,
            "category": category,
            "reward": reward,
            "deadline": deadline,
            "difficulty": self._estimate_difficulty(text),
            "link": post.get("link", ""),
            "project_name": project_name,
            "raw_text": text[:500],
            "timestamp": datetime.utcnow().isoformat(),
            "score": 0,  # will be set by RankingEngine
            "is_trending": False,
        }

    def _estimate_difficulty(self, text: str) -> str:
        text_lower = text.lower()
        if any(w in text_lower for w in ["quiz", "learn", "kyc", "video"]):
            return "Medium"
        if any(w in text_lower for w in ["trade", "volume", "competition"]):
            return "Hard"
        return "Easy"
