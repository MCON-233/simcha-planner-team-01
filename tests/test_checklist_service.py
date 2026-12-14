from datetime import date, timedelta

import pytest

from app.domain.event import Event
from app.repositories.in_memory_checklist_repo import InMemoryChecklistRepository
from app.repositories.in_memory_event_repository import InMemoryEventRepository
from app.services.checklist_service import ChecklistService


@pytest.fixture
def events():
    return InMemoryEventRepository()


@pytest.fixture
def items():
    return InMemoryChecklistRepository()


@pytest.fixture
def service(items, events):
    return ChecklistService(items, events)


@pytest.fixture
def event(events):
    return events.add(Event("vort", date.today() + timedelta(days=30), guest_count=50, budget=1000))


# Adding items

def test_add_item_saves_it_for_the_event(service, items, event):
    item = service.add_item(event.id, "Book venue")

    assert items.get(item.id) is item
    assert item.event_id == event.id
    assert item.done is False


def test_add_item_to_an_unknown_event_returns_none(service, items):
    assert service.add_item(999, "Book venue") is None
    assert items.for_event(999) == []


def test_blank_item_is_not_saved(service, items, event):
    with pytest.raises(ValueError):
        service.add_item(event.id, "  ")

    assert items.for_event(event.id) == []


# Listing items

def test_items_for_event_are_in_the_order_they_were_added(service, event):
    service.add_item(event.id, "Book venue")
    service.add_item(event.id, "Send invitations")

    assert [item.title for item in service.items_for_event(event.id)] == ["Book venue", "Send invitations"]


def test_items_for_event_leaves_out_other_events(service, events, event):
    other = events.add(Event("vort", date.today() + timedelta(days=60), guest_count=10, budget=0))
    service.add_item(other.id, "Order flowers")

    assert service.items_for_event(event.id) == []


def test_items_for_an_unknown_event_is_none(service):
    assert service.items_for_event(999) is None


# Ticking items off

def test_toggle_marks_an_item_done_and_back(service, items, event):
    item = service.add_item(event.id, "Book venue")

    service.toggle_item(event.id, item.id)
    assert items.get(item.id).done is True

    service.toggle_item(event.id, item.id)
    assert items.get(item.id).done is False


def test_toggle_returns_the_item(service, event):
    item = service.add_item(event.id, "Book venue")

    assert service.toggle_item(event.id, item.id).id == item.id


def test_toggle_an_unknown_item_returns_none(service, event):
    assert service.toggle_item(event.id, 999) is None


def test_toggle_an_item_of_another_event_returns_none(service, events, items, event):
    other = events.add(Event("vort", date.today() + timedelta(days=60), guest_count=10, budget=0))
    item = service.add_item(other.id, "Order flowers")

    assert service.toggle_item(event.id, item.id) is None
    assert items.get(item.id).done is False


def test_delete_removes_an_item(service, event):
    item = service.add_item(event.id, "Book venue")

    assert service.delete_item(event.id, item.id) is True
    assert service.items_for_event(event.id) == []


def test_delete_an_unknown_item_returns_false(service, event):
    assert service.delete_item(event.id, 999) is False


def test_delete_an_item_of_another_event_is_refused(service, events, event):
    other = events.add(Event("vort", date.today() + timedelta(days=30), guest_count=50, budget=1000))
    item = service.add_item(other.id, "Book venue")

    assert service.delete_item(event.id, item.id) is False
    assert len(service.items_for_event(other.id)) == 1



# ---- add_ideas (Sprint 5, Story 2) ----

def test_add_ideas_adds_every_new_title(service, event):
    result = service.add_ideas(event.id, ["Hire a photographer", "Book a band"])

    assert result.added == ["Hire a photographer", "Book a band"]
    assert [i.title for i in service.items_for_event(event.id)] == ["Hire a photographer", "Book a band"]


def test_add_ideas_skips_titles_already_there_ignoring_case(service, event):
    service.add_item(event.id, "Hire a photographer")

    result = service.add_ideas(event.id, ["  HIRE a photographer ", "Book a band"])

    assert result.added == ["Book a band"]
    assert result.already_there == ["HIRE a photographer"]


def test_add_ideas_adds_a_repeated_title_once(service, event):
    result = service.add_ideas(event.id, ["Book a band", "book a band"])

    assert result.added == ["Book a band"]


def test_add_ideas_adds_nothing_if_any_title_is_bad(service, event):
    with pytest.raises(ValueError):
        service.add_ideas(event.id, ["Book a band", "   "])

    assert service.items_for_event(event.id) == []


def test_add_ideas_for_an_unknown_event_is_none(service):
    assert service.add_ideas(999, ["Hire a photographer"]) is None
