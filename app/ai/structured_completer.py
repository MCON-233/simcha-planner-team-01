from abc import ABC, abstractmethod


class StructuredCompleter(ABC):
    """Anything that can ask a language model for an answer in a JSON shape we define.

    A third small interface (Interface Segregation): IdeaService needs only this,
    the agent needs only ToolCaller, and nobody has to implement what they don't use.
    """

    @abstractmethod
    def complete_structured(self, instructions: str, prompt: str, schema: dict) -> dict:
        """Return the model's answer as a dict that follows the schema.
        Raise AIProviderError if there is no answer, or it is not valid JSON."""
