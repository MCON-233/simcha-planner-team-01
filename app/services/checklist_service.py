from dataclasses import dataclass, field

from app.domain.checklist_item import ChecklistItem
from app.domain.simchas import SIMCHA_TYPES, SimchaStrategy
from app.repositories.checklist_repo import ChecklistRepository
from app.repositories.event_repository import EventRepository


@dataclass
class AddedIdeas:
    """What add_ideas did: the titles it added, and the ones that were already on the checklist."""

    added: list[str] = field(default_factory=list)
    already_there: list[str] = field(default_factory=list)


class ChecklistService:
    def __init__(self, items: ChecklistRepository, events: EventRepository,
                 simchas: dict[str, SimchaStrategy] = SIMCHA_TYPES):
        self._items = items
        self._events = events
        self._simchas = simchas

    def start_checklist(self, event_id):
        """Add the simcha's starter items to an event that has no items yet.
        Returns the event's items, or None if there is no such event."""
        event = self._events.get(event_id)
        if event is None:
            return None
        if not self._items.for_event(event_id):            # never twice
            for title in self._simchas[event.event_type].starter_checklist():
                self._items.add(ChecklistItem(event_id, title))
        return self.items_for_event(event_id)

    def items_for_event(self, event_id):
        """The event's items in the order they were added, or None if there is no such event."""
        if self._events.get(event_id) is None:
            return None
        return sorted(self._items.for_event(event_id), key=lambda item: item.id)

    def add_item(self, event_id, title):
        """Save a new item for the event, or return None if there is no such event. Raises ValueError for a bad title."""
        if self._events.get(event_id) is None:
            return None
        item = ChecklistItem(event_id, title)   # rules: the ChecklistItem's job
        return self._items.add(item)            # storage: the repository's job

    def add_ideas(self, event_id, titles) -> AddedIdeas | None:
        """Add the ideas' titles to the event's checklist, skipping any already on it (ignoring case).
        None if there is no such event. Raises ValueError, and adds nothing, if any title breaks the rules."""
        if self._events.get(event_id) is None:
            return None
        items = [ChecklistItem(event_id, title) for title in titles]   # check every title before saving any
        on_list = {existing.title.lower() for existing in self._items.for_event(event_id)}
        result = AddedIdeas()
        for item in items:
            if item.title.lower() in on_list:
                result.already_there.append(item.title)
                continue
            self._items.add(item)
            on_list.add(item.title.lower())          # the same idea chosen twice is added once
            result.added.append(item.title)
        return result

    def toggle_item(self, event_id, item_id):
        """Flip the item between done and not done. None if the event has no such item."""
        item = self._items.get(item_id)
        if item is None or item.event_id != event_id:
            return None
        toggled = ChecklistItem.restore(item.id, item.event_id, item.title, not item.done)
        return self._items.update(item_id, toggled)

    def delete_item(self, event_id, item_id):
        """Remove the item from the event's checklist. False if the event has no such item."""
        item = self._items.get(item_id)
        if item is None or item.event_id != event_id:
            return False
        return self._items.delete(item_id)
