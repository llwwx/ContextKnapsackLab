"""Regressions for exclusive variants."""

import json
import unittest
from itertools import combinations
from pathlib import Path

from contextknapsacklab import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"


def example(name="exclusive_variants"):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8"))


class ExclusiveVariantsTests(unittest.TestCase):
    def test_published_report_and_input_stability(self):
        data = example()
        self.assertEqual(analyze(data, ROOT), example("exclusive_variants.report"))
        self.assertEqual(data, example())

    def test_summary_releases_budget_for_independent_evidence(self):
        got = analyze(example(), ROOT)
        self.assertEqual(got["summary"]["total_value"], 17)
        self.assertEqual(got["details"]["selected_variants"], {"paper": "abstract"})

    def test_required_member_locks_group_or_reports_conflict(self):
        data = example()
        a, b, _ = data["chunks"]
        a["required"] = True
        self.assertEqual(analyze(data, ROOT)["details"]["selected"], ["full"])
        b["required"] = True
        report = analyze(data, ROOT)
        self.assertFalse(report["ok"])
        self.assertEqual(report["details"]["groups"], {"paper": ["abstract", "full"]})

    def test_grouped_budget_against_exhaustive_selection(self):
        chunks = example()["chunks"]
        chunks.extend(
            [
                {"id": "A", "tokens": 2, "value": 4, "alternative_group": "extra"},
                {"id": "B", "tokens": 2, "value": 4, "alternative_group": "extra"},
                {"id": "Q", "tokens": 2, "value": 4},
            ]
        )
        for budget in range(21):
            feasible = []
            for count in range(len(chunks) + 1):
                for subset in combinations(chunks, count):
                    groups = [c["alternative_group"] for c in subset if "alternative_group" in c]
                    cost = sum(c["tokens"] for c in subset)
                    if len(groups) == len(set(groups)) and cost <= budget:
                        feasible.append(
                            (
                                -sum(c["value"] for c in subset),
                                cost,
                                sorted(c["id"] for c in subset),
                            )
                        )
            got = analyze({"budget": budget, "chunks": list(reversed(chunks))}, ROOT)
            self.assertEqual(got["details"]["selected"], min(feasible)[2])

    def test_empty_group_has_no_implicit_semantics(self):
        for group in (False, None, "  "):
            data = example()
            data["chunks"][0]["alternative_group"] = group
            with self.assertRaises(ValueError):
                analyze(data, ROOT)
