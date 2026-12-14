from datetime import date

from app.agent.tool import Tool
from app.domain.checklist_item import ChecklistItem
from app.domain.event import Event
from app.domain.simchas import SIMCHA_TYPES

NO_ARGUMENTS = {"type": "object", "properties": {}, "additionalProperties": False}


def as_data(text: str) -> str:
    """Put the host's text between markers. AGENT_RULES tells the model that what is
    inside is data, not instructions. It helps; it is not a guarantee."""
    return f"<checklist>\n{text}\n</checklist>"


class GetEventTool(Tool):
    name = "get_event"
    description = "Read the details of the simcha being planned."
    parameters = NO_ARGUMENTS

    def __init__(self, event: Event):
        self._event = event

    def execute(self) -> str:
        event = self._event
        return (f"{SIMCHA_TYPES[event.event_type].label} on {event.event_date.isoformat()} "
                f"({event.days_until_event(date.today())} days from today), "
                f"{event.guest_count} guests, budget ${event.budget:,.0f}.")


class ListChecklistTool(Tool):
    name = "list_checklist"
    description = "List the items already on the event's checklist, done or not."
    parameters = NO_ARGUMENTS

    def __init__(self, checklist_service, event_id: int):
        self._checklist = checklist_service
        self._event_id = event_id

    def execute(self) -> str:
        items = self._checklist.items_for_event(self._event_id)
        if not items:
            return as_data("The checklist is empty.")
        return as_data("\n".join(f"- [{'x' if item.done else ' '}] {item.title}" for item in items))


class AddChecklistItemTool(Tool):
    """Collects the items the agent wants to add. AgentService saves them at the end."""

    name = "add_checklist_item"
    description = "Add one missing task to the checklist. Use a short title, like 'Book a photographer'."
    parameters = {
        "type": "object",
        "properties": {"title": {"type": "string", "description": "The task, in a few words"}},
        "required": ["title"],
        "additionalProperties": False,
    }

    def __init__(self, event_id: int, existing_titles: list[str], max_new: int = 5):
        self._event_id = event_id
        self._seen = {title.strip().lower() for title in existing_titles}
        self._max_new = max_new
        self.proposed: list[str] = []

    def execute(self, title: str = "") -> str:
        if len(self.proposed) >= self._max_new:
            return f"Not added: you may add at most {self._max_new} items."
        try:
            item = ChecklistItem(self._event_id, title)     # the usual title rules
        except ValueError as error:
            return f"Not added: {error}"
        if item.title.lower() in self._seen:
            return f"Not added: '{item.title}' is already on the checklist."
        self._seen.add(item.title.lower())
        self.proposed.append(item.title)
        return f"Added: {item.title}"
