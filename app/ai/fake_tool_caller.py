from app.agent.messages import Reply
from app.ai.ai_provider import AIProviderError
from app.ai.tool_caller import ToolCaller


class FakeToolCaller(ToolCaller):
    """Used in tests: plays back a script of replies and remembers every request.

    When the script runs out it raises the error, if one was given;
    otherwise it answers "Done." with no tool calls, so the agent stops.
    """

    def __init__(self, replies: list[Reply] | None = None, error: AIProviderError | None = None):
        self.replies = list(replies or [])
        self.error = error
        self.requests: list[dict] = []

    def complete_with_tools(self, instructions, conversation, tools) -> Reply:
        self.requests.append({"instructions": instructions,
                              "conversation": list(conversation),       # a copy: the loop keeps adding to it
                              "tools": [tool.name for tool in tools]})
        if self.replies:
            return self.replies.pop(0)
        if self.error is not None:
            raise self.error                                             # e.g. the network fails halfway
        return Reply(text="Done.")                                       # script finished: the model stops
