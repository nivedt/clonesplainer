import os
import httpx
from dotenv import load_dotenv

load_dotenv()

EXA_API_KEY = os.getenv("EXA_API_KEY")


class ExaService:
    def __init__(self):
        self.api_key = EXA_API_KEY
        self.base_url = "https://api.exa.ai"

    async def search(self, query: str, num_results: int = 10) -> dict:
        """Search using Exa API."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/search",
                headers={
                    "x-api-key": self.api_key,
                    "Content-Type": "application/json",
                },
                json={
                    "query": query,
                    "numResults": num_results,
                },
            )
            response.raise_for_status()
            return response.json()

    async def get_contents(self, urls: list[str]) -> dict:
        """Get contents from URLs using Exa API."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/contents",
                headers={
                    "x-api-key": self.api_key,
                    "Content-Type": "application/json",
                },
                json={"urls": urls},
            )
            response.raise_for_status()
            return response.json()
