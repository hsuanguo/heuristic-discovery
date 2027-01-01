"""Exact sanity checks on the switching example, separate from its general proof."""
from fractions import Fraction as Q
from itertools import combinations, product
import json
from pathlib import Path
import sys
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills/heuristic-discovery"
sys.path.insert(0, str(SKILL / "examples"))
import switching as sw


class SwitchingTests(unittest.TestCase):
    def test_counterexample_and_shortest_binary_trace(self):
        b, p, q = (0, 1, 0), (0, 2, 2), (0, 0, -2)
        self.assertTrue(sw.admissible(p, 1) and sw.admissible(q, 1))
        for z in product(range(-1, 3), repeat=3):
            self.assertEqual(sw.gain(b, z, p) + sw.gain(b, z, q),
                             -2 * sum((x - y) ** 2 for x, y in zip(z, b)))
        for k in range(1, 6):
            self.assertEqual(sw.shortest_binary(k), sw.baseline(k))
            self.assertFalse(sw.admissible(sw.baseline(k), k))
        for bad in (0, True, -1, 1.5):
            with self.assertRaises(ValueError):
                sw.baseline(bad)

    def test_decoder_handles_every_low_variation_grid_signal(self):
        for k in range(1, 4):
            b = sw.baseline(k)
            for f in product((-1, 0, Q(1, 2), 1), repeat=len(b)):
                # Determine admissibility independently of the search helper.
                changes = [abs(a - c) for a, c in zip(f, f[1:]) if a != c]
                if len(changes) <= k and sum(changes) <= k + 1:
                    z = sw.output(b, sw.encode(f))
                    self.assertEqual(sw.gain(b, z, f), Q(1, 2))
                    self.assertTrue(all((2 * x) % 1 == 0 for x in z))

    def test_single_world_defeats_each_entire_codebook(self):
        for k in (1, 2, 3):
            b = sw.baseline(k)
            pool = list(product((0, 1), repeat=len(b)))
            for book in combinations(pool, k):
                f = sw.defeat(k, book)
                self.assertTrue(sw.admissible(f, k))
                self.assertEqual(sum(map(abs, sw.jumps(f))), k + 1)
                for z in book:
                    self.assertLessEqual(sw.gain(b, z, f), 0)
                    if z != b:
                        self.assertLess(sw.gain(b, z, f), 0)

    def test_free_column_and_invertible_cases_use_exact_arithmetic(self):
        for a in ([[0, 0]], [[0, 2], [0, -3]], [[1, 2], [2, 4]],
                  [[0, 3], [2, 1]], [[4, -9], [1, Q(1, 7)]]):
            x = sw.nonpositive_direction(a)
            self.assertTrue(any(x))
            self.assertTrue(all(isinstance(v, Q) for v in x))
            for row in a:
                self.assertLessEqual(sum(v * w for v, w in zip(x, row)), 0)
        b = sw.baseline(2)
        for codebook in ([], [b, b, b], [b[:-1]]):
            with self.assertRaises(ValueError):
                sw.defeat(2, codebook)

    def test_variation_threshold_and_prefix_obstruction(self):
        for k in (1, 2, 3):
            b, r = sw.baseline(k), k + 1
            for v in (0, Q(1, 2), k, Q(2 * r - 1, 2), r, r + 1):
                out, floor = sw.bounded_edit(k, v)
                self.assertEqual(floor > 0, v < r)
                self.assertEqual(out == b, v >= r)
                for f in product((-1, 0, 1), repeat=len(b)):
                    if sum(map(abs, sw.jumps(f))) <= v:
                        self.assertGreaterEqual(sw.gain(b, out, f), floor)
                if v < r:
                    self.assertEqual(floor, Q(r - v) ** 2 / (4 * r - 2))
                    # One compatible constant signal makes the first nonzero edit unsafe.
                    i = next(j for j in range(len(b)) if b[j] != out[j])
                    f = (b[i],) * (i + 1)
                    self.assertLess(sw.gain(b[:i + 1], out[:i + 1], f), 0)

    def test_closest_world_prevents_integer_improvement(self):
        b = sw.baseline(2)
        for i in range(3):
            f = sw.output(b, i)
            self.assertTrue(sw.admissible(f, 2))
            self.assertEqual(sw.gain(b, f, f), Q(1, 2))
            for z in product(range(-1, 3), repeat=len(b)):
                self.assertLessEqual(sw.gain(b, z, f), 0)

    def test_shared_randomness_changes_the_information_tradeoff(self):
        for k in range(1, 6):
            b, r = sw.baseline(k), k + 1
            signals = [sw.output(b, i) for i in range(r)] + [(0,) * len(b)]
            for messages in range(1, r + 2):
                budget = messages - 1 if messages < r else r
                for indices in sw.lotteries(k, messages):
                    codes = {sw.encode_shared(f, indices) for f in signals}
                    self.assertTrue(all(0 <= c < messages for c in codes))
                    outputs = {sw.decode_shared(b, indices, c) for c in codes}
                    self.assertLessEqual(len(outputs), messages)
                    if messages < r:
                        self.assertIn(b, outputs)
                rates = [sw.full_saving_rate(k, messages, f) for f in signals]
                self.assertEqual(min(rates), Q(budget, r))
                self.assertEqual(rates[:-1], [Q(budget, r)] * r)
        self.assertEqual(sw.full_saving_rate(2, 2, (0, 0, 1, 0)), Q(1, 3))
        with self.assertRaises(ValueError):
            sw.decode_shared(sw.baseline(2), (0, 1, 2), 3)

    def test_example_ledger_agrees_with_code_lengths(self):
        ledger = SKILL / "examples/claims.jsonl.example"
        _, result = map(json.loads, ledger.read_text(encoding="utf-8").splitlines())
        for name, keys in (("all", range(1, 6)), ("single", [1])):
            for k in keys:
                outputs = {sw.output(sw.baseline(k), i) for i in range(k + 1)}
                self.assertEqual(len(outputs), k + 1)
            observed = max(k.bit_length() for k in keys)
            self.assertEqual(observed, result["claim_results"][name]["metrics"]["index.max_bits"])
