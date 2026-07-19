# Telegram MAM + qBittorrent Bot

Search MyAnonaMouse (MAM) torrents from Telegram and send them directly to qBittorrent. Get notified when the download finishes.

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` and fill in your credentials:
   - `TELEGRAM_BOT_TOKEN` - from @BotFather
   - `MAM_API_KEY` - from your MAM account
   - `QBITTORRENT_URL` - e.g. `http://localhost:8080`
   - `QBITTORRENT_USERNAME` / `QBITTORRENT_PASSWORD`
   - `ALLOWED_USERS` - comma-separated Telegram user IDs (optional)

3. Run the bot:
   ```bash
   python bot.py
   ```

## Usage

- `/start` - show help
- Send any text - search MAM
- Tap a result to send it to qBittorrent
- Receive a notification when the download completes
