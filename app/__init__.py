import logging
import os
from collections.abc import Mapping
from typing import Any

from dotenv import load_dotenv
from flask import Flask

from app.db import db

from .ai.ai_provider import AIProvider
from .ai.fake_ai_provider import FakeAIProvider
from .ai.fake_tool_caller import FakeToolCaller
from .ai.logging_tool_caller import LoggingToolCaller
from .ai.openai_provider import OpenAIProvider
from .ai.tool_caller import ToolCaller

from .repositories.checklist_repo import ChecklistRepository
from .repositories.event_repository import EventRepository
from .repositories.in_memory_checklist_repo import InMemoryChecklistRepository
from .repositories.in_memory_event_repository import InMemoryEventRepository
from .repositories.sqlalchemy_checklist_repository import SqlAlchemyChecklistRepository
from .repositories.sqlalchemy_event_repository import SqlAlchemyEventRepository
from .services.agent_service import AgentService
from .services.checklist_service import ChecklistService
from .services.event_service import EventService
from .services.idea_service import IdeaService


def create_app(test_config: Mapping[str, Any] | None = None,
               repository: EventRepository | None = None,
               ai_provider: AIProvider | None = None,
               checklist_repository: ChecklistRepository | None = None,
               tool_caller: ToolCaller | None = None) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    # Signs the CSRF tokens Flask-WTF puts in every form. Set SECRET_KEY in production.
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev")
    load_dotenv()

    if test_config is not None:
        app.config.from_mapping(test_config)

    app.config.setdefault(
        "SQLALCHEMY_DATABASE_URI",
        os.getenv("DATABASE_URL", "sqlite:///simcha.db"),
    )
    db.init_app(app)
    with app.app_context():
        from app.models import event_model  # noqa: F401  registers the events table
        from app.models import checklist_item_model  # noqa: F401  registers the checklist_items table
        db.create_all()

    # The one place that chooses the repository implementation.
    if repository is None:
        if app.config.get("TESTING"):
            repository = InMemoryEventRepository()   # a test can never touch the real database by accident
        else:
            repository = SqlAlchemyEventRepository()
    app.extensions["event_service"] = EventService(repository)

    if checklist_repository is None:
        if app.config.get("TESTING"):
            checklist_repository = InMemoryChecklistRepository()   # same rule as events: tests stay off the database
        else:
            checklist_repository = SqlAlchemyChecklistRepository()
    app.extensions["checklist_service"] = ChecklistService(checklist_repository, repository)

    # The one place that chooses which AI the app talks to.
    if ai_provider is None:
        if app.config.get("TESTING"):
            ai_provider = FakeAIProvider()   # tests never make a paid call
        else:
            ai_provider = OpenAIProvider(
                api_key=os.getenv("OPENAI_API_KEY"),
                model=os.getenv("OPENAI_MODEL", "gpt-5.6-luna"),
            )
    app.extensions["ai_provider"] = ai_provider
    app.extensions["idea_service"] = IdeaService(repository, ai_provider)

    # The planning assistant needs a ToolCaller. OpenAIProvider is both an AIProvider and a ToolCaller.
    if tool_caller is None:
        if app.config.get("TESTING"):
            tool_caller = FakeToolCaller()   # tests never make a paid call
        else:
            tool_caller = ai_provider
            app.logger.setLevel(logging.INFO)   # show the agent's steps in the terminal and on Render
    logged_caller = LoggingToolCaller(tool_caller, app.logger)   # the decorator wraps whichever one we chose
    app.extensions["agent_service"] = AgentService(repository, app.extensions["checklist_service"], logged_caller)

    from .event_routes import bp as events_bp
    from .routes import bp

    app.register_blueprint(bp)
    app.register_blueprint(events_bp)
    return app
