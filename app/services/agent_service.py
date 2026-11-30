from dataclasses import dataclass, field

from app.agent.messages import ToolCall, ToolResult
from app.agent.tools import AddChecklistItemTool, GetEventTool, ListChecklistTool
from app.ai.tool_caller import ToolCaller
from app.domain.simchas import SIMCHA_TYPES, SimchaStrategy

MAX_STEPS = 5

AGENT_RULES = (
    "You are helping a host finish the checklist for her simcha. "
    "First use your tools to read the event and its checklist. "
    "Then add only important tasks that are missing, at most five, each with a short title. "
    "Never add a task that is already on the checklist. "
    "When you are done, reply with one short sentence for the host."
)
FIRST_MESSAGE = "Please plan this simcha: check the event and its checklist, then add what is missing."


@dataclass
class PlanResult:
    added: list[str] = field(default_factory=list)
    summary: str = ""
    steps: int = 0
    stopped_early: bool = False      # True if the step limit ended the loop


class AgentService:
    """The agent loop: ask the model, run the tools it asks for, repeat, then save."""

    def __init__(self, events, checklist, tool_caller: ToolCaller,
                 simchas: dict[str, SimchaStrategy] = SIMCHA_TYPES, max_steps: int = MAX_STEPS):
        self._events = events
        self._checklist = checklist
        self._caller = tool_caller
        self._simchas = simchas
        self._max_steps = max_steps

    def plan(self, event_id) -> PlanResult | None:
        """Let the agent add missing checklist items. None if there is no such event.
        Raises AIProviderError if the AI fails; then nothing is saved."""
        event = self._events.get(event_id)
        if event is None:
            return None

        existing = [item.title for item in self._checklist.items_for_event(event_id)]
        adder = AddChecklistItemTool(event_id, existing)
        tools = {tool.name: tool for tool in (GetEventTool(event),
                                              ListChecklistTool(self._checklist, event_id),
                                              adder)}                      # a registry of commands
        instructions = self._simchas[event.event_type].planning_instructions() + "\n" + AGENT_RULES
        conversation: list = [FIRST_MESSAGE]
        result = PlanResult(stopped_early=True)

        for step in range(1, self._max_steps + 1):
            reply = self._caller.complete_with_tools(instructions, conversation, list(tools.values()))
            result.steps = step
            if not reply.tool_calls:                    # no more tools: the model is done
                result.summary = reply.text
                result.stopped_early = False
                break
            for call in reply.tool_calls:
                conversation.append(call)
                conversation.append(ToolResult(call.call_id, run(tools, call)))

        for title in adder.proposed:                    # save only once the loop has finished
            self._checklist.add_item(event_id, title)
        result.added = list(adder.proposed)
        return result


def run(tools: dict, call: ToolCall) -> str:
    """Run one tool call. Mistakes go back to the model as text, never as a crash."""
    tool = tools.get(call.name)
    if tool is None:
        return f"There is no tool called {call.name}."
    try:
        return tool.execute(**call.arguments)
    except TypeError:
        return f"Wrong arguments for {call.name}."
