from flask_wtf import FlaskForm
from wtforms import DateField, FloatField, IntegerField, SelectChoice, SelectField, StringField
from wtforms.validators import InputRequired

from app.domain.simchas import SIMCHA_TYPES

EVENT_TYPE_LABELS = {key: simcha.label for key, simcha in SIMCHA_TYPES.items()}


class EventForm(FlaskForm):
    """Reads what the host typed. The rules for a valid event stay in Event."""

    # validate_choice=False: Event decides which types are allowed, so its message is the one shown.
    event_type = SelectField("Type of simcha", validate_choice=False,
                             choices=[SelectChoice(value, label) for value, label in EVENT_TYPE_LABELS.items()])
    event_date = DateField("Date", validators=[InputRequired()])
    guest_count = IntegerField("Number of guests", validators=[InputRequired()])
    budget = FloatField("Budget ($)", validators=[InputRequired()])


class SuggestIdeasForm(FlaskForm):
    """No fields: it only carries the CSRF token for the Suggest ideas button."""


class PlanSimchaForm(FlaskForm):
    """No fields: it only carries the CSRF token for the Plan this simcha button."""


class ChecklistItemForm(FlaskForm):
    """Reads the new item's title. The rules for a valid title stay in ChecklistItem."""

    title = StringField("New item")


class DeleteItemForm(FlaskForm):
    """No fields: it only carries the CSRF token for an item's delete button."""


class ToggleItemForm(FlaskForm):
    """No fields: it only carries the CSRF token for an item's done / not done button."""


class AddIdeasForm(FlaskForm):
    """Only the CSRF token. The chosen titles arrive as a list of checkbox values, straight from the
    browser, so anyone can post any title: ChecklistItem still checks every one."""
