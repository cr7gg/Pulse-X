"""Reference arithmetic for testing proposed thresholds without a GPU.

The compiled Rust tests in tools/verify.py separately test the actual code.
"""
import unittest

MIB = 1 << 20
GIB = 1024 * MIB


def model(target):
    if target < GIB or target > 128 * GIB:
        return target, target
    guard = min(target // 16, max(32 * MIB, 256 * MIB - max(0, target - 6 * GIB) // 32))
    return target - guard, target - guard // 2


class BudgetModel(unittest.TestCase):
    def test_examples(self):
        for gb, expected in [(5, 256), (6, 256), (8, 192), (10, 128),
                             (12, 64), (13, 32), (16, 32), (24, 32), (32, 32)]:
            g, t = model(gb * GIB)
            self.assertEqual(gb * GIB - g, expected * MIB)
            self.assertEqual(gb * GIB - t, expected * MIB // 2)

    def test_sweep(self):
        low = high = 0
        for m in range(1024, 131073):
            target = m * MIB
            g, t = model(target)
            self.assertTrue(low < g < t < target and high < t)
            self.assertLessEqual(target - g, 256 * MIB)
            low, high = g, t

    def test_fallback(self):
        for target in (0, GIB-1, 128*GIB+1, 2**64-1):
            self.assertEqual(model(target), (target, target))
