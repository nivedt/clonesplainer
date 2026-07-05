import os
import json
import re
import httpx
from dotenv import load_dotenv

load_dotenv()

QWEN_API_KEY = os.getenv("QWEN_API_KEY")
MAX_RETRIES = 3


class QwenService:
    def __init__(self):
        self.api_key = QWEN_API_KEY
        self.base_url = "https://dashscope.aliyuncs.com/api/v1"

    async def generate_text(self, prompt: str, max_tokens: int = 2048) -> str:
        async with httpx.AsyncClient(timeout=60) as client:
            for attempt in range(MAX_RETRIES):
                try:
                    response = await client.post(
                        f"{self.base_url}/services/aigc/text-generation/generation",
                        headers={
                            "Authorization": f"Bearer {self.api_key}",
                            "Content-Type": "application/json",
                        },
                        json={
                            "model": "qwen-turbo",
                            "input": {"prompt": prompt},
                            "parameters": {"max_tokens": max_tokens, "result_format": "text"},
                        },
                    )
                    response.raise_for_status()
                    data = response.json()
                    return data["output"]["text"]
                except (httpx.HTTPStatusError, httpx.TimeoutException) as e:
                    if attempt == MAX_RETRIES - 1:
                        raise
        raise RuntimeError("Qwen request failed after retries")


def _extract_json(text: str) -> dict:
    text = text.strip()
    # Strip markdown code fences
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    text = text.strip()
    # Try direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # Try to find first JSON object in the text
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        return json.loads(match.group())
    raise ValueError(f"Could not extract JSON from Qwen response: {text[:200]}")


async def generate_onboarding(prompt: str) -> dict:
    service = QwenService()
    text = await service.generate_text(prompt)
    return _extract_json(text)
