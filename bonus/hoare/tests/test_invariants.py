"""Проверки инвариантов на начальных, промежуточных и конечных состояниях."""

import unittest

from hoare.procedures import count_occurrences
from hoare.specifications import (
    copy_invariant,
    count_invariant,
    loop_variant,
    minimum_invariant,
)


class InvariantTests(unittest.TestCase):
    def test_count_states(self) -> None:
        a = [2, 0, 2, 2, -1]
        x = 2
        for i in range(len(a) + 1):
            c = a[:i].count(x)
            with self.subTest(i=i):
                self.assertTrue(count_invariant(a, x, i, c))
                self.assertGreaterEqual(loop_variant(len(a), i), 0)
        self.assertEqual(count_occurrences(a, x), a.count(x))

    def test_minimum_states(self) -> None:
        a = [4, 2, 7, 2, -3]
        m = a[0]
        self.assertTrue(minimum_invariant(a, 1, m))
        for i in range(1, len(a)):
            if a[i] < m:
                m = a[i]
            with self.subTest(i=i + 1):
                self.assertTrue(minimum_invariant(a, i + 1, m))
                self.assertGreaterEqual(loop_variant(len(a), i + 1), 0)

    def test_copy_states(self) -> None:
        a = [3, -2, 0, 5, 7]
        b = [99] * len(a)
        expected: list[int] = []
        j = 0
        self.assertTrue(copy_invariant(a, b, 0, j))
        previous_variant = len(a)
        for i, value in enumerate(a):
            if value > 0:
                b[j] = value
                j += 1
                expected.append(value)
            self.assertTrue(copy_invariant(a, b, i + 1, j))
            current_variant = loop_variant(len(a), i + 1)
            self.assertLess(current_variant, previous_variant)
            self.assertGreaterEqual(current_variant, 0)
            previous_variant = current_variant
        self.assertEqual(b[:j], expected)

    def test_invariants_reject_wrong_states(self) -> None:
        self.assertFalse(count_invariant([1, 1], 1, 1, 0))
        self.assertFalse(minimum_invariant([2, 1], 2, 0))
        self.assertFalse(minimum_invariant([2, 3], 2, 1))
        self.assertFalse(copy_invariant([1, -2], [1, 99], 2, 0))


if __name__ == "__main__":
    unittest.main()
