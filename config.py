import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
MAM_API_KEY = os.getenv("MAM_API_KEY", "")
MAM_API_URL = os.getenv("MAM_API_URL", "https://api.myanonamouse.net")
QBITTORRENT_URL = os.getenv("QBITTORRENT_URL", "http://localhost:8080")
QBITTORRENT_USERNAME = os.getenv("QBITTORRENT_USERNAME", "admin")
QBITTORRENT_PASSWORD = os.getenv("QBITTORRENT_PASSWORD", "adminadmin")
CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", "30"))
ALLOWED_USERS = [
    int(uid.strip()) for uid in os.getenv("ALLOWED_USERS", "").split(",") if uid.strip()
]
