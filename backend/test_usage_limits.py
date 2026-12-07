"""Public-demo guards: per-client rate limit, daily LLM budget, CORS origins."""
import os
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault("DATABASE_URL", "sqlite://")
from fastapi.testclient import TestClient

from app.main import app
from app.services.ai_intent_service import PROVIDERS, classify_with_ai
from app.usage_limits import llm_budget, search_rate_limiter

GOOD = dict(intent="zero_result_rescue", goal=None, shopper_type="unknown",
            business_purchase=False, group_size=None)


class TestUsageLimits(unittest.TestCase):
    def setUp(self):
        search_rate_limiter.reset()
        llm_budget.reset()
        self.client = TestClient(app)

    def tearDown(self):
        search_rate_limiter.reset()
        llm_budget.reset()

    def test_rate_limit_returns_429(self):
        with patch.dict(os.environ, {"RATE_LIMIT_PER_MINUTE": "2"}), \
                patch("app.routers.search.classify_intent", side_effect=RuntimeError("stop")):
            # Validation errors still count, and keep the test free of the catalog.
            for _ in range(2):
                self.assertEqual(self.client.post("/smart-search", json={"query": ""}).status_code, 422)
            blocked = self.client.post("/smart-search", json={"query": ""})
        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(blocked.headers["retry-after"], "60")
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_rate_limit_disabled(self):
        with patch.dict(os.environ, {"RATE_LIMIT_PER_MINUTE": "0"}):
            for _ in range(5):
                self.assertEqual(self.client.post("/smart-search", json={"query": ""}).status_code, 422)

    def test_daily_budget_stops_provider_calls(self):
        provider = Mock()
        provider.generate_json.return_value = GOOD
        factory = Mock(return_value=provider)
        with patch.dict(os.environ, {"DAILY_LLM_CALL_LIMIT": "1", "LLM_PROVIDER_ORDER": "openai"}), \
                patch.dict(PROVIDERS, {"openai": factory}):
            self.assertEqual(classify_with_ai("something odd")["provider"], "openai")
            with self.assertRaises(RuntimeError):
                classify_with_ai("something odd")
        self.assertEqual(factory.call_count, 1)

    def test_zero_budget_means_rules_only(self):
        factory = Mock()
        with patch.dict(os.environ, {"DAILY_LLM_CALL_LIMIT": "0", "LLM_PROVIDER_ORDER": "openai"}), \
                patch.dict(PROVIDERS, {"openai": factory}):
            with self.assertRaises(RuntimeError):
                classify_with_ai("something odd")
        factory.assert_not_called()

    def test_cors_allows_configured_origin(self):
        response = self.client.options("/smart-search", headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        })
        self.assertEqual(response.headers.get("access-control-allow-origin"), "http://localhost:5173")


if __name__ == "__main__":
    unittest.main()
