from dataclasses import dataclass


@dataclass(frozen=True)
class Idea:
    """One planning idea for an event: what to do, why it fits, and what it costs.

    Frozen: once made, an Idea can't be changed, so nobody can break its rules later.
    """

    title: str
    why: str
    estimated_cost: float

    def __post_init__(self):
        title = (self.title or "").strip()
        if not title:
            raise ValueError("An idea needs a title")
        if self.estimated_cost < 0:
            raise ValueError("An idea's cost can't be negative")
        object.__setattr__(self, "title", title)            # frozen, so set the trimmed title this way
        object.__setattr__(self, "why", (self.why or "").strip())

    def is_over_budget(self, budget: float) -> bool:
        """True if this one idea costs more than the event's whole budget."""
        return self.estimated_cost > budget
