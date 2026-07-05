import os
import httpx
from dotenv import load_dotenv

load_dotenv()

FAL_API_KEY = os.getenv("FAL_API_KEY")


class FalService:
    def __init__(self):
        self.api_key = FAL_API_KEY
        self.base_url = "https://fal.run"

    async def generate_image(self, prompt: str, model: str = "fal-ai/flux/dev") -> dict:
        """Generate an image using Fal API."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/{model}",
                headers={
                    "Authorization": f"Key {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={"prompt": prompt},
            )
            response.raise_for_status()
            return response.json()

    async def generate_video(self, prompt: str, model: str = "fal-ai/runway-gen3") -> dict:
        """Generate a video using Fal API."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/{model}",
                headers={
                    "Authorization": f"Key {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={"prompt": prompt},
            )
            response.raise_for_status()
            return response.json()
