import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from contextknapsacklab import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"
GOOD = json.loads((ROOT / "clean.json").read_text(encoding="utf-8"))
BAD = json.loads((ROOT / "flagged.json").read_text(encoding="utf-8"))


class AcceptanceTest(unittest.TestCase):
    def test_positive(self):
        self.assertTrue(analyze(GOOD, ROOT)["ok"])

    def test_negative(self):
        self.assertFalse(analyze(BAD, ROOT)["ok"])

    def test_deterministic(self):
        self.assertEqual(analyze(GOOD, ROOT), analyze(GOOD, ROOT))

    def test_cli_positive_negative(self):
        for name, code in [("clean", 0), ("flagged", 1)]:
            with self.subTest(name=name):
                p = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "contextknapsacklab",
                        str(ROOT / (name + ".json")),
                        "--json",
                    ],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(p.returncode, code, p.stderr)
                self.assertEqual(json.loads(p.stdout), analyze(GOOD if code == 0 else BAD, ROOT))

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text('{"x":1,"x":2}', encoding="utf-8")
            r = subprocess.run(
                [sys.executable, "-m", "contextknapsacklab", str(p), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r.returncode, 2)
            self.assertIn("duplicate JSON key", r.stderr)

    def test_optimal(self):
        self.assertEqual(analyze(GOOD, ROOT)["details"]["selected"], ["A", "B", "required"])

    def test_no_selection(self):
        r = analyze({"budget": 0, "chunks": []}, ROOT)
        self.assertEqual(r["summary"]["total_value"], 0)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            analyze({"budget": 2, "chunks": [{"id": "A", "tokens": 1, "value": 1}] * 2}, ROOT)

    def test_random_against_exhaustive_oracle(self):
        import random
        from itertools import combinations

        rng = random.Random(11)
        for _ in range(40):
            chunks = [
                {"id": str(i), "tokens": rng.randint(1, 7), "value": rng.randint(0, 12)}
                for i in range(6)
            ]
            budget = rng.randint(0, 20)
            expected = max(
                sum(chunks[i]["value"] for i in subset)
                for k in range(7)
                for subset in combinations(range(6), k)
                if sum(chunks[i]["tokens"] for i in subset) <= budget
            )
            actual = analyze({"budget": budget, "chunks": chunks}, ROOT)
            self.assertEqual(actual["summary"]["total_value"], expected)

    def test_large_budget_required_chunks_do_not_consume_dp_states(self):
        chunks = [{"id": str(i), "tokens": 5, "value": 1, "required": True} for i in range(198)]
        chunks += [
            {"id": "zero", "tokens": 1, "value": 0},
            {"id": "small", "tokens": 1, "value": 2},
        ]
        r = analyze({"budget": 100000, "chunks": chunks}, ROOT)
        self.assertEqual(r["summary"]["used_tokens"], 991)
        self.assertEqual(r["summary"]["total_value"], 200)
        self.assertEqual(r["details"]["omitted"], ["zero"])

    def test_effective_budget_is_bounded_by_sum_of_candidate_costs(self):
        chunks = [{"id": str(i), "tokens": 2, "value": 1} for i in range(200)]
        r = analyze({"budget": 100000, "chunks": chunks}, ROOT)
        self.assertEqual(r["summary"]["used_tokens"], 400)
        self.assertEqual(r["summary"]["total_value"], 200)
        self.assertEqual(r["details"]["omitted"], [])

    def test_compute_limit_still_rejects_expensive_problem(self):
        chunks = [{"id": str(i), "tokens": 100000, "value": 1} for i in range(200)]
        with self.assertRaisesRegex(ValueError, "exact DP limit"):
            analyze({"budget": 100000, "chunks": chunks}, ROOT)

    def test_required_constraints_and_all_tie_rules_against_oracle(self):
        import random
        from itertools import combinations

        rng = random.Random(231)
        for _ in range(80):
            chunks = [
                {
                    "id": str(i),
                    "tokens": rng.randint(1, 6),
                    "value": rng.randint(0, 6),
                    "required": rng.choice([False, False, True]),
                }
                for i in range(7)
            ]
            budget = rng.randint(0, 20)
            feasible = []
            required = {c["id"] for c in chunks if c["required"]}
            for n in range(len(chunks) + 1):
                for subset in combinations(chunks, n):
                    ids = tuple(sorted(c["id"] for c in subset))
                    cost = sum(c["tokens"] for c in subset)
                    if cost <= budget and required.issubset(ids):
                        value = sum(c["value"] for c in subset)
                        feasible.append((-value, cost, ids))
            actual = analyze({"budget": budget, "chunks": chunks}, ROOT)
            rng.shuffle(chunks)
            self.assertEqual(actual, analyze({"budget": budget, "chunks": chunks}, ROOT))
            if not feasible:
                self.assertFalse(actual["ok"])
            else:
                value, cost, ids = min(feasible)
                self.assertEqual(actual["summary"]["total_value"], -value)
                self.assertEqual(actual["summary"]["used_tokens"], cost)
                self.assertEqual(actual["details"]["selected"], list(ids))
