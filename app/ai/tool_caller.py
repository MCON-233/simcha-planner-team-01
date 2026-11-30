from abc import ABC, abstractmethod

from app.agent.messages import Reply
from app.agent.tool import Tool


class ToolCaller(ABC):
    """Anything that can run one step of a conversation in which the model may ask for tools.

    Kept apart from AIProvider on purpose (Interface Segregation): IdeaService only
    needs complete(), so it should not depend on tool calling, and the fakes and
    wrappers of AIProvider should not have to implement it.
    """

    @abstractmethod
    def complete_with_tools(self, instructions: str, conversation: list, tools: list[Tool]) -> Reply:
        """Send the conversation so far and the tools the model may use.
        Return the model's Reply. Raise AIProviderError if there is no reply."""
