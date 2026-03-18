"""
BINALERT - AI Growth Engine
Detects trending opportunities by analyzing mention frequency
and cross-platform signal strength.
"""

from collections import Counter
from typing import List, Dict
from datetime import datetime, timedelta
import re


class GrowthEngine:
    """
    Detects trending opportunities by:
    1. Counting keyword mentions across platforms
    2. Measuring cross-platform signal overlap
    3. Comparing current volume vs historical baseline
    """

    def __init__(self):
        self.mention_history: List[Dict] = []
        self.trend_window_hours = 6

    def ingest(self, posts: List[Dict]):
        """Ingest new posts into mention tracker."""
        now = datetime.utcnow()
        for post in posts:
            text = (post.get("text", "") + " " + post.get("title", "")).lower()
            keywords = self._extract_keywords(text)
            self.mention_history.append({
                "platform": post.get("platform", "unknown"),
                "keywords": keywords,
                "timestamp": now,
            })
        self._prune_old()

    def get_trending_keywords(self, top_n: int = 5) -> List[Dict]:
        """Return top trending keywords with platform counts."""
        recent = [
            m for m in self.mention_history
            if (datetime.utcnow() - m["timestamp"]).total_seconds() < self.trend_window_hours * 3600
        ]
        counter = Counter()
        platform_map: Dict[str, set] = {}

        for m in recent:
            for kw in m["keywords"]:
                counter[kw] += 1
                if kw not in platform_map:
                    platform_map[kw] = set()
                platform_map[kw].add(m["platform"])

        results = []
        for kw, count in counter.most_common(top_n):
            results.append({
                "keyword": kw,
                "mentions": count,
                "platforms": list(platform_map[kw]),
                "platform_count": len(platform_map[kw]),
                "trend_score": count * len(platform_map[kw]),  # cross-platform signal
            })

        return sorted(results, key=lambda x: x["trend_score"], reverse=True)

    def flag_trending_opportunities(self, opportunities: List[Dict]) -> List[Dict]:
        """
        Mark opportunities as trending if their keywords
        appear in the top trending list.
        """
        trending_kws = {t["keyword"] for t in self.get_trending_keywords(10)}
        for opp in opportunities:
            text = (opp.get("title", "") + " " + opp.get("raw_text", "")).lower()
            matched = [kw for kw in trending_kws if kw in text]
            if matched:
                opp["is_trending"] = True
                opp["trending_keywords"] = matched
                opp["score"] = min(100, opp.get("score", 0) + 10)
        return opportunities

    def _extract_keywords(self, text: str) -> List[str]:
        """Extract meaningful keywords from text."""
        stopwords = {"the","a","an","is","in","it","of","and","to","for","on","at","with"}
        words = re.findall(r'\b[a-z]{3,20}\b', text.lower())
        return [w for w in set(words) if w not in stopwords]

    def _prune_old(self):
        """Remove entries older than 24 hours."""
        cutoff = datetime.utcnow() - timedelta(hours=24)
        self.mention_history = [
            m for m in self.mention_history
            if m["timestamp"] > cutoff
        ]

    def generate_trend_report(self) -> str:
        trends = self.get_trending_keywords(5)
        if not trends:
            return "No trends detected yet."
        lines = ["🔥 BINALERT Trend Report\n"]
        for i, t in enumerate(trends, 1):
            platforms = ", ".join(t["platforms"])
            lines.append(
                f"{i}. '{t['keyword']}' — {t['mentions']} mentions "
                f"across {t['platform_count']} platforms ({platforms})"
            )
        return "\n".join(lines)
