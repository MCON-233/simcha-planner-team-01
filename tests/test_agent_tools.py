from datetime import date, timedelta

import pytest

from app.agent.tools import AddChecklistItemTool, GetEventTool, ListChecklistTool
from app.domain.event import Event
from app.repositories.in_memory_checklist_repo import InMemoryChecklistRepository
from app.repositories.in_memory_event_repository import InMemoryEventRepository
from app.services.checklist_service import ChecklistService


@pytest.fixture
def events():
    return InMemoryEventRepository()


@pytest.fixture
def checklist(events):
    return ChecklistService(InMemoryChecklistRepository(), events)


@pytest.fixture
def vort(events):
    return events.add(Event("vort", date.today() + timedelta(days=10), guest_count=40, budget=2000))


def test_get_event_describes_the_simcha(vort):
    text = GetEventTool(vort).execute()

    assert "Vort" in text and "40 guests" in text and "10 days" in text


def test_list_checklist_when_empty(checklist, vort):
    assert ListChecklistTool(checklist, vort.id).execute() == "<checklist>\nThe checklist is empty.\n</checklist>"


def test_list_checklist_shows_done_and_open_items(checklist, vort):
    first = checklist.add_item(vort.id, "Order platters")
    checklist.add_item(vort.id, "Call the family")
    checklist.toggle_item(vort.id, first.id)

    assert ListChecklistTool(checklist, vort.id).execute() == (
        "<checklist>\n- [x] Order platters\n- [ ] Call the family\n</checklist>")


def test_add_collects_a_new_item():
    adder = AddChecklistItemTool(1, [])

    assert adder.execute(title="  Book a photographer ") == "Added: Book a photographer"
    assert adder.proposed == ["Book a photographer"]


def test_add_refuses_an_item_already_on_the_checklist():
    adder = AddChecklistItemTool(1, ["Order platters"])

    assert adder.execute(title="order PLATTERS").startswith("Not added")
    assert adder.proposed == []


def test_add_refuses_the_same_item_twice():
    adder = AddChecklistItemTool(1, [])
    adder.execute(title="Book a photographer")

    assert adder.execute(title="Book a photographer").startswith("Not added")
    assert adder.proposed == ["Book a photographer"]


def test_add_refuses_a_blank_title():
    adder = AddChecklistItemTool(1, [])

    assert adder.execute(title="   ").startswith("Not added")
    assert adder.proposed == []


def test_add_stops_at_the_limit():
    adder = AddChecklistItemTool(1, [], max_new=2)
    adder.execute(title="One")
    adder.execute(title="Two")

    assert adder.execute(title="Three").startswith("Not added")
    assert adder.proposed == ["One", "Two"]
