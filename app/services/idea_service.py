from app.ai.ai_provider import AIProvider
from app.domain.event import Event
from app.domain.simchas import SIMCHA_TYPES, SimchaStrategy
from app.repositories.event_repository import EventRepository

REPLY_FORMAT = (
    "You are a helpful planner for Jewish simchas. "
    "Reply with exactly 5 short, practical ideas, one per line, numbered 1 to 5. "
    "No introduction and no closing sentence."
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


def parse_ideas(text: str) -> list[str]:
    """One idea per non-empty line, with numbers and bullets removed; at most five."""
    ideas = []
    for line in text.splitlines():
        idea = line.strip().lstrip("-*•0123456789.) ").strip()
        if idea:
            ideas.append(idea)
    return ideas[:5]


class IdeaService:
    def __init__(self, repository: EventRepository, ai_provider: AIProvider,
                 simchas: dict[str, SimchaStrategy] = SIMCHA_TYPES):
        self._repository = repository
        self._ai = ai_provider
        self._simchas = simchas

    def suggest_ideas(self, event_id):
        """Ideas for this event, or None if there is no such event. Raises AIProviderError if the AI fails."""
        event = self._repository.get(event_id)
        if event is None:
            return None
        simcha = self._simchas[event.event_type]                      # pick the strategy
        instructions = simcha.planning_instructions() + "\n" + REPLY_FORMAT
        return parse_ideas(self._ai.complete(instructions, build_prompt(event)))
