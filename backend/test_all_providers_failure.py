
import os
import json
import logging

from unittest.mock import Mock, patch

from app.services.ai_intent_service import PROVIDERS

from app.services.intent_classifier import (
    classify_intent,
    classify_with_rules
)

logging.basicConfig(level=logging.INFO)


query = "We are onboarding 20 employees and need to equip their workstations"


# Simulate OpenAI failure
openai_provider = Mock()

openai_provider.generate_json.side_effect = TimeoutError(
    "Simulated OpenAI failure"
)


# Simulate Anthropic failure
anthropic_provider = Mock()

anthropic_provider.generate_json.side_effect = TimeoutError(
    "Simulated Anthropic failure"
)


failed_openai = Mock(return_value=openai_provider)

failed_anthropic = Mock(return_value=anthropic_provider)


print("\n--- ALL PROVIDERS FAILURE TEST ---\n")


# Confirm the query requires AI
expected_result = classify_with_rules(query)

assert expected_result["intent"] == "zero_result_rescue", (
    "Choose a query that cannot be classified by rules."
)


with patch.dict(
    os.environ,
    {"LLM_PROVIDER_ORDER": "openai,anthropic"}
):

    with patch.dict(
        PROVIDERS,
        {
            "openai": failed_openai,
            "anthropic": failed_anthropic
        }
    ):

        result = classify_intent(query)

        print("\nFallback result:")

        print(json.dumps(result, indent=4))

        openai_provider.generate_json.assert_called_once()

        anthropic_provider.generate_json.assert_called_once()

        assert result == expected_result

        assert result["source"] == "rules"

        assert result["page_type"] == "standard_search"

        print("\nGRACEFUL DEGRADATION TEST PASSED")
