import pytest

from app.domain.simchas import SIMCHA_TYPES


# One contract, checked for every simcha in the registry,
# including the ones nobody has written yet.
@pytest.mark.parametrize("simcha", SIMCHA_TYPES.values(), ids=list(SIMCHA_TYPES))
def test_every_simcha_keeps_the_contract(simcha):
    assert SIMCHA_TYPES[simcha.key] is simcha                 # registered under its own key
    assert simcha.label.strip()
    assert simcha.planning_instructions().strip()
    checklist = simcha.starter_checklist()
    assert checklist                                          # at least one item
    assert all(title.strip() for title in checklist)          # no blank titles
    assert len(set(checklist)) == len(checklist)              # no duplicates
