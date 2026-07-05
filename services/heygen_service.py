import os
import httpx
from dotenv import load_dotenv

load_dotenv()

HEYGEN_API_KEY = os.getenv("HEYGEN_API_KEY")


class HeyGenService:
    def __init__(self):
        self.api_key = HEYGEN_API_KEY
        self.base_url = "https://api.heygen.com/v2"

    async def create_video(self, script: str, avatar_id: str = "default") -> dict:
        """Create a video with an avatar speaking the script."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/video/generate",
                headers={
                    "X-Api-Key": self.api_key,
                    "Content-Type": "application/json",
                },
                json={
                    "video_inputs": [
                        {
                            "character": {"type": "avatar", "avatar_id": avatar_id},
                            "voice": {"type": "text", "input_text": script},
                        }
                    ]
                },
            )
            response.raise_for_status()
            return response.json()

    async def get_video_status(self, video_id: str) -> dict:
        """Check the status of a video generation task."""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/video_status.get",
                headers={"X-Api-Key": self.api_key},
                params={"video_id": video_id},
            )
            response.raise_for_status()
            return response.json()

    async def list_avatars(self) -> dict:
        """List available avatars."""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/avatars",
                headers={"X-Api-Key": self.api_key},
            )
            response.raise_for_status()
            return response.json()
