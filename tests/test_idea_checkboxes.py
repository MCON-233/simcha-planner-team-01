"""Story 2: what the host sees: a checkbox on each idea card, and a message after adding."""
from datetime import date, timedelta

import pytest


def future(days=30):
    return date.today() + timedelta(days=days)


@pytest.fixture
def vort(service):
    return service.create_event("vort", future(), guest_count=40, budget=5000)


def add(client, event, *chosen):
    return client.post(f"/events/{event.id}/checklist/from-ideas", data={"title": list(chosen)})


def test_each_idea_card_has_a_checkbox(client, vort):
    html = client.post(f"/events/{vort.id}/ideas").get_data(as_text=True)

    assert html.count('type="checkbox" name="title"') == 3
    assert 'value="Hire a photographer"' in html                  # the title is the checkbox's value


def test_the_checkboxes_are_in_one_form_that_posts_to_the_route(client, vort):
    html = client.post(f"/events/{vort.id}/ideas").get_data(as_text=True)

    assert html.count(f'action="/events/{vort.id}/checklist/from-ideas"') == 1
    assert "Add the ideas I chose to my checklist" in html


def test_after_adding_the_page_lists_what_was_added(client, vort):
    html = add(client, vort, "Hire a photographer", "Book the hall early").get_data(as_text=True)

    assert "Added to your checklist" in html
    assert html.count("Hire a photographer") >= 2                   # in the message and on the checklist


def test_after_adding_the_page_lists_what_was_already_there(client, vort):
    client.post(f"/events/{vort.id}/checklist", data={"title": "Book the hall early"})

    html = add(client, vort, "Book the hall early", "Hire a photographer").get_data(as_text=True)

    assert "Already on your checklist" in html
