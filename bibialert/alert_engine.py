"""
BINALERT - Alert Engine
Sends alerts through Telegram, Discord webhook, and Email.
"""

import asyncio
import aiohttp
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Dict
import os


def format_alert(opp: Dict) -> str:
    trending_tag = "🔥 TRENDING " if opp.get("is_trending") else ""
    return (
        f"🚨 BINALERT {trending_tag}Opportunity\n\n"
        f"📌 {opp['title']}\n"
        f"🏷 Category: {opp.get('category', 'N/A').title()}\n"
        f"💰 Reward: {opp.get('reward', 'N/A')}\n"
        f"🗓 Deadline: {opp.get('deadline', 'N/A')}\n"
        f"🎯 Difficulty: {opp.get('difficulty', 'N/A')}\n"
        f"📊 Score: {opp.get('score', 0)}/100\n"
        f"🔗 {opp.get('link', 'N/A')}\n"
        f"──────────────────\n"
        f"#BINALERT #{opp.get('category','crypto').replace('-','').upper()}"
    )


class TelegramAlerter:
    def __init__(self):
        self.token = os.getenv("TELEGRAM_BOT_TOKEN", "")
        self.chat_id = os.getenv("TELEGRAM_CHAT_ID", "")
        self.base_url = f"https://api.telegram.org/bot{self.token}"

    async def send(self, opp: Dict):
        if not self.token or not self.chat_id:
            return
        message = format_alert(opp)
        async with aiohttp.ClientSession() as session:
            await session.post(
                f"{self.base_url}/sendMessage",
                json={
                    "chat_id": self.chat_id,
                    "text": message,
                    "parse_mode": "Markdown",
                    "disable_web_page_preview": False,
                },
            )


class DiscordAlerter:
    def __init__(self):
        self.webhook_url = os.getenv("DISCORD_WEBHOOK_URL", "")

    async def send(self, opp: Dict):
        if not self.webhook_url:
            return
        color = 0xF0B90B  # Binance yellow
        if opp.get("is_trending"):
            color = 0xFF4500
        embed = {
            "title": f"🚨 {opp['title']}",
            "color": color,
            "fields": [
                {"name": "Category", "value": opp.get("category", "N/A"), "inline": True},
                {"name": "Reward", "value": opp.get("reward", "N/A"), "inline": True},
                {"name": "Deadline", "value": opp.get("deadline", "N/A"), "inline": True},
                {"name": "Score", "value": f"{opp.get('score', 0)}/100", "inline": True},
                {"name": "Platform", "value": opp.get("platform", "N/A"), "inline": True},
            ],
            "url": opp.get("link", ""),
            "footer": {"text": "BINALERT — Never miss free crypto"},
        }
        async with aiohttp.ClientSession() as session:
            await session.post(
                self.webhook_url,
                json={"embeds": [embed]},
            )


class EmailAlerter:
    def __init__(self):
        self.smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.sender = os.getenv("EMAIL_SENDER", "")
        self.password = os.getenv("EMAIL_PASSWORD", "")
        self.recipients = os.getenv("EMAIL_RECIPIENTS", "").split(",")

    def send(self, opp: Dict):
        if not self.sender or not self.password:
            return
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"🚨 BINALERT: {opp['title']} — {opp.get('reward','')}"
        msg["From"] = self.sender
        msg["To"] = ", ".join(self.recipients)
        text = format_alert(opp)
        html = f"""
        <html><body style="font-family:sans-serif;max-width:600px;margin:auto">
        <div style="background:#1a1a2e;color:#F0B90B;padding:24px;border-radius:12px">
          <h2 style="margin:0">🚨 BINALERT{"🔥" if opp.get("is_trending") else ""}</h2>
        </div>
        <div style="padding:24px;border:1px solid #ddd;border-top:none">
          <h3>{opp['title']}</h3>
          <table style="width:100%;border-collapse:collapse">
            <tr><td style="color:#666;padding:8px 0">Category</td><td><b>{opp.get('category','N/A')}</b></td></tr>
            <tr><td style="color:#666;padding:8px 0">Reward</td><td><b>{opp.get('reward','N/A')}</b></td></tr>
            <tr><td style="color:#666;padding:8px 0">Deadline</td><td>{opp.get('deadline','N/A')}</td></tr>
            <tr><td style="color:#666;padding:8px 0">Score</td><td>{opp.get('score',0)}/100</td></tr>
          </table>
          <a href="{opp.get('link','#')}" style="display:inline-block;margin-top:16px;background:#F0B90B;color:#000;padding:12px 24px;text-decoration:none;border-radius:8px;font-weight:bold">View Opportunity →</a>
        </div>
        </body></html>
        """
        msg.attach(MIMEText(text, "plain"))
        msg.attach(MIMEText(html, "html"))
        with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
            server.starttls()
            server.login(self.sender, self.password)
            server.sendmail(self.sender, self.recipients, msg.as_string())


class AlertEngine:
    def __init__(self):
        self.telegram = TelegramAlerter()
        self.discord = DiscordAlerter()
        self.email = EmailAlerter()

    async def send(self, opp: Dict):
        await asyncio.gather(
            self.telegram.send(opp),
            self.discord.send(opp),
            asyncio.to_thread(self.email.send, opp),
        )

    async def send_batch(self, opportunities: List[Dict]):
        for opp in opportunities:
            await self.send(opp)
            await asyncio.sleep(1)  # rate limit
