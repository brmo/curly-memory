import httpx
from typing import Optional
from config import MAM_API_KEY, MAM_API_URL


class MAMClient:
    def __init__(self):
        self.api_key = MAM_API_KEY
        self.base_url = MAM_API_URL
        self.headers = {"Authorization": self.api_key, "Content-Type": "application/json"}

    def update_api_key(self, api_key: str):
        self.api_key = api_key
        self.headers = {"Authorization": self.api_key, "Content-Type": "application/json"}

    async def search(self, query: str, categories: Optional[list] = None) -> dict:
        body = {
            "tor": {
                "text": query,
                "searchType": "all",
                "sortType": "default",
                "startNumber": "0",
                "browseStart": True,
                "cat": categories or ["0"],
            },
            "thumbnail": "true",
            "dlLink": "true",
        }
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/tor/js/loadSearchJSONbasic.php",
                json=body,
                headers=self.headers,
                timeout=30,
            )
            response.raise_for_status()
            return response.json()

    async def get_torrent_info(self, torrent_id: str) -> dict:
        body = {"tor": {"id": torrent_id}}
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/tor/js/loadSearchJSONbasic.php",
                json=body,
                headers=self.headers,
                timeout=30,
            )
            response.raise_for_status()
            return response.json()

    async def download_torrent_file(self, dl_hash: str) -> bytes:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/tor/download.php/{dl_hash}",
                headers=self.headers,
                timeout=30,
            )
            response.raise_for_status()
            return response.content
