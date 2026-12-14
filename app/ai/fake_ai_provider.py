import copy

from app.ai.ai_provider import AIProvider, AIProviderError
from app.ai.structured_completer import StructuredCompleter

CANNED_REPLY = """1. Choose a theme that matches the season
2. Book the hall early
3. Plan a simple, elegant menu"""

CANNED_IDEAS = {
    "ideas": [
        {"title": "Book the hall early", "why": "Good halls fill up months ahead.", "estimated_cost": 4000},
        {"title": "Hire a photographer", "why": "The family will want to remember the day.", "estimated_cost": 1500},
        {"title": "Plan a simple, elegant menu", "why": "Fewer dishes, done well, keep the cost down.", "estimated_cost": 3000},
    ]
}


class FakeAIProvider(AIProvider, StructuredCompleter):
    """Used in tests: answers instantly, costs nothing, and remembers what it was asked."""

    def __init__(self, reply: str = CANNED_REPLY, error: AIProviderError | None = None,
                 structured_reply: dict | None = None):
        self.reply = reply
        self.error = error
        self.structured_reply = CANNED_IDEAS if structured_reply is None else structured_reply
        self.prompts: list[str] = []
        self.instructions: list[str] = []
        self.schemas: list[dict] = []

    def complete(self, instructions: str, prompt: str) -> str:
        self.prompts.append(prompt)
        self.instructions.append(instructions)
        if self.error is not None:
            raise self.error
        return self.reply

    def complete_structured(self, instructions: str, prompt: str, schema: dict) -> dict:
        self.prompts.append(prompt)
        self.instructions.append(instructions)
        self.schemas.append(schema)
        if self.error is not None:
            raise self.error
        return copy.deepcopy(self.structured_reply)   # a fresh copy every time, like a real answer
