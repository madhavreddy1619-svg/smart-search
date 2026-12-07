
import os
import unittest
import logging

from unittest.mock import Mock, patch
from fastapi.testclient import TestClient

from app.main import app
from app.services.ai_intent_service import PROVIDERS

logging.basicConfig(level=logging.INFO)

client = TestClient(app)


class TestSmartSearchIntegration(unittest.TestCase):

    def test_health_endpoint(self):

        response = client.get("/")

        self.assertEqual(response.status_code, 200)

    def test_direct_product_search(self):

        with patch(
            "app.services.intent_classifier.classify_with_ai"
        ) as mock_ai:

            response = client.post(
                "/smart-search",
                json={"query": "coffee"}
            )

            self.assertEqual(response.status_code, 200)

            data = response.json()

            self.assertEqual(
                data["intent"],
                "keyword_product"
            )

            self.assertEqual(
                data["page_type"],
                "standard_search"
            )

            self.assertIsInstance(data["products"], list)

            mock_ai.assert_not_called()

    def test_guided_search(self):

        response = client.post(
            "/smart-search",
            json={
                "query": "Conference room setup for 10 people"
            }
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["intent"], "occasion_goal")
        self.assertEqual(data["group_size"], 10)
        self.assertEqual(data["page_type"], "guided_results")
        self.assertGreater(len(data["sections"]), 0)

        product_count = sum(
            len(section["products"])
            for section in data["sections"]
        )

        self.assertGreater(product_count, 0)

    def test_ai_powered_search(self):

        response = client.post(
            "/smart-search",
            json={
                "query": (
                    "We are onboarding 20 employees "
                    "and need to equip their workstations"
                )
            }
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["intent"], "occasion_goal")
        self.assertEqual(data["group_size"], 20)
        self.assertTrue(data["business_purchase"])
        self.assertGreater(len(data["sections"]), 0)

    def test_empty_query(self):

        response = client.post(
            "/smart-search",
            json={"query": ""}
        )

        self.assertEqual(response.status_code, 422)

    def test_long_query(self):

        response = client.post(
            "/smart-search",
            json={"query": "a" * 501}
        )

        self.assertEqual(response.status_code, 422)

    def test_invalid_query_type(self):

        response = client.post(
            "/smart-search",
            json={"query": 12345}
        )

        self.assertEqual(response.status_code, 422)

    def test_all_providers_failure(self):

        failed_openai = Mock(
            side_effect=TimeoutError("Simulated failure")
        )

        failed_anthropic = Mock(
            side_effect=TimeoutError("Simulated failure")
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

                response = client.post(
                    "/smart-search",
                    json={
                        "query": (
                            "We are onboarding 20 employees "
                            "and need to equip their workstations"
                        )
                    }
                )

                self.assertEqual(response.status_code, 200)

                data = response.json()

                self.assertEqual(
                    data["intent"],
                    "zero_result_rescue"
                )

                self.assertEqual(
                    data["page_type"],
                    "standard_search"
                )

                self.assertIsInstance(
                    data["products"],
                    list
                )

                failed_openai.assert_called_once()
                failed_anthropic.assert_called_once()


if __name__ == "__main__":
    unittest.main(verbosity=2)
