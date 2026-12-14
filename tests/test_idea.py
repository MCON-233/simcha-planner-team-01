import dataclasses

import pytest

from app.domain.idea import Idea


def test_an_idea_keeps_its_details():
    idea = Idea("Hire a photographer", "The family will want pictures.", 1500)

    assert idea.title == "Hire a photographer"
    assert idea.why == "The family will want pictures."
    assert idea.estimated_cost == 1500


def test_the_title_is_trimmed():
    assert Idea("  Book a band  ", "Music", 900).title == "Book a band"


@pytest.mark.parametrize("title", ["", "   ", None])
def test_an_idea_needs_a_title(title):
    with pytest.raises(ValueError):
        Idea(title, "why", 100)


def test_the_cost_cannot_be_negative():
    with pytest.raises(ValueError):
        Idea("Free flowers", "why", -1)


def test_a_free_idea_is_fine():
    assert Idea("Ask a cousin to sing", "Family touch", 0).estimated_cost == 0


def test_an_idea_cannot_be_changed():
    idea = Idea("Book a band", "Music", 900)

    with pytest.raises(dataclasses.FrozenInstanceError):
        idea.estimated_cost = 1


def test_over_budget_only_when_it_costs_more_than_the_budget():
    idea = Idea("Live band", "Music", 2000)

    assert idea.is_over_budget(1500)
    assert not idea.is_over_budget(2000)     # exactly the budget is not over
    assert not idea.is_over_budget(5000)
