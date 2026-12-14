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


def test_each_idea_card_has_an_add_button(client, vort):
    html = client.post(f"/events/{vort.id}/ideas").get_data(as_text=True)

    assert html.count("Add to checklist") >= 3
    assert f'action="/events/{vort.id}/checklist/from-idea"' in html
    assert 'value="Hire a photographer"' in html                  # the title travels in a hidden field


def test_adding_an_idea_puts_it_on_the_checklist(app, client, vort):
    response = client.post(f"/events/{vort.id}/checklist/from-idea", data={"title": "Hire a photographer"})

    assert response.status_code == 302                             # back to the event page
    assert "Hire a photographer" in titles(app, vort)
    assert "Hire a photographer" in client.get(response.headers["Location"]).get_data(as_text=True)


def test_adding_an_idea_does_not_call_the_ai(client, ai, vort):
    client.post(f"/events/{vort.id}/checklist/from-idea", data={"title": "Hire a photographer"})

    assert ai.prompts == []


def test_the_same_idea_is_not_added_twice_ignoring_case(app, client, vort):
    client.post(f"/events/{vort.id}/checklist/from-idea", data={"title": "Hire a photographer"})

    response = client.post(f"/events/{vort.id}/checklist/from-idea", data={"title": "hire a PHOTOGRAPHER"})

    assert "already on your checklist" in response.get_data(as_text=True)
    assert [t.lower() for t in titles(app, vort)].count("hire a photographer") == 1


def test_an_item_typed_by_hand_counts_as_already_there(client, vort):
    client.post(f"/events/{vort.id}/checklist", data={"title": "Book the hall early"})

    response = client.post(f"/events/{vort.id}/checklist/from-idea", data={"title": "BOOK THE HALL EARLY"})

    assert "already on your checklist" in response.get_data(as_text=True)


@pytest.mark.parametrize("title", ["", "   ", "x" * 201])
def test_the_title_follows_the_same_rules_as_a_typed_title(app, client, vort, title):
    before = titles(app, vort)

    response = client.post(f"/events/{vort.id}/checklist/from-idea", data={"title": title})

    assert response.status_code == 400
    assert titles(app, vort) == before


def test_unknown_event_is_not_found(client):
    assert client.post("/events/999/checklist/from-idea", data={"title": "Book a hall"}).status_code == 404


def test_adding_an_idea_without_a_csrf_token_is_rejected():
    app = create_app({"TESTING": True}, ai_provider=FakeAIProvider())
    event = app.extensions["event_service"].create_event("vort", future(), guest_count=40, budget=5000)

    response = app.test_client().post(f"/events/{event.id}/checklist/from-idea", data={"title": "Book a hall"})

    assert response.status_code == 400
