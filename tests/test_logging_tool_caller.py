import logging

import pytest

from app.agent.messages import Reply, ToolCall
from app.ai.ai_provider import AIProviderError
from app.ai.fake_tool_caller import FakeToolCaller
from app.ai.logging_tool_caller import LoggingToolCaller

LOGGER = logging.getLogger("test-agent")


def logged(inner):
    return LoggingToolCaller(inner, LOGGER)


def test_the_reply_passes_through_unchanged():
    inner = FakeToolCaller([Reply(text="All set.")])

    reply = logged(inner).complete_with_tools("rules", ["Plan it"], [])

    assert reply == Reply(text="All set.")
    assert len(inner.requests) == 1                     # the wrapped caller was asked exactly once
    assert inner.requests[0]["conversation"] == ["Plan it"]


def test_each_tool_call_is_logged(caplog):
    call = ToolCall("c1", "add_checklist_item", {"title": "Order flowers"})
    inner = FakeToolCaller([Reply(tool_calls=[call])])

    with caplog.at_level(logging.INFO, logger="test-agent"):
        logged(inner).complete_with_tools("rules", ["Plan it"], [])

    assert "add_checklist_item" in caplog.text and "Order flowers" in caplog.text


def test_the_final_answer_is_logged(caplog):
    with caplog.at_level(logging.INFO, logger="test-agent"):
        logged(FakeToolCaller([Reply(text="Nothing missing.")])).complete_with_tools("rules", ["Plan it"], [])

    assert "Nothing missing." in caplog.text


def test_an_error_is_logged_and_passed_on(caplog):
    inner = FakeToolCaller(error=AIProviderError("network down"))

    with caplog.at_level(logging.INFO, logger="test-agent"):
        with pytest.raises(AIProviderError):
            logged(inner).complete_with_tools("rules", ["Plan it"], [])

    assert "network down" in caplog.text


def test_the_app_wraps_the_agents_caller(app):
    caller = app.extensions["agent_service"]._caller

    assert isinstance(caller, LoggingToolCaller)
