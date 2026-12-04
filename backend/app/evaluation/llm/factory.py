"""LLM provider selection based on configuration."""

import logging

from app.config import Settings
from app.evaluation.llm.base import DisabledLLMProvider, LLMProvider
from app.evaluation.llm.openai_compatible import OpenAICompatibleProvider

logger = logging.getLogger(__name__)


def build_llm_provider(settings: Settings) -> LLMProvider:
    if not settings.llm_enabled:
        return DisabledLLMProvider()
    if settings.llm_provider != "openai_compatible":
        logger.warning(
            "Unknown LLM provider %s; semantic evaluation will fail closed", settings.llm_provider
        )
    if not settings.llm_api_key:
        logger.warning("LLM_ENABLED=true but LLM_API_KEY is empty; evaluations will fail closed")
    return OpenAICompatibleProvider(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        model=settings.llm_model,
        timeout_seconds=settings.llm_timeout_seconds,
    )
