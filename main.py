import re
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from services.github_service import GitHubService
from services import repository_analyzer
from services.prompt_builder import build_prompt
from services.qwen_service import generate_onboarding

app = FastAPI(title="Clonesplainer Backend", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

GITHUB_URL_RE = re.compile(r"github\.com/([^/]+)/([^/]+?)(?:\.git)?$")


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
    match = GITHUB_URL_RE.search(body.url)
    if not match:
        raise HTTPException(status_code=400, detail="Invalid GitHub URL")

    owner, repo = match.group(1), match.group(2)

    github = GitHubService()
    context = await github.collect_repository_context(owner, repo)
    analysis = repository_analyzer.analyze(context)
    prompt = build_prompt(context, analysis)
    onboarding = await generate_onboarding(prompt)

    return onboarding


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
