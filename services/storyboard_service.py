from dataclasses import dataclass


@dataclass
class Scene:
    id: int
    title: str
    description: str
    narration: str
    visual_prompt: str


class StoryboardService:
    def __init__(self):
        self.scenes: list[Scene] = []

    def create_storyboard(self, content: str, num_scenes: int = 5) -> list[Scene]:
        """Generate a storyboard from content."""
        # TODO: Implement actual storyboard generation logic
        self.scenes = [
            Scene(
                id=i + 1,
                title=f"Scene {i + 1}",
                description=f"Description for scene {i + 1}",
                narration=f"Narration for scene {i + 1}",
                visual_prompt=f"Visual prompt for scene {i + 1}",
            )
            for i in range(num_scenes)
        ]
        return self.scenes

    def get_scene(self, scene_id: int) -> Scene | None:
        """Get a specific scene by ID."""
        for scene in self.scenes:
            if scene.id == scene_id:
                return scene
        return None

    def to_dict(self) -> list[dict]:
        """Convert storyboard to dictionary format."""
        return [
            {
                "id": scene.id,
                "title": scene.title,
                "description": scene.description,
                "narration": scene.narration,
                "visual_prompt": scene.visual_prompt,
            }
            for scene in self.scenes
        ]
