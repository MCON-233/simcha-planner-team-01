from datetime import date, timedelta

import pytest

from app import create_app
from app.ai.ai_provider import AIProviderError
from app.ai.fake_ai_provider import FakeAIProvider


def future(days=30):
    return date.today() + timedelta(days=days)


@pytest.fixture
def wedding_like(service):
    return service.create_event("sheva_brachos", future(), guest_count=200, budget=25000)


def test_suggest_ideas_shows_the_ideas(client, wedding_like):
    response = client.post(f"/events/{wedding_like.id}/ideas")

    assert response.status_code == 200
    assert "Book the hall early" in response.get_data(as_text=True)


def test_each_idea_is_a_card_with_why_and_cost(client, wedding_like):
    html = client.post(f"/events/{wedding_like.id}/ideas").get_data(as_text=True)

    assert html.count("idea-card") == 3          # one element with class idea-card per idea
    assert "Good halls fill up months ahead." in html
    assert "$4,000" in html


def test_an_idea_over_the_whole_budget_is_marked(client, ai, service):
    small = service.create_event("vort", future(), guest_count=30, budget=2000)   # the hall costs $4,000

    html = client.post(f"/events/{small.id}/ideas").get_data(as_text=True)

    assert html.count("Over budget") == 2      # the hall ($4,000) and the menu ($3,000); not the photographer


def test_nothing_is_over_budget_when_the_budget_is_big_enough(client, wedding_like):
    assert "Over budget" not in client.post(f"/events/{wedding_like.id}/ideas").get_data(as_text=True)


def test_an_answer_that_does_not_fit_shows_the_friendly_message(client, ai, wedding_like):
    ai.structured_reply = {"ideas": "Book a hall and hire a band."}

    response = client.post(f"/events/{wedding_like.id}/ideas")

    assert response.status_code == 200
    assert "Ideas are not available right now" in response.get_data(as_text=True)


def test_the_ideas_use_the_event_details(client, ai, wedding_like):
    client.post(f"/events/{wedding_like.id}/ideas")

    assert "Sheva brachos" in ai.prompts[0]
    assert "200" in ai.prompts[0]
    assert "$25,000" in ai.prompts[0]


def test_ideas_for_an_unknown_event_are_not_found(client, ai):
    assert client.post("/events/999/ideas").status_code == 404
    assert ai.prompts == []


def test_ai_failure_shows_a_friendly_message(client, ai, wedding_like):
    ai.error = AIProviderError("credit_balance_exhausted")

    response = client.post(f"/events/{wedding_like.id}/ideas")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Ideas are not available right now" in html
    assert "credit_balance_exhausted" not in html   # never show the raw error to the host


def test_suggest_ideas_without_a_csrf_token_is_rejected():
    ai = FakeAIProvider()
    app = create_app({"TESTING": True}, ai_provider=ai)
    event = app.extensions["event_service"].create_event("vort", future(), guest_count=50, budget=1000)

    response = app.test_client().post(f"/events/{event.id}/ideas")

    assert response.status_code == 400
    assert ai.prompts == []


def test_testing_app_uses_the_fake_ai_by_default():
    app = create_app({"TESTING": True})

    assert isinstance(app.extensions["ai_provider"], FakeAIProvider)
