from dataclasses import dataclass, field


@dataclass(frozen=True)
class ToolCall:
    """The model asks us to run one tool. Our own type: no OpenAI names here."""

    call_id: str        # we send it back with the result, so the model can match them
    name: str
    arguments: dict


@dataclass(frozen=True)
class ToolResult:
    """What a tool answered, sent back to the model."""

    call_id: str
    output: str


@dataclass(frozen=True)
class Reply:
    """One answer from the model: either tool calls to run, or final text."""

    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)


# A conversation is a list of: str (our message to the model), ToolCall, ToolResult.
