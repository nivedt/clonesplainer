import asyncio
import os
import httpx
from dotenv import load_dotenv

load_dotenv()

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
GITHUB_API_URL = "https://api.github.com"

KEY_FILES = [
    "package.json", "requirements.txt", "pyproject.toml", "Cargo.toml",
    "go.mod", "pom.xml", "build.gradle", "Gemfile", "composer.json",
    "Dockerfile", "docker-compose.yml", ".env.example",
]


class GitHubService:
    def __init__(self):
        self.headers = {
            "Authorization": f"Bearer {GITHUB_TOKEN}",
            "Accept": "application/vnd.github.v3+json",
        }

    async def get_repository(self, owner: str, repo: str) -> dict:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{GITHUB_API_URL}/repos/{owner}/{repo}",
                headers=self.headers,
            )
            response.raise_for_status()
            return response.json()

    async def get_readme(self, owner: str, repo: str) -> str:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{GITHUB_API_URL}/repos/{owner}/{repo}/readme",
                headers={**self.headers, "Accept": "application/vnd.github.raw"},
            )
            if response.status_code == 404:
                return ""
            response.raise_for_status()
            return response.text

    async def get_root_contents(self, owner: str, repo: str) -> tuple[list, list]:
        """Returns (all_names, dir_names)"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{GITHUB_API_URL}/repos/{owner}/{repo}/contents/",
                headers=self.headers,
            )
            response.raise_for_status()
            items = response.json()
            all_names = [item["name"] for item in items]
            dir_names = [item["name"] for item in items if item["type"] == "dir"]
            return all_names, dir_names

    async def get_file(self, owner: str, repo: str, path: str) -> str:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{GITHUB_API_URL}/repos/{owner}/{repo}/contents/{path}",
                headers={**self.headers, "Accept": "application/vnd.github.raw"},
            )
            if response.status_code == 404:
                return ""
            response.raise_for_status()
            return response.text

    async def collect_repository_context(self, owner: str, repo: str) -> dict:
        repo_data, readme, (root_files, root_dirs) = await asyncio.gather(
            self.get_repository(owner, repo),
            self.get_readme(owner, repo),
            self.get_root_contents(owner, repo),
        )
        files = {}
        for name in KEY_FILES:
            if name in root_files:
                content = await self.get_file(owner, repo, name)
                if content:
                    files[name] = content
        return {"repo": repo_data, "readme": readme, "root_files": root_files, "root_dirs": root_dirs, "files": files}
