import json

import openai

from app.agent.messages import Reply, ToolCall, ToolResult
from app.ai.ai_provider import AIProvider, AIProviderError
from app.ai.structured_completer import StructuredCompleter
from app.ai.tool_caller import ToolCaller


class OpenAIProvider(AIProvider, ToolCaller, StructuredCompleter):
    """Makes the OpenAI SDK look like our three interfaces. The only file that imports openai."""

    def __init__(self, api_key: str | None, model: str = "gpt-5.6-luna", client=None):
        self._model = model
        if client is not None:
            self._client = client
        elif api_key:
            self._client = openai.OpenAI(api_key=api_key, timeout=30)
        else:
            self._client = None

    def complete(self, instructions: str, prompt: str) -> str:
        if self._client is None:
            raise AIProviderError("OPENAI_API_KEY is not set")
        try:
            response = self._client.responses.create(
                model=self._model,
                instructions=instructions,
                input=prompt,
            )
        except openai.OpenAIError as error:
            raise AIProviderError(str(error)) from error
        return response.output_text

    def complete_structured(self, instructions: str, prompt: str, schema: dict) -> dict:
        if self._client is None:
            raise AIProviderError("OPENAI_API_KEY is not set")
        try:
            response = self._client.responses.create(
                model=self._model,
                instructions=instructions,
                input=prompt,
                text={"format": {"type": "json_schema", "name": "answer",
                                 "schema": schema, "strict": True}},   # the model must answer in this shape
            )
        except openai.OpenAIError as error:
            raise AIProviderError(str(error)) from error
        try:
            data = json.loads(response.output_text or "")             # a refusal has no JSON text
        except ValueError as error:
            raise AIProviderError("The AI's answer was not valid JSON") from error
        if not isinstance(data, dict):
            raise AIProviderError("The AI's answer was not a JSON object")
        return data

    def complete_with_tools(self, instructions, conversation, tools) -> Reply:
        if self._client is None:
            raise AIProviderError("OPENAI_API_KEY is not set")
        try:
            response = self._client.responses.create(
                model=self._model,
                instructions=instructions,
                input=[to_openai(message) for message in conversation],     # our types -> theirs
                tools=[tool_spec(tool) for tool in tools],
            )
        except openai.OpenAIError as error:
            raise AIProviderError(str(error)) from error
        calls = [ToolCall(item.call_id, item.name, parse_arguments(item.arguments))
                 for item in response.output if item.type == "function_call"]   # theirs -> ours
        return Reply(text=response.output_text or "", tool_calls=calls)


def tool_spec(tool) -> dict:
    return {"type": "function", "name": tool.name,
            "description": tool.description, "parameters": tool.parameters}


def to_openai(message) -> dict:
    """Turn one message of our conversation into the dict the OpenAI Responses API expects.

    The API does not remember earlier steps of the agent loop, so every step sends the
    whole conversation again, including the model's own earlier tool calls.
    """
    if isinstance(message, ToolCall):
        # The model asked us to run a tool in an earlier step.
        # OpenAI wants the arguments as a JSON string, not a dict.
        return {"type": "function_call", "call_id": message.call_id,
                "name": message.name, "arguments": json.dumps(message.arguments)}
    if isinstance(message, ToolResult):
        # What the tool answered. The call_id matches it to the ToolCall above,
        # so the model knows which answer belongs to which call.
        return {"type": "function_call_output", "call_id": message.call_id, "output": message.output}
    # Anything else is a plain string from us, e.g. the first message with the checklist.
    return {"role": "user", "content": message}


def parse_arguments(text) -> dict:
    try:
        arguments = json.loads(text or "{}")
    except ValueError:
        return {}
    return arguments if isinstance(arguments, dict) else {}
