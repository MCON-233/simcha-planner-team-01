from datetime import date, timedelta

import pytest

from app.agent.messages import Reply, ToolCall, ToolResult
from app.ai.ai_provider import AIProviderError
from app.ai.fake_tool_caller import FakeToolCaller
from app.domain.event import Event
from app.repositories.in_memory_checklist_repo import InMemoryChecklistRepository
from app.repositories.in_memory_event_repository import InMemoryEventRepository
from app.services.agent_service import MAX_STEPS, AgentService
from app.services.checklist_service import ChecklistService


def call(name, **arguments):
    return ToolCall(call_id=f"call_{name}", name=name, arguments=arguments)


def tools(*calls):
    return Reply(tool_calls=list(calls))


@pytest.fixture
def events():
    return InMemoryEventRepository()


@pytest.fixture
def checklist(events):
    return ChecklistService(InMemoryChecklistRepository(), events)


@pytest.fixture
def vort(events, checklist):
    event = events.add(Event("vort", date.today() + timedelta(days=10), guest_count=40, budget=2000))
    checklist.add_item(event.id, "Order platters")
    return event


def agent(events, checklist, caller):
    return AgentService(events, checklist, caller)


def titles(checklist, event):
    return [item.title for item in checklist.items_for_event(event.id)]


def test_the_agent_reads_then_adds_what_is_missing(events, checklist, vort):
    caller = FakeToolCaller([
        tools(call("get_event"), call("list_checklist")),
        tools(call("add_checklist_item", title="Book a photographer"),
              call("add_checklist_item", title="Order flowers")),
        Reply(text="I added two tasks."),
    ])

    result = agent(events, checklist, caller).plan(vort.id)

    assert result.added == ["Book a photographer", "Order flowers"]
    assert result.summary == "I added two tasks."
    assert result.steps == 3 and not result.stopped_early
    assert titles(checklist, vort) == ["Order platters", "Book a photographer", "Order flowers"]


def test_tool_results_go_back_to_the_model(events, checklist, vort):
    caller = FakeToolCaller([tools(call("list_checklist")), Reply(text="Nothing missing.")])

    agent(events, checklist, caller).plan(vort.id)

    second_request = caller.requests[1]["conversation"]
    assert second_request[1] == call("list_checklist")
    assert second_request[2] == ToolResult("call_list_checklist", "<checklist>\n- [ ] Order platters\n</checklist>")


def test_the_agent_uses_its_simchas_instructions_and_three_tools(events, checklist, vort):
    caller = FakeToolCaller()

    agent(events, checklist, caller).plan(vort.id)

    assert "vort" in caller.requests[0]["instructions"]
    assert caller.requests[0]["tools"] == ["get_event", "list_checklist", "add_checklist_item"]


def test_the_step_limit_holds(events, checklist, vort):
    caller = FakeToolCaller([tools(call("list_checklist"))] * 50)      # never stops asking

    result = agent(events, checklist, caller).plan(vort.id)

    assert len(caller.requests) == MAX_STEPS
    assert result.stopped_early and result.steps == MAX_STEPS


def test_if_the_ai_fails_nothing_is_saved(events, checklist, vort):
    caller = FakeToolCaller([tools(call("add_checklist_item", title="Book a photographer"))],
                            error=AIProviderError("network down"))        # fails on the second step

    with pytest.raises(AIProviderError):
        agent(events, checklist, caller).plan(vort.id)

    assert titles(checklist, vort) == ["Order platters"]


def test_unknown_tools_and_bad_arguments_go_back_as_text(events, checklist, vort):
    caller = FakeToolCaller([tools(call("delete_everything"), call("add_checklist_item", colour="red")),
                             Reply(text="Sorry.")])

    result = agent(events, checklist, caller).plan(vort.id)

    results = [m.output for m in caller.requests[1]["conversation"] if isinstance(m, ToolResult)]
    assert results[0] == "There is no tool called delete_everything."
    assert results[1] == "Wrong arguments for add_checklist_item."
    assert result.added == []


def test_no_plan_for_a_missing_event(events, checklist):
    assert agent(events, checklist, FakeToolCaller()).plan(999) is None


def test_an_item_saved_by_another_request_meanwhile_is_not_saved_twice(events, checklist, vort):
    class SecondClickMeanwhile(FakeToolCaller):
        """Another request saves the same item while this one waits for the AI."""
        def complete_with_tools(self, instructions, conversation, tools):
            if len(self.requests) == 1:
                checklist.add_item(vort.id, "Book a photographer")
            return super().complete_with_tools(instructions, conversation, tools)

    caller = SecondClickMeanwhile([tools(call("add_checklist_item", title="Book a photographer"),
                                         call("add_checklist_item", title="Order flowers"))])

    result = agent(events, checklist, caller).plan(vort.id)

    titles = [item.title for item in checklist.items_for_event(vort.id)]
    assert titles.count("Book a photographer") == 1
    assert result.added == ["Order flowers"]


def test_the_first_message_shows_the_model_the_current_checklist(events, checklist, vort):
    checklist.add_item(vort.id, "Book a DJ")
    caller = FakeToolCaller()

    agent(events, checklist, caller).plan(vort.id)

    first = caller.requests[0]["conversation"][0]
    assert "- Order platters" in first
    assert "- Book a DJ" in first


def test_the_first_message_says_when_the_checklist_is_empty(events, checklist):
    event = events.add(Event("vort", date.today() + timedelta(days=10), guest_count=40, budget=2000))
    caller = FakeToolCaller()

    agent(events, checklist, caller).plan(event.id)

    assert "(empty)" in caller.requests[0]["conversation"][0]
