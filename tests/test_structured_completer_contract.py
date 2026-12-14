"""Contract tests for StructuredCompleter: the Liskov Substitution Principle, checked.

Every test runs once with FakeAIProvider and once with OpenAIProvider. IdeaService may get
either one, so both must behave the same way: the same kind of answer when things work,
and only AIProviderError when they don't. No test reaches the internet.
"""
import json
from types import SimpleNamespace

import openai
import pytest

from app.ai.ai_provider import AIProviderError
from app.ai.fake_ai_provider import FakeAIProvider
from app.ai.idea_schema import IDEAS_SCHEMA, ideas_from_json
from app.ai.openai_provider import OpenAIProvider
from app.ai.structured_completer import StructuredCompleter

GOOD_ANSWER = {"ideas": [
    {"title": "Book a hall", "why": "Space for everyone", "estimated_cost": 4000},
    {"title": "Hire a band", "why": "Music for dancing", "estimated_cost": 2500},
    {"title": "Order flowers", "why": "For the tables", "estimated_cost": 600},
]}


class FakeResponses:
    """Stands in for client.responses: returns canned text, or raises, and remembers each call."""

    def __init__(self, text=None, error=None):
        self.text = text
        self.error = error
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        return SimpleNamespace(output_text=self.text)


def make(kind, answer=GOOD_ANSWER, failing=False, raw_text=None):
    """One provider of the given kind, set up to answer, or to fail."""
    if kind == "fake":
        return FakeAIProvider(structured_reply=answer, error=AIProviderError("down") if failing else None)
    text = raw_text if raw_text is not None else json.dumps(answer)
    responses = FakeResponses(text=text, error=openai.OpenAIError("connection lost") if failing else None)
    return OpenAIProvider(api_key="test-key", model="test-model", client=SimpleNamespace(responses=responses))


@pytest.fixture(params=["fake", "openai"])
def kind(request):
    return request.param


# ---- Same type ----

def test_is_a_structured_completer(kind):
    assert isinstance(make(kind), StructuredCompleter)


# ---- Don't promise less: a good answer comes back as a dict our mapper accepts ----

def test_returns_a_dict(kind):
    assert isinstance(make(kind).complete_structured("rules", "ideas please", IDEAS_SCHEMA), dict)


def test_the_answer_maps_to_ideas(kind):
    data = make(kind).complete_structured("rules", "ideas please", IDEAS_SCHEMA)

    assert [idea.title for idea in ideas_from_json(data)] == ["Book a hall", "Hire a band", "Order flowers"]


def test_can_be_called_more_than_once(kind):
    provider = make(kind)

    provider.complete_structured("rules", "ideas", IDEAS_SCHEMA)

    assert provider.complete_structured("rules", "more ideas", IDEAS_SCHEMA) == GOOD_ANSWER


# ---- Don't demand more: any prompt the interface allows is accepted ----

def test_accepts_a_long_prompt(kind):
    assert make(kind).complete_structured("rules", "ideas " * 500, IDEAS_SCHEMA) == GOOD_ANSWER


# ---- No new surprises: every failure is an AIProviderError, never an openai error ----

def test_failure_raises_ai_provider_error(kind):
    with pytest.raises(AIProviderError):
        make(kind, failing=True).complete_structured("rules", "ideas", IDEAS_SCHEMA)


def test_failure_is_never_an_openai_error(kind):
    try:
        make(kind, failing=True).complete_structured("rules", "ideas", IDEAS_SCHEMA)
    except Exception as error:
        assert not isinstance(error, openai.OpenAIError)


# ---- OpenAIProvider only: what the real API can send that the fake never does ----

@pytest.mark.parametrize("raw_text", ["Here are some ideas: book a hall.", "", "[1, 2, 3]"])
def test_text_that_is_not_a_json_object_is_an_ai_provider_error(raw_text):
    with pytest.raises(AIProviderError):
        make("openai", raw_text=raw_text).complete_structured("rules", "ideas", IDEAS_SCHEMA)


def test_openai_gets_the_schema_in_strict_mode():
    provider = make("openai")

    provider.complete_structured("rules", "ideas please", IDEAS_SCHEMA)

    sent = provider._client.responses.calls[0]
    assert sent["text"]["format"]["type"] == "json_schema"
    assert sent["text"]["format"]["schema"] == IDEAS_SCHEMA
    assert sent["text"]["format"]["strict"] is True


def test_no_api_key_is_an_ai_provider_error():
    with pytest.raises(AIProviderError):
        OpenAIProvider(api_key=None).complete_structured("rules", "ideas", IDEAS_SCHEMA)
