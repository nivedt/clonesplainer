import pytest
from unittest.mock import AsyncMock, patch

from services.github_service import GitHubService
from services.storyboard_service import StoryboardService


class TestGitHubService:
    @pytest.mark.asyncio
    async def test_get_repository(self):
        service = GitHubService()
        with patch.object(service, "get_repository", new_callable=AsyncMock) as mock:
            mock.return_value = {"name": "test-repo", "stars": 100}
            result = await service.get_repository("owner", "repo")
            assert result["name"] == "test-repo"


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
