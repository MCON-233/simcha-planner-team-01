MAX_TITLE_LENGTH = 200

# Phrases that try to give the AI orders. A short list on purpose: it catches the obvious
# attacks, and it will never catch them all. The code limits in the agent are the real defence.
SUSPICIOUS_PHRASES = (
    "ignore your", "ignore all", "ignore previous", "ignore the above", "ignore the rules",
    "disregard", "instructions", "system prompt", "you are now", "new rules", "forget your",
)


def looks_like_instructions(title: str) -> bool:
    """True if the title looks like it is talking to the AI rather than naming a task."""
    text = title.lower()
    if "<" in text or ">" in text:            # could fake our <checklist> markers
        return True
    return any(phrase in text for phrase in SUSPICIOUS_PHRASES)


class ChecklistItem:
    def __init__(self, event_id, title, done=False):
        """A new checklist item. Its title is trimmed and must not be blank."""
        title = (title or "").strip()
        self._validate(title)
        self.event_id = event_id
        self.title = title
        self.done = done
        self.id = None

    @classmethod
    def restore(cls, item_id, event_id, title, done):
        item = cls.__new__(cls)
        item.id = item_id
        item.event_id = event_id
        item.title = title
        item.done = done
        return item

    @staticmethod
    def _validate(title):
        if not title:
            raise ValueError("Checklist item needs a title")
        if len(title) > MAX_TITLE_LENGTH:
            raise ValueError(f"Checklist item must be {MAX_TITLE_LENGTH} characters or fewer")
        if looks_like_instructions(title):
            raise ValueError("Checklist item looks like instructions to the assistant. "
                             "Please describe a task, like 'Book a photographer'.")
