import os
import unittest
from datetime import datetime

# Avoid ADC lookup during module import in local tests.
os.environ.setdefault("FIRESTORE_EMULATOR_HOST", "127.0.0.1:8080")

from app.services.usage_tracker import UsageTrackingService


class _UsageObject:
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)


class _ResponseObject:
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)


class UsageTrackerTest(unittest.TestCase):
    def setUp(self):
        self.service = UsageTrackingService()

    def test_extract_token_usage_from_openai_like_fields(self):
        response = _ResponseObject(usage=_UsageObject(prompt_tokens=120, completion_tokens=45))
        input_tokens, output_tokens = self.service.extract_token_usage(response=response)
        self.assertEqual(input_tokens, 120)
        self.assertEqual(output_tokens, 45)

    def test_extract_token_usage_from_nested_dict_fields(self):
        response = {
            "usage": {
                "input_tokens": 88,
                "output_tokens": 12,
            }
        }
        input_tokens, output_tokens = self.service.extract_token_usage(response=response)
        self.assertEqual(input_tokens, 88)
        self.assertEqual(output_tokens, 12)

    def test_extract_token_usage_from_total_tokens_only(self):
        response = _ResponseObject(usage={"total_tokens": 300})
        input_tokens, output_tokens = self.service.extract_token_usage(response=response)
        self.assertEqual(input_tokens, 300)
        self.assertEqual(output_tokens, 0)

    def test_estimate_cost_uses_model_alias_prefix(self):
        cost_usd, cost_brl = self.service.estimate_cost(
            model="gpt-4o-mini-2024-07-18",
            input_tokens=1000,
            output_tokens=500,
        )
        self.assertAlmostEqual(cost_usd, 0.00045, places=10)
        self.assertAlmostEqual(cost_brl, 0.00225, places=10)

    def test_estimate_cost_for_deepseek_chat(self):
        cost_usd, cost_brl = self.service.estimate_cost(
            model="deepseek-chat",
            input_tokens=1000,
            output_tokens=1000,
        )
        self.assertAlmostEqual(cost_usd, 0.00042, places=10)
        self.assertAlmostEqual(cost_brl, 0.0021, places=10)

    def test_unknown_model_cost_defaults_to_zero(self):
        cost_usd, cost_brl = self.service.estimate_cost(
            model="unknown-model",
            input_tokens=1000,
            output_tokens=1000,
        )
        self.assertEqual(cost_usd, 0.0)
        self.assertEqual(cost_brl, 0.0)

    def test_estimate_cost_prefers_effective_rule_by_timestamp(self):
        pricing_rules = [
            {
                "id": "r1",
                "model_id": "gpt-4o-mini",
                "effective_from": datetime(2026, 1, 1, 0, 0, 0),
                "input": 0.001,
                "output": 0.002,
            },
            {
                "id": "r2",
                "model_id": "gpt-4o-mini",
                "effective_from": datetime(2026, 2, 1, 0, 0, 0),
                "input": 0.003,
                "output": 0.004,
            },
        ]

        cost_jan_usd, _ = self.service.estimate_cost(
            model="gpt-4o-mini",
            input_tokens=1000,
            output_tokens=1000,
            at=datetime(2026, 1, 15, 10, 0, 0),
            pricing_rules=pricing_rules,
        )
        self.assertAlmostEqual(cost_jan_usd, 0.003, places=10)

        cost_feb_usd, _ = self.service.estimate_cost(
            model="gpt-4o-mini",
            input_tokens=1000,
            output_tokens=1000,
            at=datetime(2026, 2, 15, 10, 0, 0),
            pricing_rules=pricing_rules,
        )
        self.assertAlmostEqual(cost_feb_usd, 0.007, places=10)


if __name__ == "__main__":
    unittest.main()
