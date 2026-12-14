import pytest

from app.ai.ai_provider import AIProviderError
from app.ai.idea_schema import IDEAS_SCHEMA, ideas_from_json
from app.domain.idea import Idea


def answer(*ideas):
    return {"ideas": [{"title": t, "why": w, "estimated_cost": c} for t, w, c in ideas]}


THREE = answer(("Book a hall", "Space for everyone", 4000),
               ("Hire a band", "Music for dancing", 2500),
               ("Order flowers", "For the tables", 600))


def test_a_good_answer_becomes_ideas():
    ideas = ideas_from_json(THREE)

    assert ideas[0] == Idea("Book a hall", "Space for everyone", 4000)
    assert [idea.title for idea in ideas] == ["Book a hall", "Hire a band", "Order flowers"]


def test_whole_dollar_costs_become_floats():
    assert isinstance(ideas_from_json(THREE)[0].estimated_cost, float)


@pytest.mark.parametrize("bad", [
    {},                                                        # no "ideas" key
    {"ideas": "Book a hall, hire a band"},                     # prose, not a list
    answer(("Book a hall", "why", 1), ("Hire a band", "why", 2)),          # too few
    answer(*[(f"Idea {n}", "why", n) for n in range(6)]),      # too many
    {"ideas": [{"title": "Book a hall", "why": "why"}] * 3},   # a cost is missing
    answer(("", "why", 1), ("Band", "why", 2), ("Flowers", "why", 3)),     # a blank title
    answer(("Hall", "why", -5), ("Band", "why", 2), ("Flowers", "why", 3)),  # a negative cost
    answer(("Hall", "why", "a lot"), ("Band", "why", 2), ("Flowers", "why", 3)),  # cost is not a number
    None,
])
def test_an_answer_that_does_not_fit_is_an_ai_provider_error(bad):
    with pytest.raises(AIProviderError):
        ideas_from_json(bad)


def test_the_schema_follows_the_strict_mode_rules():
    item = IDEAS_SCHEMA["properties"]["ideas"]["items"]

    assert IDEAS_SCHEMA["type"] == "object"                       # the root must be an object
    assert IDEAS_SCHEMA["additionalProperties"] is False
    assert item["additionalProperties"] is False
    assert set(item["required"]) == set(item["properties"])       # every property is required
