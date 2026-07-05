# Clonesplainer Backend

FastAPI backend for CloneSplainer. Accepts a GitHub repository URL and returns a structured onboarding guide as JSON.

## Setup

```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env      # then fill in your keys
python main.py            # runs on http://localhost:8000
```

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `GITHUB_TOKEN` | Yes | GitHub personal access token (read-only scope is fine) |
| `QWEN_API_KEY` | Yes | DashScope API key for Qwen |
| `EXA_API_KEY` | No | Used as fallback when a repo has no README |
| `FAL_API_KEY` | No | Image generation (future) |
| `HEYGEN_API_KEY` | No | Avatar video generation (future) |

## API

### `POST /explain`

The only endpoint the frontend calls.

**Request**
```json
{ "url": "https://github.com/owner/repo" }
```

**Response** — matches the `OnboardingData` shape in `lib/mock.ts`:
```json
{
  "oneLiner": "...",
  "whatItDoes": ["..."],
  "whyItExists": { "problem": "...", "audience": "..." },
  "keyFiles": [{ "path": "...", "role": "...", "why": "..." }],
  "folders": [{ "name": "...", "path": "...", "blurb": "..." }],
  "technologies": [{ "name": "...", "role": "..." }],
  "confusions": [{ "title": "...", "note": "...", "accent": "blue" }]
}
```

**Errors**

| Status | Meaning |
|---|---|
| `400` | URL is not a valid GitHub URL |
| `404` | Repository does not exist on GitHub |
| `502` | GitHub API error or Qwen failed to return valid JSON |
| `504` | GitHub API timed out |

---

## Connecting to the Frontend

The frontend lives in `../Git-for-dummies-/` and is a Next.js app.

### 1. Add the backend URL to the frontend

Create `../Git-for-dummies-/.env.local`:
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### 2. Wire up `OnboardingFlow`

`components/onboarding/onboarding-flow.tsx` currently renders mock data. Replace it with a real fetch:

```tsx
"use client";

import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { LoadingScreen } from "@/components/loading-screen";
import { Onboarding } from "./onboarding";
import { mockData, type OnboardingData } from "@/lib/mock";

export function OnboardingFlow() {
  const params = useSearchParams();
  const slug = params.get("repo")?.trim() || "";
  const [ready, setReady] = useState(false);
  const [data, setData] = useState<OnboardingData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!slug) return;
    const [owner, name] = slug.split("/");
    fetch(`${process.env.NEXT_PUBLIC_API_URL}/explain`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: `https://github.com/${slug}` }),
    })
      .then((r) => {
        if (!r.ok) throw new Error(`API error ${r.status}`);
        return r.json();
      })
      .then((json) => {
        setData({
          ...json,
          repo: {
            owner,
            name,
            url: `https://github.com/${slug}`,
            tagline: json.oneLiner ?? "",
            stars: "—",
            language: "—",
          },
          // Fields not yet returned by the backend fall back to mock shape
          beforeYouDive: json.beforeYouDive ?? [],
          architecture: json.architecture ?? mockData.architecture,
          requestFlow: json.requestFlow ?? mockData.requestFlow,
          ifIJoined: json.ifIJoined ?? mockData.ifIJoined,
          video: json.video ?? mockData.video,
        });
      })
      .catch((e) => setError(e.message));
  }, [slug]);

  if (error) {
    return (
      <div className="flex min-h-screen items-center justify-center text-ink-soft">
        {error}
      </div>
    );
  }

  if (!ready) {
    return <LoadingScreen repo={slug} onDone={() => setReady(true)} />;
  }

  return <Onboarding data={data ?? mockData} />;
}
```

> The `LoadingScreen` already has its own timer — `onDone` fires when the animation finishes. The fetch runs in parallel so by the time the animation ends the data is usually ready.

### 3. CORS

The backend already allows all origins (`allow_origins=["*"]`), so no proxy config is needed during development.

### 4. Production

Set `NEXT_PUBLIC_API_URL` to your deployed backend URL (e.g. `https://api.yourdomain.com`) in your hosting provider's environment settings.

---

## Architecture

```
POST /explain
    │
    ├── GitHubService          fetch repo metadata, README, root contents, key files
    │
    ├── RepositoryAnalyzer     pure Python heuristics — framework, language, entry points, etc.
    │
    ├── PromptBuilder          assembles facts + schema into a single prompt
    │
    ├── QwenService            calls Qwen, retries on failure, recovers JSON from response
    │
    └── (Exa fallback)         enriches context when README is missing or too short
```

## Running Tests

```bash
pytest tests/ -v
```
