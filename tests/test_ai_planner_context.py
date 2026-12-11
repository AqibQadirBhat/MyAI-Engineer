from types import SimpleNamespace

from app.agent.ai_planner import AIPlanner


class FakeProvider:
    def __init__(self):
        self.prompt = None

    def generate(self, prompt):
        self.prompt = prompt
        return '{"actions": []}'


def create_test_planner():
    provider = FakeProvider()
    registry = SimpleNamespace(schemas=lambda: [])
    planner = AIPlanner(provider, registry)

    expected_plan = object()
    planner.validator.create_plan = lambda goal, actions: expected_plan

    return planner, provider, expected_plan


def test_ai_planner_includes_project_context():
    planner, provider, expected_plan = create_test_planner()

    context = {
        "root": "/workspace/project",
        "overview": {"languages": {"Python": 12}},
        "technology": {"frameworks": ["FastAPI"]},
    }

    result = planner.create_plan(
        "Add an API endpoint",
        project_context=context,
    )

    assert result is expected_plan
    assert "PROJECT CONTEXT:" in provider.prompt
    assert "/workspace/project" in provider.prompt
    assert "FastAPI" in provider.prompt
    assert "Python" in provider.prompt
    assert "Add an API endpoint" in provider.prompt


def test_ai_planner_remains_compatible_without_project_context():
    planner, provider, expected_plan = create_test_planner()

    result = planner.create_plan("Calculate a value")

    assert result is expected_plan
    assert "No project context provided." in provider.prompt
    assert "Calculate a value" in provider.prompt
