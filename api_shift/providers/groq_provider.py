"""Groq chat-completions provider."""

from time import perf_counter

from groq import Groq

from api_shift.config import GROQ_MODEL, MAX_OUTPUT_TOKENS, get_required_env
from api_shift.providers.base import BaseLLMProvider, LLMResponse


class GroqProvider(BaseLLMProvider):
    def __init__(self) -> None:
        self.model = GROQ_MODEL
        self.client = Groq(api_key=get_required_env("GROQ_API_KEY"))

    def generate(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        started = perf_counter()
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            max_completion_tokens=MAX_OUTPUT_TOKENS,
        )
        elapsed = perf_counter() - started

        content = response.choices[0].message.content
        if not content:
            raise RuntimeError("Groq returned an empty response.")

        usage = response.usage
        return LLMResponse(
            text=content,
            provider="groq",
            model=self.model,
            latency_seconds=elapsed,
            input_tokens=getattr(usage, "prompt_tokens", None),
            output_tokens=getattr(usage, "completion_tokens", None),
        )
