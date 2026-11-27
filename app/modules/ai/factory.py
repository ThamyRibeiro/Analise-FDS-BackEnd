from app.modules.ai.openai_compatible import OpenAiCompatibleProvider
from app.modules.ai.service import AiAssistanceService
from app.shared.config import Settings


def create_ai_assistance_service(settings: Settings) -> AiAssistanceService | None:
    if not settings.ai_enabled:
        return None
    provider = OpenAiCompatibleProvider(
        endpoint=settings.ai_endpoint,
        api_key=settings.ai_api_key.get_secret_value(),
        model=settings.ai_model,
        provider_name=settings.ai_provider_name,
        timeout_seconds=settings.ai_timeout_seconds,
    )
    return AiAssistanceService(
        provider,
        enabled=True,
        max_context_chars=settings.ai_max_context_chars,
        min_confidence=settings.ai_min_confidence,
        input_cost_per_million_tokens=settings.ai_input_cost_per_million_tokens,
        output_cost_per_million_tokens=settings.ai_output_cost_per_million_tokens,
    )
