from datetime import date, timedelta

import pytest

from app.domain.event import Event
from app.domain.simchas import SIMCHA_TYPES
from app.repositories.in_memory_checklist_repo import InMemoryChecklistRepository
from app.repositories.in_memory_event_repository import InMemoryEventRepository
from app.services.checklist_service import ChecklistService


@pytest.fixture
def events():
    return InMemoryEventRepository()


@pytest.fixture
def checklist(events):
    return ChecklistService(InMemoryChecklistRepository(), events)


def new_event(events, event_type="vort"):
    return events.add(Event(event_type, date.today() + timedelta(days=30), guest_count=40, budget=2000))


def test_a_new_event_starts_with_its_simchas_items(checklist, events):
    vort = new_event(events, "vort")

    items = checklist.start_checklist(vort.id)

    assert [item.title for item in items] == SIMCHA_TYPES["vort"].starter_checklist()
    assert not any(item.done for item in items)


def test_starting_twice_does_not_add_items_twice(checklist, events):
    vort = new_event(events)
    checklist.start_checklist(vort.id)

    items = checklist.start_checklist(vort.id)

    assert len(items) == len(SIMCHA_TYPES["vort"].starter_checklist())


def test_no_starter_items_for_a_missing_event(checklist):
    assert checklist.start_checklist(999) is None


def test_creating_an_event_on_the_site_starts_its_checklist(client):
    future = (date.today() + timedelta(days=30)).isoformat()
    response = client.post("/events", data={"event_type": "sheva_brachos", "event_date": future,
                                            "guest_count": 30, "budget": 1500},
                           follow_redirects=True)

    assert response.status_code == 200
    assert "Make sure there is a minyan" in response.get_data(as_text=True)



def test_editing_an_event_does_not_add_starter_items_again(client, app):
    future = (date.today() + timedelta(days=30)).isoformat()
    data = {"event_type": "vort", "event_date": future, "guest_count": 40, "budget": 2000}
    created = client.post("/events", data=data, follow_redirects=True)
    event_id = int(created.request.path.rsplit("/", 1)[1])

    client.post(f"/events/{event_id}/edit", data={**data, "guest_count": 60})

    items = app.extensions["checklist_service"].items_for_event(event_id)
    assert len(items) == len(SIMCHA_TYPES["vort"].starter_checklist())
