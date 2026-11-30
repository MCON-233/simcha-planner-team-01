from abc import ABC, abstractmethod


class Tool(ABC):
    """One action the agent may ask for (the Command pattern).

    The model only sees the name, the description and the parameters.
    The agent loop only calls execute(); it never needs to know which tool it is.
    """

    name: str           # what the model calls it, e.g. "add_checklist_item"
    description: str    # tells the model when to use it
    parameters: dict    # JSON Schema of the arguments

    @abstractmethod
    def execute(self, **arguments) -> str:
        """Do the work and return a short text the model can read."""
