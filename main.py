import re
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import httpx

from services.github_service import GitHubService
from services import repository_analyzer
from services.prompt_builder import build_prompt
from services.qwen_service import generate_onboarding
from services.exa_service import ExaService

app = FastAPI(title="Clonesplainer Backend", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

GITHUB_URL_RE = re.compile(r"github\.com/([^/]+)/([^/]+?)(?:\.git)?$")
README_MIN_LENGTH = 200


class ExplainRequest(BaseModel):
    url: str


@app.get("/")
async def root():
    return {"message": "Clonesplainer Backend API"}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.post("/explain")
async def explain(body: ExplainRequest):
    match = GITHUB_URL_RE.search(body.url.strip())
    if not match:
        raise HTTPException(status_code=400, detail="Invalid GitHub URL — expected https://github.com/owner/repo")

    owner, repo_name = match.group(1), match.group(2)

    try:
        github = GitHubService()
        context = await github.collect_repository_context(owner, repo_name)
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 404:
            raise HTTPException(status_code=404, detail=f"Repository {owner}/{repo_name} not found on GitHub")
        raise HTTPException(status_code=502, detail=f"GitHub API error: {e.response.status_code}")
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="GitHub API timed out")

    # Exa fallback: enrich context when README is missing or too short
    readme = context.get("readme", "")
    if len(readme) < README_MIN_LENGTH:
        try:
            exa = ExaService()
            results = await exa.search(f"{owner}/{repo_name} github repository", num_results=3)
            urls = [r.get("url") for r in results.get("results", []) if r.get("url")]
            if urls:
                contents = await exa.get_contents(urls)
                extra = " ".join(
                    item.get("text", "") for item in contents.get("results", [])
                )[:3000]
                context["readme"] = (readme + "\n\n" + extra).strip()
        except Exception:
            pass  # Exa is optional — never block the main flow

    analysis = repository_analyzer.analyze(context)
    prompt = build_prompt(context, analysis)

    try:
        onboarding = await generate_onboarding(prompt)
    except ValueError as e:
        raise HTTPException(status_code=502, detail=f"Failed to parse Qwen response: {e}")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Qwen API error: {e}")

    # Inject real repo metadata so the frontend header shows accurate values
    repo_meta = context["repo"]
    stars = repo_meta.get("stargazers_count", 0)
    stars_str = f"{stars / 1000:.1f}k" if stars >= 1000 else str(stars)
    onboarding["_repo"] = {
        "owner": owner,
        "name": repo_name,
        "url": f"https://github.com/{owner}/{repo_name}",
        "tagline": onboarding.get("oneLiner", ""),
        "stars": stars_str,
        "language": repo_meta.get("language") or "Unknown",
    }

    return onboarding


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
