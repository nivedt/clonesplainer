SYSTEM_PROMPT = """You are a senior engineer onboarding a new developer to a codebase.
Return ONLY valid JSON — no markdown, no explanation, no code fences.
Do not invent information. Use only the supplied facts.
If something is not obvious from the repository, say "Not obvious from repository."
For accent fields choose one of: blue, green, orange.
"""

SCHEMA = """{
  "oneLiner": "one sentence describing the project",
  "whatItDoes": ["2-3 plain English sentences explaining what the project does"],
  "whyItExists": {"problem": "the problem it solves", "audience": "who it is for"},
  "beforeYouDive": [{"title": "important context heading", "body": "explanation"}],
  "keyFiles": [{"path": "file path", "role": "short role label", "why": "why this file matters"}],
  "folders": [{"name": "folder name", "path": "folder path", "blurb": "plain English description"}],
  "technologies": [{"name": "tech name", "role": "what it does in this project"}],
  "confusions": [{"title": "confusing thing", "note": "explanation", "accent": "blue"}],
  "ifIJoined": {
    "read": [{"path": "file path", "reason": "why read this first"}],
    "then": ["action step 1", "action step 2"]
  }
}"""


def build_prompt(context: dict, analysis: dict) -> str:
    repo = context.get("repo", {})
    readme = context.get("readme", "") or "No README found."
    root_files = context.get("root_files", [])

    meta_lines = [
        f"Name: {repo.get('name', 'Unknown')}",
        f"Description: {repo.get('description') or 'None provided'}",
        f"Stars: {repo.get('stargazers_count', 0)}",
        f"Language: {analysis.get('language') or 'Unknown'}",
        f"Framework: {analysis.get('framework') or 'Unknown'}",
        f"Project type: {analysis.get('project_type') or 'Unknown'}",
        f"Package manager: {analysis.get('package_manager') or 'Unknown'}",
        f"Build system: {analysis.get('build_system') or 'Unknown'}",
        f"Entry points: {', '.join(analysis.get('entry_points') or []) or 'None detected'}",
        f"Important folders: {', '.join(analysis.get('important_folders') or []) or 'None detected'}",
        f"Technologies: {', '.join(analysis.get('technologies') or []) or 'None detected'}",
    ]

    return "\n".join([
        SYSTEM_PROMPT,
        "## Repository Metadata",
        "\n".join(meta_lines),
        "",
        "## Root Files",
        ", ".join(root_files[:80]),
        "",
        "## README",
        readme[:5000],
        "",
        "## Required JSON Schema",
        SCHEMA,
    ])
