import asyncio
import logging
from typing import Optional
from telegram import Bot
from telegram.constants import ParseMode
from config import CHECK_INTERVAL
from qb_client import QBittorrentClient

logger = logging.getLogger(__name__)


class DownloadMonitor:
    def __init__(self, bot: Bot, qb_client: QBittorrentClient):
        self.bot = bot
        self.qb_client = qb_client
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self.torrent_hash_to_chat: dict[str, int] = {}

    def register(self, torrent_hash: str, chat_id: int):
        self.torrent_hash_to_chat[torrent_hash] = chat_id

    async def start(self):
        self._running = True
        self._task = asyncio.create_task(self._monitor_loop())
        logger.info("Download monitor started")

    async def stop(self):
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def _monitor_loop(self):
        notified = set()
        while self._running:
            try:
                torrents = await self.qb_client.get_all_torrents()
                for torrent in torrents:
                    t_hash = torrent.get("hash", "")
                    t_state = torrent.get("state", "")
                    t_progress = torrent.get("progress", 0)
                    t_name = torrent.get("name", "")

                    if t_hash in self.torrent_hash_to_chat and t_progress >= 1.0:
                        if t_state in ("uploading", "stalledUP", "pausedUP", "queuedUP", "checkingUP"):
                            if t_hash not in notified:
                                chat_id = self.torrent_hash_to_chat[t_hash]
                                try:
                                    await self.bot.send_message(
                                        chat_id=chat_id,
                                        text=f"\U0001f4e6 Download complete: {t_name}",
                                        parse_mode=ParseMode.HTML,
                                    )
                                except Exception as e:
                                    logger.error(f"Failed to send notification: {e}")
                                notified.add(t_hash)
            except Exception as e:
                logger.error(f"Monitor error: {e}")
            await asyncio.sleep(CHECK_INTERVAL)
