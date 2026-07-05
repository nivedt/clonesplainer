import os
import httpx
from dotenv import load_dotenv

load_dotenv()

QWEN_API_KEY = os.getenv("QWEN_API_KEY")


class QwenService:
    def __init__(self):
        self.api_key = QWEN_API_KEY
        self.base_url = "https://dashscope.aliyuncs.com/api/v1"

    async def generate_text(self, prompt: str, max_tokens: int = 1024) -> str:
        """Generate text using Qwen model."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/services/aigc/text-generation/generation",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "qwen-turbo",
                    "input": {"prompt": prompt},
                    "parameters": {"max_tokens": max_tokens},
                },
            )
            response.raise_for_status()
            return response.json()
