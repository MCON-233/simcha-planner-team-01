from datetime import date, timedelta

from app.agent.messages import Reply, ToolCall
from app.ai.ai_provider import AIProviderError


def create_vort(client):
    future = (date.today() + timedelta(days=30)).isoformat()
    response = client.post("/events", data={"event_type": "vort", "event_date": future,
                                            "guest_count": 40, "budget": 2000}, follow_redirects=True)
    return int(response.request.path.rsplit("/", 1)[1])


def test_the_event_page_has_the_button(client):
    event_id = create_vort(client)

    assert "Plan this simcha" in client.get(f"/events/{event_id}").get_data(as_text=True)


def test_planning_adds_items_and_shows_them(client, tool_caller, app):
    event_id = create_vort(client)
    tool_caller.replies = [Reply(tool_calls=[ToolCall("c1", "add_checklist_item", {"title": "Book a photographer"})]),
                           Reply(text="I added one task.")]

    page = client.post(f"/events/{event_id}/plan").get_data(as_text=True)

    assert "I added one task." in page and "Book a photographer" in page
    titles = [item.title for item in app.extensions["checklist_service"].items_for_event(event_id)]
    assert titles[-1] == "Book a photographer"


def test_a_failing_ai_shows_a_friendly_message(client, tool_caller, app):
    event_id = create_vort(client)
    before = len(app.extensions["checklist_service"].items_for_event(event_id))
    tool_caller.error = AIProviderError("down")

    page = client.post(f"/events/{event_id}/plan").get_data(as_text=True)

    assert "not available right now" in page
    assert len(app.extensions["checklist_service"].items_for_event(event_id)) == before


def test_planning_a_missing_event_is_404(client):
    assert client.post("/events/999/plan").status_code == 404
