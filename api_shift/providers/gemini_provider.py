"""Google Gemini provider using the current Interactions API."""

from time import perf_counter

from google import genai

from api_shift.config import GEMINI_MODEL, TEMPERATURE, get_required_env
from api_shift.providers.base import BaseLLMProvider, LLMResponse
from api_shift.schemas import MigrationResult


class GeminiProvider(BaseLLMProvider):
    def __init__(self) -> None:
        self.model = GEMINI_MODEL
        self.client = genai.Client(api_key=get_required_env("GEMINI_API_KEY"))

    def generate(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        started = perf_counter()
        interaction = self.client.interactions.create(
            model=self.model,
            input=user_prompt,
            system_instruction=system_prompt,
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": MigrationResult.model_json_schema(),
            },
            generation_config={"temperature": TEMPERATURE},
            # Uploaded source code should not be retained as an interaction history.
            store=False,
        )
        elapsed = perf_counter() - started

        content = interaction.output_text
        if not content:
            raise RuntimeError("Gemini returned an empty response.")

        usage = getattr(interaction, "usage", None)
        return LLMResponse(
            text=content,
            provider="gemini",
            model=self.model,
            latency_seconds=elapsed,
            input_tokens=getattr(usage, "total_input_tokens", None),
            output_tokens=getattr(usage, "total_output_tokens", None),
        )
