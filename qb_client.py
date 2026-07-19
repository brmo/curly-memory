import httpx
from typing import Optional
from config import QBITTORRENT_URL, QBITTORRENT_USERNAME, QBITTORRENT_PASSWORD


class QBittorrentClient:
    def __init__(self):
        self.base_url = QBITTORRENT_URL.rstrip("/")
        self.username = QBITTORRENT_USERNAME
        self.password = QBITTORRENT_PASSWORD
        self._sid: Optional[str] = None

    async def _get_sid(self) -> str:
        if self._sid:
            return self._sid
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/api/v2/auth/login",
                data={"username": self.username, "password": self.password},
                timeout=30,
            )
            response.raise_for_status()
            self._sid = response.cookies.get("SID")
            if not self._sid:
                raise Exception("Failed to authenticate with qBittorrent")
            return self._sid

    async def _request(
        self, method: str, path: str, **kwargs
    ) -> httpx.Response:
        sid = await self._get_sid()
        cookies = {"SID": sid}
        async with httpx.AsyncClient() as client:
            response = await client.request(
                method,
                f"{self.base_url}/api/v2{path}",
                cookies=cookies,
                timeout=60,
                **kwargs,
            )
            response.raise_for_status()
            return response

    async def add_torrent(self, torrent_file: bytes, save_path: str = "") -> dict:
        files = {"torrents": ("torrent.torrent", torrent_file, "application/x-bittorrent")}
        data = {}
        if save_path:
            data["savepath"] = save_path
        response = await self._request("POST", "/torrents/add", files=files, data=data)
        return {"status": "added", "hash": self._extract_hash(response)}

    def _extract_hash(self, response: httpx.Response) -> str:
        try:
            data = response.json()
            return data.get("hash", "unknown")
        except Exception:
            return "unknown"

    async def get_torrent_status(self, torrent_hash: str) -> dict:
        response = await self._request(
            "GET", "/torrents/info", params={"hashes": torrent_hash}
        )
        torrents = response.json()
        if not torrents:
            return {"state": "not_found", "progress": 0, "name": ""}
        t = torrents[0]
        return {
            "state": t.get("state", "unknown"),
            "progress": t.get("progress", 0),
            "name": t.get("name", ""),
            "save_path": t.get("save_path", ""),
        }

    async def get_all_torrents(self) -> list:
        response = await self._request("GET", "/torrents/info")
        return response.json()
