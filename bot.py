import logging
import uuid
from typing import Optional
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
    ContextTypes,
)
from config import (
    TELEGRAM_BOT_TOKEN,
    ALLOWED_USERS,
    QBITTORRENT_URL,
    CHECK_INTERVAL,
)
from mam_client import MAMClient
from qb_client import QBittorrentClient
from monitor import DownloadMonitor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

mam = MAMClient()
qb = QBittorrentClient()
monitor: Optional[DownloadMonitor] = None


def restricted(func):
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
        user_id = update.effective_user.id
        if ALLOWED_USERS and user_id not in ALLOWED_USERS:
            await update.message.reply_text("Unauthorized")
            return
        return await func(update, context, *args, **kwargs)
    return wrapper


@restricted
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Send me a search query and I'll search MyAnonaMouse for you.\n"
        "After the download completes, I'll notify you here."
    )


@restricted
async def set_mam_key(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if not args or len(args) != 1:
        await update.message.reply_text("Usage: /setmamkey <your_mam_api_key>")
        return

    new_key = args[0].strip()
    if not new_key:
        await update.message.reply_text("API key cannot be empty.")
        return

    mam.update_api_key(new_key)
    await update.message.reply_text("MAM API key updated successfully.")


@restricted
async def search_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.message.text.strip()
    if not query:
        await update.message.reply_text("Please provide a search query.")
        return

    await update.message.reply_text(f"Searching MyAnonaMouse for: {query}...")

    try:
        result = await mam.search(query)
    except Exception as e:
        logger.error(f"MAM search error: {e}")
        await update.message.reply_text(f"Search failed: {e}")
        return

    items = result.get("data", [])
    if not items:
        await update.message.reply_text("No results found.")
        return

    keyboard = []
    for item in items[:20]:
        tid = item.get("id", "")
        title = item.get("title", "Unknown")
        size_str = item.get("size", "0")
        try:
            size_bytes = int(size_str)
        except (ValueError, TypeError):
            size_bytes = 0
        size_gb = size_bytes / (1024**3)
        label = f"{title[:40]} ({size_gb:.2f} GB)"
        keyboard.append(
            [InlineKeyboardButton(label, callback_data=f"dl:{tid}")]
        )

    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("Select a result:", reply_markup=reply_markup)


@restricted
async def callback_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data or ""

    if not data.startswith("dl:"):
        await query.answer()
        return

    torrent_id = data.split(":", 1)[1]
    await query.answer("Fetching torrent info...")

    try:
        info = await mam.get_torrent_info(torrent_id)
        results = info.get("data", [])
        if not results:
            await query.edit_message_text("Torrent not found.")
            return
        dl_hash = results[0].get("dl", "")
        if not dl_hash:
            await query.edit_message_text("No download hash available for this torrent.")
            return
        torrent_bytes = await mam.download_torrent_file(dl_hash)
    except Exception as e:
        logger.error(f"Failed to download torrent file: {e}")
        await query.edit_message_text(f"Failed to fetch torrent: {e}")
        return

    try:
        result = await qb.add_torrent(torrent_bytes)
        t_hash = result.get("hash", "unknown")
        chat_id = update.effective_chat.id
        monitor.register(t_hash, chat_id)
        await query.edit_message_text(f"Torrent sent to qBittorrent.\nHash: {t_hash}")
    except Exception as e:
        logger.error(f"Failed to add torrent to qBittorrent: {e}")
        await query.edit_message_text(f"Failed to send to qBittorrent: {e}")


async def post_init(application: Application):
    global monitor
    monitor = DownloadMonitor(application.bot, qb)
    await monitor.start()
    logger.info(f"Monitor started with interval {CHECK_INTERVAL}s")


async def post_shutdown(application: Application):
    if monitor:
        await monitor.stop()


def main():
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).post_init(post_init).post_shutdown(post_shutdown).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("setmamkey", set_mam_key))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, search_handler))
    application.add_handler(CallbackQueryHandler(callback_query_handler))
    application.run_polling()


if __name__ == "__main__":
    main()
