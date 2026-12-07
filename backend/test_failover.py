
import os
import json
import logging

from unittest.mock import Mock, patch

from app.services.ai_intent_service import (
    classify_with_ai,
    PROVIDERS
)

logging.basicConfig(
    level=logging.INFO
)

query = (
    "We are onboarding 20 employees "
    "and need to equip their workstations"
)

failed_openai = Mock(
    side_effect=TimeoutError(
        "Simulated OpenAI service failure"
    )
)

print("\n--- AUTOMATIC FAILOVER TEST ---\n")

with patch.dict(
    os.environ,
    {"LLM_PROVIDER_ORDER": "openai,anthropic"}
):
    with patch.dict(
        PROVIDERS,
        {"openai": failed_openai}
    ):

        result = classify_with_ai(query)

        print(json.dumps(result, indent=4))

        failed_openai.assert_called_once()

        assert result["intent"] == "occasion_goal"
        assert result["goal"] == "new hire desk setup"
        assert result["group_size"] == 20
        assert result["business_purchase"] is True

        print("\nFAILOVER TEST PASSED")
