"""Telegram 入口（python-telegram-bot v22，asyncio + 长轮询，无需域名/HTTPS）。

用法：填好 .env 后 python3 bot_telegram.py
命令：/start /help /new（清空上下文）
群聊：默认只回私聊；群里需 @bot 或回复 bot 消息时才回（避免刷屏/刷账单）。
"""
import asyncio
import logging

from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler, filters

from config import CONFIG
from grok_client import grok

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("grok-tg")

# Telegram 单条消息上限 4096 字符，超长回复自动分段
TG_LIMIT = 4096


def _chunks(text: str, limit: int = TG_LIMIT) -> list[str]:
    return [text[i:i + limit] for i in range(0, len(text), limit)] or ["(空回复)"]


async def _reply_long(update: Update, text: str) -> None:
    for part in _chunks(text):
        await update.message.reply_text(part)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        f"你好，我是 Grok Bot（模型 {CONFIG.grok_model}）。直接发消息就能聊，/new 清空上下文，/help 看说明。"
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("/start 开始\n/help 帮助\n/new 清空本轮对话上下文\n直接发文字即可对话。")


async def new_chat(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    grok.reset(str(update.effective_user.id))
    await update.message.reply_text("已清空上下文，可以开始新话题了。")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not CONFIG.is_allowed(user.id if user else None):
        await update.message.reply_text("抱歉，这个 bot 暂不对你开放。")
        return
    # 群聊：只有 @bot 或回复 bot 时才响应
    if update.effective_chat.type != "private":
        mentioned = context.bot.username and f"@{context.bot.username}" in (update.message.text or "")
        replied_to_bot = (
            update.message.reply_to_message
            and update.message.reply_to_message.from_user.id == context.bot.id
        )
        if not (mentioned or replied_to_bot):
            return
    text = (update.message.text or "").strip()
    if not text:
        return
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
    try:
        reply = await asyncio.to_thread(grok.ask, str(user.id), text)
    except Exception as e:  # noqa: BLE001 - 把上游错误原样告诉用户，别让 bot 静默假死
        log.exception("Grok 调用失败")
        await update.message.reply_text(f"调用 Grok 失败：{e}")
        return
    await _reply_long(update, reply)


def main() -> None:
    CONFIG.validate()
    app = ApplicationBuilder().token(CONFIG.telegram_token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("new", new_chat))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    log.info("Telegram bot 启动中，模型=%s，开始 polling…", CONFIG.grok_model)
    app.run_polling()


if __name__ == "__main__":
    main()
