from types import SimpleNamespace

import openai
import pytest

from app.agent.messages import ToolCall, ToolResult
from app.agent.tools import AddChecklistItemTool
from app.ai.ai_provider import AIProviderError
from app.ai.openai_provider import OpenAIProvider


class FakeClient:
    """Stands in for openai.OpenAI(): records the request, returns a canned response."""

    def __init__(self, output=(), output_text="", error=None):
        self.kwargs = None
        self._response = SimpleNamespace(output=list(output), output_text=output_text)
        self._error = error
        self.responses = self

    def create(self, **kwargs):
        self.kwargs = kwargs
        if self._error:
            raise self._error
        return self._response


def function_call(call_id, name, arguments):
    return SimpleNamespace(type="function_call", call_id=call_id, name=name, arguments=arguments)


def test_our_conversation_and_tools_become_openai_input():
    client = FakeClient(output_text="ok")
    provider = OpenAIProvider(api_key=None, model="m", client=client)
    conversation = ["Plan it", ToolCall("c1", "add_checklist_item", {"title": "Flowers"}), ToolResult("c1", "Added: Flowers")]

    provider.complete_with_tools("rules", conversation, [AddChecklistItemTool(1, [])])

    assert client.kwargs["input"] == [
        {"role": "user", "content": "Plan it"},
        {"type": "function_call", "call_id": "c1", "name": "add_checklist_item", "arguments": '{"title": "Flowers"}'},
        {"type": "function_call_output", "call_id": "c1", "output": "Added: Flowers"},
    ]
    assert client.kwargs["tools"][0]["type"] == "function"
    assert client.kwargs["tools"][0]["name"] == "add_checklist_item"
    assert client.kwargs["instructions"] == "rules"


def test_openai_function_calls_become_our_tool_calls():
    client = FakeClient(output=[SimpleNamespace(type="reasoning"),
                                function_call("c7", "add_checklist_item", '{"title": "Book a band"}')])
    reply = OpenAIProvider(api_key=None, client=client).complete_with_tools("rules", ["Plan it"], [])

    assert reply.tool_calls == [ToolCall("c7", "add_checklist_item", {"title": "Book a band"})]


def test_broken_arguments_become_an_empty_dict():
    client = FakeClient(output=[function_call("c8", "list_checklist", "{not json")])
    reply = OpenAIProvider(api_key=None, client=client).complete_with_tools("rules", ["Plan it"], [])

    assert reply.tool_calls[0].arguments == {}


def test_final_text_has_no_tool_calls():
    reply = OpenAIProvider(api_key=None, client=FakeClient(output_text="All set.")).complete_with_tools("r", ["Plan"], [])

    assert reply.text == "All set." and reply.tool_calls == []


def test_openai_errors_become_our_error():
    client = FakeClient(error=openai.OpenAIError("quota"))

    with pytest.raises(AIProviderError):
        OpenAIProvider(api_key=None, client=client).complete_with_tools("r", ["Plan"], [])


def test_no_key_is_our_error():
    with pytest.raises(AIProviderError):
        OpenAIProvider(api_key=None).complete_with_tools("r", ["Plan"], [])
