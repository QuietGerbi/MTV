"""Исчерпывающие проверки P/Q на небольших конечных наборах входов."""

import itertools
import unittest

from hoare.procedures import (
    copy_positives,
    count_occurrences,
    maximum_of_three,
    minimum,
)
from hoare.specifications import (
    copy_postcondition,
    copy_precondition,
    count_postcondition,
    count_precondition,
    maximum_postcondition,
    maximum_precondition,
    minimum_postcondition,
    minimum_precondition,
)


class ProcedureSpecificationTests(unittest.TestCase):
    def test_precondition_boundaries(self) -> None:
        self.assertFalse(minimum_precondition([]))
        self.assertTrue(minimum_precondition([0]))
        a = [1, -2]
        self.assertFalse(copy_precondition(a, a))
        self.assertFalse(copy_precondition(a, [0]))
        self.assertTrue(copy_precondition(a, [0, 0]))

    def test_count_occurrences(self) -> None:
        for size in range(5):
            for values in itertools.product((-1, 0, 1), repeat=size):
                a = list(values)
                original = a.copy()
                for x in (-1, 0, 1, 2):
                    with self.subTest(a=a, x=x):
                        self.assertTrue(count_precondition(a, x))
                        result = count_occurrences(a, x)
                        self.assertTrue(count_postcondition(a, x, result))
                        self.assertEqual(a, original)

    def test_maximum_of_three(self) -> None:
        for a, b, c in itertools.product(range(-2, 3), repeat=3):
            with self.subTest(a=a, b=b, c=c):
                self.assertTrue(maximum_precondition(a, b, c))
                result = maximum_of_three(a, b, c)
                self.assertTrue(maximum_postcondition(a, b, c, result))

    def test_minimum(self) -> None:
        for size in range(1, 5):
            for values in itertools.product((-1, 0, 1), repeat=size):
                a = list(values)
                original = a.copy()
                with self.subTest(a=a):
                    self.assertTrue(minimum_precondition(a))
                    result = minimum(a)
                    self.assertTrue(minimum_postcondition(a, result))
                    self.assertEqual(a, original)

    def test_copy_positives(self) -> None:
        for size in range(5):
            for values in itertools.product((-1, 0, 1), repeat=size):
                a = list(values)
                original_a = a.copy()
                for extra_capacity in (0, 2):
                    b = [99] * (size + extra_capacity)
                    original_b = b.copy()
                    with self.subTest(a=a, extra_capacity=extra_capacity):
                        self.assertTrue(copy_precondition(a, b))
                        result = copy_positives(a, b)
                        self.assertTrue(copy_postcondition(a, b, result))
                        self.assertEqual(a, original_a)
                        self.assertEqual(b[result:], original_b[result:])


if __name__ == "__main__":
    unittest.main()
