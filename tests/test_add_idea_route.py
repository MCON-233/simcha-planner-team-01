from datetime import date, timedelta

import pytest

from app import create_app
from app.ai.fake_ai_provider import FakeAIProvider


def future(days=30):
    return date.today() + timedelta(days=days)


@pytest.fixture
def vort(service):
    return service.create_event("vort", future(), guest_count=40, budget=5000)


def titles(app, event):
    return [item.title for item in app.extensions["checklist_service"].items_for_event(event.id)]


def add(client, event, *chosen):
    return client.post(f"/events/{event.id}/checklist/from-ideas", data={"title": list(chosen)})


def test_each_idea_card_has_a_checkbox(client, vort):
    html = client.post(f"/events/{vort.id}/ideas").get_data(as_text=True)

    assert html.count('type="checkbox" name="title"') == 3
    assert f'action="/events/{vort.id}/checklist/from-ideas"' in html
    assert 'value="Hire a photographer"' in html                  # the title is the checkbox's value


def test_several_ideas_are_added_at_once(app, client, vort):
    response = add(client, vort, "Hire a photographer", "Book the hall early")

    assert response.status_code == 200
    assert titles(app, vort) == ["Hire a photographer", "Book the hall early"]
    html = response.get_data(as_text=True)
    assert "Added to your checklist" in html
    assert html.count("Hire a photographer") >= 2                   # in the message and on the checklist


def test_one_idea_works_too(app, client, vort):
    add(client, vort, "Hire a photographer")

    assert titles(app, vort) == ["Hire a photographer"]


def test_adding_ideas_does_not_call_the_ai(client, ai, vort):
    add(client, vort, "Hire a photographer", "Book the hall early")

    assert ai.prompts == []


def test_an_idea_already_there_is_skipped_ignoring_case_and_the_rest_are_added(app, client, vort):
    client.post(f"/events/{vort.id}/checklist", data={"title": "Book the hall early"})

    response = add(client, vort, "BOOK THE HALL EARLY", "Hire a photographer")

    assert titles(app, vort) == ["Book the hall early", "Hire a photographer"]
    assert "Already on your checklist" in response.get_data(as_text=True)


def test_the_same_idea_chosen_twice_is_added_once(app, client, vort):
    add(client, vort, "Hire a photographer", "hire a photographer")

    assert titles(app, vort) == ["Hire a photographer"]


def test_choosing_nothing_asks_for_a_choice(app, client, vort):
    response = client.post(f"/events/{vort.id}/checklist/from-ideas", data={})

    assert response.status_code == 400
    assert "Choose at least one idea" in response.get_data(as_text=True)
    assert titles(app, vort) == []


@pytest.mark.parametrize("bad", ["", "   ", "x" * 201])
def test_one_bad_title_means_nothing_is_added(app, client, vort, bad):
    response = add(client, vort, "Hire a photographer", bad)

    assert response.status_code == 400
    assert titles(app, vort) == []                                 # not even the good one


def test_unknown_event_is_not_found(client):
    assert client.post("/events/999/checklist/from-ideas", data={"title": ["Book a hall"]}).status_code == 404


def test_adding_ideas_without_a_csrf_token_is_rejected():
    app = create_app({"TESTING": True}, ai_provider=FakeAIProvider())
    event = app.extensions["event_service"].create_event("vort", future(), guest_count=40, budget=5000)

    response = app.test_client().post(f"/events/{event.id}/checklist/from-ideas", data={"title": ["Book a hall"]})

    assert response.status_code == 400
