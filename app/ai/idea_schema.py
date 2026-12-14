"""The JSON shape we ask the model for, and the mapper from that JSON to our own Idea objects."""
from app.ai.ai_provider import AIProviderError
from app.domain.idea import Idea

MIN_IDEAS = 3
MAX_IDEAS = 5

IDEAS_SCHEMA = {
    "type": "object",
    "properties": {
        "ideas": {
            "type": "array",
            "minItems": MIN_IDEAS,
            "maxItems": MAX_IDEAS,
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "The idea in a few words, like a checklist item"},
                    "why": {"type": "string", "description": "One sentence: why it fits this simcha"},
                    "estimated_cost": {"type": "number", "description": "Estimated cost in US dollars"},
                },
                "required": ["title", "why", "estimated_cost"],     # strict mode: every property listed
                "additionalProperties": False,                       # strict mode: no extra keys
            },
        },
    },
    "required": ["ideas"],
    "additionalProperties": False,
}


def ideas_from_json(data) -> list[Idea]:
    """Turn the model's answer into our own Idea objects. Raise AIProviderError if it does not fit.

    A mapper, and the last step of the Adapter: OpenAI's JSON comes in, our Ideas go out, so the
    rest of the app does not need to know what the model's answer looks like. (Not a Data Mapper:
    that pattern sits in front of a database and works both ways, loading and saving.)
    The schema asks the model for this shape, and this function checks that we really got it.
    """
    try:
        items = data["ideas"]
        if not isinstance(items, list) or not MIN_IDEAS <= len(items) <= MAX_IDEAS:
            raise ValueError(f"expected {MIN_IDEAS} to {MAX_IDEAS} ideas")
        return [Idea(title=item["title"], why=item["why"], estimated_cost=float(item["estimated_cost"]))
                for item in items]
    except (KeyError, TypeError, ValueError) as error:
        raise AIProviderError(f"The AI's answer did not fit the ideas schema: {error}") from error
