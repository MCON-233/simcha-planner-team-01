from datetime import date, timedelta

import pytest

from app.ai.ai_provider import AIProviderError
from app.ai.fake_ai_provider import FakeAIProvider
from app.ai.idea_schema import IDEAS_SCHEMA
from app.domain.event import Event
from app.domain.idea import Idea
from app.repositories.in_memory_event_repository import InMemoryEventRepository
from app.services.idea_service import IdeaService, build_prompt


def future(days=30):
    return date.today() + timedelta(days=days)


@pytest.fixture
def repo():
    return InMemoryEventRepository()


@pytest.fixture
def ai():
    return FakeAIProvider()


@pytest.fixture
def ideas(repo, ai):
    return IdeaService(repo, ai)


@pytest.fixture
def bar_mitzvah(repo):
    return repo.add(Event("bar_mitzvah", future(), guest_count=150, budget=12000))


def test_prompt_uses_the_event_details():
    prompt = build_prompt(Event("bar_mitzvah", future(), guest_count=150, budget=12000))

    assert "Bar mitzvah" in prompt
    assert "150" in prompt
    assert "$12,000" in prompt


def test_suggest_ideas_returns_ideas(ideas, bar_mitzvah):
    result = ideas.suggest_ideas(bar_mitzvah.id)

    assert all(isinstance(idea, Idea) for idea in result)
    assert [idea.title for idea in result] == [
        "Book the hall early", "Hire a photographer", "Plan a simple, elegant menu",
    ]


def test_suggest_ideas_asks_for_the_ideas_schema(ideas, ai, bar_mitzvah):
    ideas.suggest_ideas(bar_mitzvah.id)

    assert ai.schemas == [IDEAS_SCHEMA]
    assert "Bar mitzvah" in ai.prompts[0]


def test_unknown_event_returns_none_and_does_not_call_the_ai(ideas, ai):
    assert ideas.suggest_ideas(999) is None
    assert ai.prompts == []


def test_ai_failure_is_passed_on(ideas, ai, bar_mitzvah):
    ai.error = AIProviderError("no credit")

    with pytest.raises(AIProviderError):
        ideas.suggest_ideas(bar_mitzvah.id)


def test_an_answer_that_does_not_fit_is_an_ai_provider_error(ideas, ai, bar_mitzvah):
    ai.structured_reply = {"ideas": "Book a hall and hire a band."}   # prose where a list belongs

    with pytest.raises(AIProviderError):
        ideas.suggest_ideas(bar_mitzvah.id)


def test_each_simcha_gets_its_own_instructions(ideas, ai, repo):
    vort = repo.add(Event("vort", future(), guest_count=40, budget=2000))
    sheva = repo.add(Event("sheva_brachos", future(), guest_count=30, budget=1500))

    ideas.suggest_ideas(vort.id)
    ideas.suggest_ideas(sheva.id)

    assert "vort" in ai.instructions[0]
    assert "sheva brachos" in ai.instructions[1]
