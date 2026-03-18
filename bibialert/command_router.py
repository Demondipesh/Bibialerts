"""
BINALERT - Telegram Bot Command System
Run: python agent/command_router.py
"""

import os
import asyncio
import aiohttp
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    filters, ContextTypes, CallbackQueryHandler
)

API_BASE = os.getenv("BINALERT_API_URL", "http://localhost:8000")
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")


async def _get(endpoint: str) -> list | dict:
    async with aiohttp.ClientSession() as session:
        async with session.get(f"{API_BASE}{endpoint}") as resp:
            return await resp.json()


def format_opportunity(opp: dict, index: int = None) -> str:
    trending = "🔥 " if opp.get("is_trending") else ""
    prefix = f"{index}. " if index else ""
    score_bar = "█" * (opp.get("score", 0) // 10) + "░" * (10 - opp.get("score", 0) // 10)
    return (
        f"{prefix}{trending}*{opp['title'][:60]}*\n"
        f"├ 💰 {opp.get('reward', 'N/A')}\n"
        f"├ 🗓 Deadline: {opp.get('deadline', 'N/A')}\n"
        f"├ 🏷 {opp.get('category', '').title()} | {opp.get('platform', '')}\n"
        f"├ 📊 {score_bar} {opp.get('score', 0)}/100\n"
        f"└ [View →]({opp.get('link', '#')})\n"
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📋 Latest", callback_data="latest"),
         InlineKeyboardButton("🏆 Top 5", callback_data="top")],
        [InlineKeyboardButton("🪂 Airdrops", callback_data="airdrops"),
         InlineKeyboardButton("🎮 Competitions", callback_data="competitions")],
        [InlineKeyboardButton("🟡 Binance Events", callback_data="binance")],
    ]
    markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "🚨 *Welcome to BINALERT*\n\n"
        "Your intelligent crypto opportunity scanner.\n\n"
        "I monitor Telegram, Discord, Reddit, X, and Binance Square "
        "to find free crypto, airdrops, and earning campaigns.\n\n"
        "_Choose a category or type /help for commands:_",
        parse_mode="Markdown",
        reply_markup=markup,
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📖 *BINALERT Commands*\n\n"
        "/start — Welcome screen\n"
        "/latest — Most recent opportunities\n"
        "/top — Top 5 by score\n"
        "/airdrops — Airdrop opportunities\n"
        "/binance — Binance-specific events\n"
        "/competitions — Trading competitions\n"
        "/trending — 🔥 Trending now\n"
        "/search [keyword] — Search by keyword\n"
        "/scan — Trigger manual scan\n"
        "/stats — System statistics\n",
        parse_mode="Markdown",
    )


async def latest(update: Update, context: ContextTypes.DEFAULT_TYPE):
    opps = await _get("/opportunities?limit=5")
    if not opps:
        await update.message.reply_text("No opportunities found yet. Try /scan")
        return
    text = "📋 *Latest Opportunities*\n\n"
    for i, opp in enumerate(opps, 1):
        text += format_opportunity(opp, i) + "\n"
    await update.message.reply_text(text, parse_mode="Markdown", disable_web_page_preview=True)


async def top(update: Update, context: ContextTypes.DEFAULT_TYPE):
    opps = await _get("/opportunities/top?n=5")
    if not opps:
        await update.message.reply_text("No opportunities found yet.")
        return
    text = "🏆 *Top 5 Opportunities*\n\n"
    for i, opp in enumerate(opps, 1):
        text += format_opportunity(opp, i) + "\n"
    await update.message.reply_text(text, parse_mode="Markdown", disable_web_page_preview=True)


async def airdrops(update: Update, context: ContextTypes.DEFAULT_TYPE):
    opps = await _get("/opportunities/airdrops")
    text = "🪂 *Active Airdrops*\n\n"
    if not opps:
        text += "_No airdrops found. Try /scan to update._"
    else:
        for i, opp in enumerate(opps[:5], 1):
            text += format_opportunity(opp, i) + "\n"
    await update.message.reply_text(text, parse_mode="Markdown", disable_web_page_preview=True)


async def competitions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    opps = await _get("/opportunities/competitions")
    text = "🎮 *Trading Competitions*\n\n"
    if not opps:
        text += "_No competitions found._"
    else:
        for i, opp in enumerate(opps[:5], 1):
            text += format_opportunity(opp, i) + "\n"
    await update.message.reply_text(text, parse_mode="Markdown", disable_web_page_preview=True)


async def binance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    opps = await _get("/opportunities?platform=binance_square&limit=5")
    text = "🟡 *Binance Events*\n\n"
    if not opps:
        text += "_No Binance events found._"
    else:
        for i, opp in enumerate(opps[:5], 1):
            text += format_opportunity(opp, i) + "\n"
    await update.message.reply_text(text, parse_mode="Markdown", disable_web_page_preview=True)


async def trending(update: Update, context: ContextTypes.DEFAULT_TYPE):
    opps = await _get("/opportunities/trending")
    text = "🔥 *Trending Opportunities*\n\n"
    if not opps:
        text += "_Nothing trending right now._"
    else:
        for i, opp in enumerate(opps[:5], 1):
            text += format_opportunity(opp, i) + "\n"
    await update.message.reply_text(text, parse_mode="Markdown", disable_web_page_preview=True)


async def search(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /search [keyword]\nExample: /search BNB")
        return
    keyword = " ".join(context.args)
    opps = await _get(f"/opportunities/search?q={keyword}")
    text = f"🔍 *Search: {keyword}*\n\n"
    if not opps:
        text += "_No results found._"
    else:
        for i, opp in enumerate(opps[:5], 1):
            text += format_opportunity(opp, i) + "\n"
    await update.message.reply_text(text, parse_mode="Markdown", disable_web_page_preview=True)


async def scan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔄 Scanning all platforms...")
    async with aiohttp.ClientSession() as session:
        async with session.post(f"{API_BASE}/scan") as resp:
            result = await resp.json()
    await update.message.reply_text(
        f"✅ Scan complete!\n"
        f"📥 Posts scanned: {result.get('scanned', 0)}\n"
        f"🎯 Opportunities detected: {result.get('detected', 0)}\n"
        f"🆕 New alerts sent: {result.get('new', 0)}"
    )


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = await _get("/stats")
    await update.message.reply_text(
        f"📊 *BINALERT Stats*\n\n"
        f"Total opportunities: {data.get('total', 0)}\n"
        f"Active (not expired): {data.get('active', 0)}\n"
        f"Trending: {data.get('trending', 0)}\n",
        parse_mode="Markdown",
    )


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    handlers = {
        "latest": latest,
        "top": top,
        "airdrops": airdrops,
        "competitions": competitions,
        "binance": binance,
    }
    handler = handlers.get(query.data)
    if handler:
        update.message = query.message
        await handler(update, context)


def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("latest", latest))
    app.add_handler(CommandHandler("top", top))
    app.add_handler(CommandHandler("airdrops", airdrops))
    app.add_handler(CommandHandler("competitions", competitions))
    app.add_handler(CommandHandler("binance", binance))
    app.add_handler(CommandHandler("trending", trending))
    app.add_handler(CommandHandler("search", search))
    app.add_handler(CommandHandler("scan", scan))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CallbackQueryHandler(button_handler))

    print("🤖 BINALERT Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
