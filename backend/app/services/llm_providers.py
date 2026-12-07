
import json
import os
import logging
import math

from typing import Any, Protocol

from openai import OpenAI
from anthropic import Anthropic


logger = logging.getLogger(__name__)


class LLMProvider(Protocol):

    def generate_json(
        self,
        instructions: str,
        query: str,
        schema: dict
    ) -> dict[str, Any]:
        ...


# Used when the host does not set OPENAI_MODEL / ANTHROPIC_MODEL.
DEFAULT_OPENAI_MODEL = "gpt-5.6-luna"
DEFAULT_ANTHROPIC_MODEL = "claude-haiku-5-5"


def required_env(name: str) -> str:

    value = os.getenv(name)

    if not value:
        raise RuntimeError(f"{name} is missing.")

    return value


def parse_json(raw_text: str) -> dict[str, Any]:

    if not raw_text:
        raise ValueError("Empty AI response.")

    result = json.loads(raw_text)

    if not isinstance(result, dict):
        raise ValueError("Expected a JSON object.")

    return result


def calculate_cost(
    provider: str,
    input_tokens: int,
    output_tokens: int
) -> float | None:

    prefix = provider.upper()

    input_price = os.getenv(f"{prefix}_INPUT_PRICE")
    output_price = os.getenv(f"{prefix}_OUTPUT_PRICE")

    if input_price is None or output_price is None:
        return None

    try:

        input_rate = float(input_price)
        output_rate = float(output_price)

        if not all(
            math.isfinite(rate) and rate >= 0
            for rate in (input_rate, output_rate)
        ):
            return None

        return (
            input_tokens * input_rate
            + output_tokens * output_rate
        ) / 1_000_000

    except ValueError:
        return None


def record_usage(
    provider: str,
    model: str,
    input_tokens: int,
    output_tokens: int
) -> dict[str, Any]:

    estimated_cost = calculate_cost(
        provider,
        input_tokens,
        output_tokens
    )

    metrics = {
        "provider": provider,
        "model": model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
        "estimated_cost_usd": estimated_cost
    }

    logger.info(
        "LLM_USAGE %s",
        json.dumps(metrics)
    )

    return metrics


class OpenAIProvider:

    def __init__(self):

        self.model = os.getenv("OPENAI_MODEL") or DEFAULT_OPENAI_MODEL
        self.last_metrics = None

        self.client = OpenAI(
            api_key=required_env("OPENAI_API_KEY"),
            timeout=30.0,
            max_retries=0
        )

    def generate_json(
        self,
        instructions: str,
        query: str,
        schema: dict
    ) -> dict[str, Any]:

        response = self.client.responses.create(
            model=self.model,
            instructions=instructions,
            input=query,
            max_output_tokens=1024,
            text={
                "format": {
                    "type": "json_schema",
                    "name": "search_result",
                    "schema": schema,
                    "strict": True
                }
            }
        )

        if response.usage is not None:

            self.last_metrics = record_usage(
                provider="openai",
                model=response.model,
                input_tokens=response.usage.input_tokens,
                output_tokens=response.usage.output_tokens
            )

        if response.status != "completed":
            raise ValueError(
                "Incomplete OpenAI response."
            )

        return parse_json(response.output_text)


class AnthropicProvider:

    def __init__(self):

        self.model = os.getenv("ANTHROPIC_MODEL") or DEFAULT_ANTHROPIC_MODEL
        self.last_metrics = None

        self.client = Anthropic(
            api_key=required_env("ANTHROPIC_API_KEY"),
            timeout=30.0,
            max_retries=0
        )

    def generate_json(
        self,
        instructions: str,
        query: str,
        schema: dict
    ) -> dict[str, Any]:

        response = self.client.messages.create(
            model=self.model,
            system=instructions,
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": query
                }
            ],
            output_config={
                "format": {
                    "type": "json_schema",
                    "schema": schema
                }
            }
        )

        self.last_metrics = record_usage(
            provider="anthropic",
            model=response.model,
            input_tokens=(
                response.usage.input_tokens
                + (getattr(
                    response.usage,
                    "cache_read_input_tokens",
                    0
                ) or 0)
                + (getattr(
                    response.usage,
                    "cache_creation_input_tokens",
                    0
                ) or 0)
            ),
            output_tokens=response.usage.output_tokens
        )

        if response.stop_reason != "end_turn":
            raise ValueError(
                "Incomplete Claude response."
            )

        raw_text = "".join(
            block.text
            for block in response.content
            if block.type == "text"
        )

        return parse_json(raw_text)

