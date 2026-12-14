from app.ai.ai_provider import AIProviderError
from app.ai.fake_ai_provider import FakeAIProvider
from app.ai.idea_schema import IDEAS_SCHEMA, ideas_from_json
from app.ai.structured_completer import StructuredCompleter

import pytest


def test_the_fake_is_a_structured_completer():
    assert isinstance(FakeAIProvider(), StructuredCompleter)


def test_the_canned_answer_fits_the_schema():
    data = FakeAIProvider().complete_structured("rules", "ideas please", IDEAS_SCHEMA)

    assert len(ideas_from_json(data)) == 3


def test_the_fake_remembers_what_it_was_asked():
    fake = FakeAIProvider()

    fake.complete_structured("rules", "ideas please", IDEAS_SCHEMA)

    assert fake.prompts == ["ideas please"]
    assert fake.schemas == [IDEAS_SCHEMA]


def test_changing_an_answer_does_not_change_the_next_one():
    fake = FakeAIProvider()

    fake.complete_structured("rules", "ideas", IDEAS_SCHEMA)["ideas"].clear()

    assert len(fake.complete_structured("rules", "ideas", IDEAS_SCHEMA)["ideas"]) == 3


def test_the_fake_can_fail():
    with pytest.raises(AIProviderError):
        FakeAIProvider(error=AIProviderError("down")).complete_structured("rules", "ideas", IDEAS_SCHEMA)
