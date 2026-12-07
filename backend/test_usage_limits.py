"""Public-demo guards: per-visitor rate limit, daily LLM budget, /api routes, CORS."""
import os
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault("DATABASE_URL", "sqlite://")
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import usage_limits
from app.main import app
from app.models.product_model import Base
from app.models import usage_model  # noqa: F401  (registers usage_counters)
from app.services.ai_intent_service import PROVIDERS, classify_with_ai

GOOD = dict(intent="zero_result_rescue", goal=None, shopper_type="unknown",
            business_purchase=False, group_size=None)


class TestUsageLimits(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                                    poolclass=StaticPool)
        Base.metadata.create_all(self.engine)
        self.session = patch.object(usage_limits, "SessionLocal", sessionmaker(bind=self.engine))
        self.session.start()
        self.client = TestClient(app)

    def tearDown(self):
        self.session.stop()
        self.engine.dispose()

    def post_empty(self, path="/smart-search", **headers):
        # Validation errors still count, which keeps these tests off the catalog.
        return self.client.post(path, json={"query": ""}, headers=headers).status_code

    def test_rate_limit_returns_429_and_counts_api_path(self):
        with patch.dict(os.environ, {"RATE_LIMIT_PER_MINUTE": "2"}):
            self.assertEqual(self.post_empty(), 422)
            self.assertEqual(self.post_empty("/api/smart-search"), 422)
            blocked = self.client.post("/smart-search", json={"query": ""})
        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(blocked.headers["retry-after"], "60")
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_vercel_limits_each_visitor_separately(self):
        with patch.dict(os.environ, {"RATE_LIMIT_PER_MINUTE": "1", "VERCEL": "1"}):
            self.assertEqual(self.post_empty(**{"x-real-ip": "1.1.1.1"}), 422)
            self.assertEqual(self.post_empty(**{"x-real-ip": "1.1.1.1"}), 429)
            self.assertEqual(self.post_empty(**{"x-real-ip": "2.2.2.2"}), 422)

    def test_rate_limit_disabled(self):
        with patch.dict(os.environ, {"RATE_LIMIT_PER_MINUTE": "0"}):
            for _ in range(5):
                self.assertEqual(self.post_empty(), 422)

    def test_rate_limit_fails_open_without_database(self):
        with patch.dict(os.environ, {"RATE_LIMIT_PER_MINUTE": "1"}), \
                patch.object(usage_limits, "_increment", side_effect=RuntimeError("db down")):
            for _ in range(3):
                self.assertEqual(self.post_empty(), 422)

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

    def test_api_prefix_health(self):
        self.assertEqual(self.client.get("/api/").json(), self.client.get("/").json())

    def test_cors_allows_configured_origin(self):
        response = self.client.options("/smart-search", headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        })
        self.assertEqual(response.headers.get("access-control-allow-origin"), "http://localhost:5173")


if __name__ == "__main__":
    unittest.main()
