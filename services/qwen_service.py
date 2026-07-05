import os
import json
import httpx
from dotenv import load_dotenv

load_dotenv()

QWEN_API_KEY = os.getenv("QWEN_API_KEY")

PROMPT = """You are onboarding a new engineer to a codebase. Based on the README and file list below, return ONLY valid JSON (no markdown, no explanation) matching this exact structure:

{
  "whatItDoes": ["2-3 sentences, plain English"],
  "whyItExists": {"problem": "...", "audience": "..."},
  "keyFiles": [{"path": "...", "role": "...", "why": "..."}],
  "folders": [{"name": "...", "path": "...", "blurb": "..."}],
  "technologies": [{"name": "...", "role": "..."}],
  "confusions": [{"title": "...", "note": "...", "accent": "blue"}]
}

README:
{readme}

FILES:
{files}
"""

class QwenService:
    def __init__(self):
        self.api_key = QWEN_API_KEY
        self.base_url = "https://dashscope.aliyuncs.com/api/v1"

    async def generate_text(self, prompt: str, max_tokens: int = 1024) -> dict:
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


async def generate_onboarding(readme: str, files: list) -> dict:
    """Take repo README + file list, return JSON matching the frontend's OnboardingData shape."""
    service = QwenService()
    prompt = PROMPT.replace("{readme}", readme[:6000]).replace("{files}", ", ".join(files[:100]))
    raw = await service.generate_text(prompt)

    text = raw["output"]["text"] if "output" in raw else str(raw)
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]

    return json.loads(text)


if __name__ == "__main__":
    import asyncio

    fake_readme = "This is a tool that lets you upload a CSV and get charts."
    fake_files = ["main.py", "utils.py", "requirements.txt"]

    result = asyncio.run(generate_onboarding(fake_readme, fake_files))
    print(json.dumps(result, indent=2))
