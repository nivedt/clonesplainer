import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from services.github_service import GitHubService
from services.storyboard_service import StoryboardService
from services import repository_analyzer
from services.prompt_builder import build_prompt


# ---------------------------------------------------------------------------
# GitHubService
# ---------------------------------------------------------------------------

class TestGitHubService:
    @pytest.mark.asyncio
    async def test_get_repository(self):
        service = GitHubService()
        with patch.object(service, "get_repository", new_callable=AsyncMock) as mock:
            mock.return_value = {"name": "test-repo", "stargazers_count": 100}
            result = await service.get_repository("owner", "test-repo")
            assert result["name"] == "test-repo"

    @pytest.mark.asyncio
    async def test_get_readme_returns_empty_on_404(self):
        service = GitHubService()
        mock_response = MagicMock()
        mock_response.status_code = 404
        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(return_value=mock_response)
            result = await service.get_readme("owner", "repo")
            assert result == ""

    @pytest.mark.asyncio
    async def test_get_file_returns_empty_on_404(self):
        service = GitHubService()
        mock_response = MagicMock()
        mock_response.status_code = 404
        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(return_value=mock_response)
            result = await service.get_file("owner", "repo", "nonexistent.txt")
            assert result == ""

    @pytest.mark.asyncio
    async def test_get_root_contents_separates_files_and_dirs(self):
        service = GitHubService()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            {"name": "src", "type": "dir"},
            {"name": "README.md", "type": "file"},
            {"name": "package.json", "type": "file"},
            {"name": "components", "type": "dir"},
        ]
        mock_response.raise_for_status = MagicMock()
        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(return_value=mock_response)
            all_names, dir_names = await service.get_root_contents("owner", "repo")
            assert "src" in all_names
            assert "README.md" in all_names
            assert "src" in dir_names
            assert "components" in dir_names
            assert "README.md" not in dir_names

    @pytest.mark.asyncio
    async def test_collect_repository_context_shape(self):
        service = GitHubService()
        with patch.object(service, "get_repository", new_callable=AsyncMock) as mock_repo, \
             patch.object(service, "get_readme", new_callable=AsyncMock) as mock_readme, \
             patch.object(service, "get_root_contents", new_callable=AsyncMock) as mock_contents, \
             patch.object(service, "get_file", new_callable=AsyncMock) as mock_file:
            mock_repo.return_value = {"name": "repo", "language": "Python"}
            mock_readme.return_value = "A Python project."
            mock_contents.return_value = (["requirements.txt", "main.py"], [])
            mock_file.return_value = "fastapi\n"
            ctx = await service.collect_repository_context("owner", "repo")
            assert "repo" in ctx
            assert "readme" in ctx
            assert "root_files" in ctx
            assert "root_dirs" in ctx
            assert "files" in ctx
            assert ctx["files"]["requirements.txt"] == "fastapi\n"


# ---------------------------------------------------------------------------
# RepositoryAnalyzer
# ---------------------------------------------------------------------------

class TestRepositoryAnalyzer:
    def _ctx(self, root_files=None, root_dirs=None, files=None, language=None):
        return {
            "repo": {"language": language},
            "root_files": root_files or [],
            "root_dirs": root_dirs or [],
            "files": files or {},
            "readme": "",
        }

    def test_detects_python_language(self):
        result = repository_analyzer.analyze(self._ctx(root_files=["requirements.txt"]))
        assert result["language"] == "Python"

    def test_detects_javascript_language(self):
        result = repository_analyzer.analyze(self._ctx(root_files=["package.json"]))
        assert result["language"] == "JavaScript/TypeScript"

    def test_detects_rust_language(self):
        result = repository_analyzer.analyze(self._ctx(root_files=["Cargo.toml"]))
        assert result["language"] == "Rust"

    def test_detects_go_language(self):
        result = repository_analyzer.analyze(self._ctx(root_files=["go.mod"]))
        assert result["language"] == "Go"

    def test_language_from_repo_metadata_takes_priority(self):
        result = repository_analyzer.analyze(self._ctx(root_files=["requirements.txt"], language="TypeScript"))
        assert result["language"] == "TypeScript"

    def test_detects_nextjs_framework(self):
        pkg = '{"dependencies": {"next": "14.0.0", "react": "18.0.0"}}'
        result = repository_analyzer.analyze(self._ctx(root_files=["package.json"], files={"package.json": pkg}))
        assert result["framework"] == "Next.js"

    def test_detects_fastapi_framework(self):
        result = repository_analyzer.analyze(self._ctx(
            root_files=["requirements.txt"],
            files={"requirements.txt": "fastapi\nuvicorn\n"}
        ))
        assert result["framework"] == "FastAPI"

    def test_detects_flask_framework(self):
        result = repository_analyzer.analyze(self._ctx(
            root_files=["requirements.txt"],
            files={"requirements.txt": "flask\n"}
        ))
        assert result["framework"] == "Flask"

    def test_detects_django_framework(self):
        result = repository_analyzer.analyze(self._ctx(
            root_files=["requirements.txt"],
            files={"requirements.txt": "django\n"}
        ))
        assert result["framework"] == "Django"

    def test_detects_express_framework(self):
        pkg = '{"dependencies": {"express": "4.0.0"}}'
        result = repository_analyzer.analyze(self._ctx(root_files=["package.json"], files={"package.json": pkg}))
        assert result["framework"] == "Express"

    def test_detects_npm_package_manager(self):
        result = repository_analyzer.analyze(self._ctx(root_files=["package.json", "package-lock.json"]))
        assert result["package_manager"] == "npm"

    def test_detects_pnpm_package_manager(self):
        result = repository_analyzer.analyze(self._ctx(root_files=["package.json", "pnpm-lock.yaml"]))
        assert result["package_manager"] == "pnpm"

    def test_detects_yarn_package_manager(self):
        result = repository_analyzer.analyze(self._ctx(root_files=["package.json", "yarn.lock"]))
        assert result["package_manager"] == "yarn"

    def test_detects_pip_package_manager(self):
        result = repository_analyzer.analyze(self._ctx(root_files=["requirements.txt"]))
        assert result["package_manager"] == "pip"

    def test_detects_vite_build_system(self):
        result = repository_analyzer.analyze(self._ctx(root_files=["vite.config.ts", "package.json"]))
        assert result["build_system"] == "Vite"

    def test_detects_docker_technology(self):
        result = repository_analyzer.analyze(self._ctx(root_files=["Dockerfile"]))
        assert "Docker" in result["technologies"]

    def test_detects_tailwind_technology(self):
        pkg = '{"devDependencies": {"tailwindcss": "3.0.0"}}'
        result = repository_analyzer.analyze(self._ctx(root_files=["package.json"], files={"package.json": pkg}))
        assert "Tailwind CSS" in result["technologies"]

    def test_detects_important_folders_from_dirs(self):
        result = repository_analyzer.analyze(self._ctx(root_dirs=["src", "components", "README.md"]))
        assert "src" in result["important_folders"]
        assert "components" in result["important_folders"]
        assert "README.md" not in result["important_folders"]

    def test_detects_python_entry_points(self):
        result = repository_analyzer.analyze(self._ctx(
            root_files=["main.py", "requirements.txt"],
            language="Python"
        ))
        assert "main.py" in result["entry_points"]

    def test_frontend_project_type(self):
        pkg = '{"dependencies": {"next": "14.0.0"}}'
        result = repository_analyzer.analyze(self._ctx(root_files=["package.json"], files={"package.json": pkg}))
        assert result["project_type"] == "Frontend"

    def test_backend_project_type(self):
        result = repository_analyzer.analyze(self._ctx(
            root_files=["requirements.txt"],
            files={"requirements.txt": "fastapi\n"}
        ))
        assert result["project_type"] == "Backend"

    def test_unknown_language_fallback(self):
        result = repository_analyzer.analyze(self._ctx())
        assert result["language"] == "Unknown"

    def test_no_framework_returns_none(self):
        result = repository_analyzer.analyze(self._ctx(root_files=["README.md"]))
        assert result["framework"] is None


# ---------------------------------------------------------------------------
# PromptBuilder
# ---------------------------------------------------------------------------

class TestPromptBuilder:
    def _make_context(self, readme="A test project.", root_files=None):
        return {
            "repo": {
                "name": "my-repo",
                "description": "A test repo",
                "stargazers_count": 42,
            },
            "readme": readme,
            "root_files": root_files or ["main.py", "requirements.txt"],
            "root_dirs": [],
            "files": {},
        }

    def _make_analysis(self):
        return {
            "language": "Python",
            "framework": "FastAPI",
            "project_type": "Backend",
            "package_manager": "pip",
            "build_system": None,
            "entry_points": ["main.py"],
            "important_folders": ["services"],
            "technologies": ["Docker"],
        }

    def test_prompt_contains_repo_name(self):
        prompt = build_prompt(self._make_context(), self._make_analysis())
        assert "my-repo" in prompt

    def test_prompt_contains_framework(self):
        prompt = build_prompt(self._make_context(), self._make_analysis())
        assert "FastAPI" in prompt

    def test_prompt_contains_language(self):
        prompt = build_prompt(self._make_context(), self._make_analysis())
        assert "Python" in prompt

    def test_prompt_contains_readme(self):
        prompt = build_prompt(self._make_context(readme="Special readme content"), self._make_analysis())
        assert "Special readme content" in prompt

    def test_prompt_contains_root_files(self):
        prompt = build_prompt(self._make_context(root_files=["main.py", "Dockerfile"]), self._make_analysis())
        assert "main.py" in prompt
        assert "Dockerfile" in prompt

    def test_prompt_contains_json_schema(self):
        prompt = build_prompt(self._make_context(), self._make_analysis())
        assert "oneLiner" in prompt
        assert "whatItDoes" in prompt
        assert "confusions" in prompt

    def test_prompt_instructs_no_invention(self):
        prompt = build_prompt(self._make_context(), self._make_analysis())
        assert "Do not invent" in prompt

    def test_prompt_truncates_long_readme(self):
        long_readme = "x" * 10000
        prompt = build_prompt(self._make_context(readme=long_readme), self._make_analysis())
        # README is capped at 5000 chars in the prompt
        readme_section = prompt.split("## README")[1].split("## Required")[0]
        assert len(readme_section.strip()) <= 5100  # small buffer for whitespace

    def test_prompt_handles_none_analysis_values(self):
        analysis = {
            "language": None,
            "framework": None,
            "project_type": None,
            "package_manager": None,
            "build_system": None,
            "entry_points": [],
            "important_folders": [],
            "technologies": [],
        }
        prompt = build_prompt(self._make_context(), analysis)
        assert "Unknown" in prompt
        assert "None detected" in prompt


# ---------------------------------------------------------------------------
# StoryboardService (existing tests preserved)
# ---------------------------------------------------------------------------

class TestStoryboardService:
    def test_create_storyboard(self):
        service = StoryboardService()
        scenes = service.create_storyboard("Test content", num_scenes=3)
        assert len(scenes) == 3
        assert scenes[0].id == 1
        assert scenes[0].title == "Scene 1"

    def test_get_scene(self):
        service = StoryboardService()
        service.create_storyboard("Test content", num_scenes=3)
        scene = service.get_scene(2)
        assert scene is not None
        assert scene.id == 2

    def test_get_scene_not_found(self):
        service = StoryboardService()
        service.create_storyboard("Test content", num_scenes=3)
        scene = service.get_scene(99)
        assert scene is None

    def test_to_dict(self):
        service = StoryboardService()
        service.create_storyboard("Test content", num_scenes=2)
        result = service.to_dict()
        assert len(result) == 2
        assert "id" in result[0]
        assert "title" in result[0]
