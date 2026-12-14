from app.ai.idea_schema import IDEAS_SCHEMA, ideas_from_json
from app.ai.structured_completer import StructuredCompleter
from app.domain.event import Event
from app.domain.idea import Idea
from app.domain.simchas import SIMCHA_TYPES, SimchaStrategy
from app.repositories.event_repository import EventRepository

REPLY_FORMAT = (
    "You are a helpful planner for Jewish simchas. "
    "Suggest three to five practical ideas. For each: a short title the host could put on a checklist, "
    "one sentence on why it fits this simcha, and an estimated cost in US dollars."
)


def build_prompt(event: Event) -> str:
    """Turn the event's details into the question we send to the model."""
    event_type = event.event_type.replace("_", " ").capitalize()
    return (
        "Suggest ideas for planning this event.\n"
        f"Event type: {event_type}\n"
        f"Date: {event.event_date.isoformat()}\n"
        f"Guests: {event.guest_count}\n"
        f"Budget: ${event.budget:,.0f}"
    )


class IdeaService:
    def __init__(self, repository: EventRepository, ai: StructuredCompleter,
                 simchas: dict[str, SimchaStrategy] = SIMCHA_TYPES):
        self._repository = repository
        self._ai = ai
        self._simchas = simchas

    def suggest_ideas(self, event_id) -> list[Idea] | None:
        """Ideas for this event, or None if there is no such event.
        Raises AIProviderError if the AI fails or its answer does not fit the schema."""
        event = self._repository.get(event_id)
        if event is None:
            return None
        simcha = self._simchas[event.event_type]                      # pick the strategy
        instructions = simcha.planning_instructions() + "\n" + REPLY_FORMAT
        data = self._ai.complete_structured(instructions, build_prompt(event), IDEAS_SCHEMA)
        return ideas_from_json(data)                                  # the JSON becomes our own Ideas
