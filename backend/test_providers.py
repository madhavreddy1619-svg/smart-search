
import json

from pathlib import Path
from dotenv import load_dotenv

from app.services.llm_providers import (
    LLMProvider,
    OpenAIProvider,
    AnthropicProvider
)

load_dotenv(Path(__file__).with_name(".env"))


SCHEMA = {
    "type": "object",
    "properties": {
        "goal": {
            "type": "string"
        },
        "group_size": {
            "type": ["integer", "null"]
        },
        "business_purchase": {
            "type": "boolean"
        }
    },
    "required": [
        "goal",
        "group_size",
        "business_purchase"
    ],
    "additionalProperties": False
}


instructions = """
Analyze the customer's shopping query.

Identify the shopping goal, group size,
and whether it is a business purchase.

Do not invent information.
"""


query = "Set up a conference room for 20 employees"


def test_provider(provider: LLMProvider):

    result = provider.generate_json(
        instructions,
        query,
        SCHEMA
    )

    print(json.dumps(result, indent=4))


for provider_class in [
    OpenAIProvider,
    AnthropicProvider
]:

    print(f"\nTesting {provider_class.__name__}")

    try:
        provider = provider_class()

        test_provider(provider)

        print("SUCCESS")

    except Exception as error:

        print("FAILED:", type(error).__name__)
