#!/usr/bin/env python3
"""Unit tests for claims_tier_b of receipt_hygiene_check.py (stdlib unittest).

    python3 scripts/test_receipt_hygiene_unit.py
"""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


hyg = _load("receipt_hygiene_check")


class ClaimsTierBTests(unittest.TestCase):
    def test_plain_tier_b_is_a_claim(self) -> None:
        self.assertTrue(hyg.claims_tier_b({"tier": "B"}))
        self.assertTrue(hyg.claims_tier_b({"proposed_tier": "Tier B (interval arithmetic)"}))

    def test_tier_keys_are_compared_in_lower_case(self) -> None:
        self.assertTrue(hyg.claims_tier_b({"Target_Tier": "B"}))

    def test_legend_of_all_tiers_is_not_a_claim(self) -> None:
        self.assertFalse(hyg.claims_tier_b({"tier": "A / A-cond / B / L / N"}))
        self.assertFalse(hyg.claims_tier_b({"proposed_tier": "proposed tier A/A-cond/B/L/N, awaiting review"}))

    def test_other_tiers_are_not_a_claim(self) -> None:
        for value in ("N", "A", "A-cond", "L"):
            self.assertFalse(hyg.claims_tier_b({"tier": value}), value)

    def test_b_under_another_key_is_not_a_claim(self) -> None:
        self.assertFalse(hyg.claims_tier_b({"label": "B", "branch": "Tier B", "tiers_seen": ["B"]}))

    def test_b_inside_a_longer_token_is_not_a_claim(self) -> None:
        for value in ("B-like", "TierBeta", "ABC", "B_2"):
            self.assertFalse(hyg.claims_tier_b({"tier": value}), value)

    def test_nesting_is_followed(self) -> None:
        self.assertTrue(hyg.claims_tier_b({"results": [{"meta": {"target_tiers": ["N", "B"]}}]}))
        self.assertTrue(hyg.claims_tier_b({"tier": {"claimed": "B", "reason": "exact"}}))
        self.assertFalse(hyg.claims_tier_b({"results": [{"meta": {"target_tiers": ["N", "L"]}}]}))

    def test_empty_receipt_is_not_a_claim(self) -> None:
        self.assertFalse(hyg.claims_tier_b({}))


if __name__ == "__main__":
    unittest.main(verbosity=2)
