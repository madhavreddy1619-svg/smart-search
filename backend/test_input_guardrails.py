
import unittest

from pydantic import ValidationError
from app.schemas.search_schema import SearchRequest


class TestInputGuardrails(unittest.TestCase):

    def test_valid_query(self):

        request = SearchRequest(
            query="Office setup for 20 employees"
        )

        self.assertEqual(
            request.query,
            "Office setup for 20 employees"
        )

    def test_empty_query(self):

        with self.assertRaises(ValidationError):
            SearchRequest(query="")

    def test_whitespace_query(self):

        with self.assertRaises(ValidationError):
            SearchRequest(query="     ")

    def test_long_query(self):

        with self.assertRaises(ValidationError):
            SearchRequest(query="a" * 501)

    def test_invalid_data_type(self):

        with self.assertRaises(ValidationError):
            SearchRequest(query=12345)

    def test_invalid_character(self):

        with self.assertRaises(ValidationError):
            SearchRequest(query="office\x00setup")

    def test_query_trimming(self):

        request = SearchRequest(
            query="   Wireless mouse   "
        )

        self.assertEqual(
            request.query,
            "Wireless mouse"
        )

    def test_maximum_allowed_length(self):

        request = SearchRequest(query="a" * 500)

        self.assertEqual(len(request.query), 500)


if __name__ == "__main__":
    unittest.main(verbosity=2)
