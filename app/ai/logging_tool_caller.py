import logging

from app.ai.ai_provider import AIProviderError
from app.ai.tool_caller import ToolCaller


class LoggingToolCaller(ToolCaller):
    """Decorator: writes every agent step to the log, then passes the call on unchanged.

    It IS a ToolCaller (AgentService can use it) and it HAS a ToolCaller (the real one
    it wraps). AgentService and OpenAIProvider do not change at all.
    """

    def __init__(self, inner: ToolCaller, logger: logging.Logger):
        self._inner = inner
        self._logger = logger

    def complete_with_tools(self, instructions, conversation, tools):
        self._logger.info("Agent step: %d messages so far", len(conversation))
        try:
            reply = self._inner.complete_with_tools(instructions, conversation, tools)
        except AIProviderError as error:
            self._logger.warning("Agent step failed: %s", error)
            raise                                  # same error, passed on: callers see no difference
        for call in reply.tool_calls:
            self._logger.info("Model asked for %s(%s)", call.name, call.arguments)
        if not reply.tool_calls:
            self._logger.info("Model finished: %s", reply.text)
        return reply                               # the very same Reply, untouched
