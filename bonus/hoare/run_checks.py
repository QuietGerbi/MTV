#!/usr/bin/env python3
"""Опциональный скрипт HW6: проверка P/Q на нескольких входах."""

from collections.abc import Callable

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


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def check_count(a: list[int], x: int) -> None:
    original = a.copy()
    require(count_precondition(a, x), "не выполнено P(count)")
    result = count_occurrences(a, x)
    require(count_postcondition(a, x, result), "не выполнено Q(count)")
    require(a == original, "count_occurrences изменила входной массив")


def check_maximum(a: int, b: int, c: int) -> None:
    require(maximum_precondition(a, b, c), "не выполнено P(max3)")
    result = maximum_of_three(a, b, c)
    require(maximum_postcondition(a, b, c, result), "не выполнено Q(max3)")


def check_minimum(a: list[int]) -> None:
    original = a.copy()
    require(minimum_precondition(a), "не выполнено P(minimum)")
    result = minimum(a)
    require(minimum_postcondition(a, result), "не выполнено Q(minimum)")
    require(a == original, "minimum изменила входной массив")


def check_copy(a: list[int], extra_capacity: int = 0) -> None:
    original_a = a.copy()
    b = [-(index + 1) for index in range(len(a) + extra_capacity)]
    original_b = b.copy()
    require(copy_precondition(a, b), "не выполнено P(copy)")
    result = copy_positives(a, b)
    require(copy_postcondition(a, b, result), "не выполнено Q(copy)")
    require(a == original_a, "copy_positives изменила входной массив a")
    require(
        b[result:] == original_b[result:],
        "copy_positives изменила суффикс b после результата",
    )


def run_group(name: str, cases: list[Callable[[], None]]) -> int:
    for number, case in enumerate(cases, start=1):
        case()
        print(f"[OK] {name}, пример {number}")
    return len(cases)


def main() -> None:
    total = 0
    total += run_group(
        "count_occurrences",
        [
            lambda: check_count([], 0),
            lambda: check_count([1, 2, 1, 3, 1], 1),
            lambda: check_count([0, -1, 0, -1], -1),
            lambda: check_count([7], 8),
            lambda: check_count([-3, -3, -3], -3),
        ],
    )
    total += run_group(
        "maximum_of_three",
        [
            lambda: check_maximum(1, 2, 3),
            lambda: check_maximum(3, 2, 1),
            lambda: check_maximum(2, 3, 1),
            lambda: check_maximum(-5, -2, -9),
            lambda: check_maximum(4, 4, 4),
            lambda: check_maximum(0, -1, 0),
        ],
    )
    total += run_group(
        "minimum",
        [
            lambda: check_minimum([1]),
            lambda: check_minimum([3, 1, 2, 1]),
            lambda: check_minimum([-2, -5, -1]),
            lambda: check_minimum([0, 0, 0]),
            lambda: check_minimum([4, 3, 2, 1]),
            lambda: check_minimum([-7, 0, 8, -7]),
        ],
    )
    total += run_group(
        "copy_positives",
        [
            lambda: check_copy([]),
            lambda: check_copy([1, -2, 3, 0, 4]),
            lambda: check_copy([-1, -2, 0]),
            lambda: check_copy([1, 2, 3]),
            lambda: check_copy([0, 5, 0, 6, -7, 8], extra_capacity=3),
        ],
    )
    print(f"\nВсе {total} примеров прошли: предусловия и постусловия выполнены.")
    print("Проверка примеров дополняет, но не заменяет доказательства из REPORT.md.")


if __name__ == "__main__":
    main()
