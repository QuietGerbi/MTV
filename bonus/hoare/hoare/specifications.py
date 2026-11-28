"""Исполняемые аналоги формул P, Q, инвариантов и вариантов из REPORT.md.

Эти функции проверяют формулы на конкретных состояниях. Они не заменяют
символическое доказательство для всех допустимых входов. В проверках массивы
представлены встроенными списками: для copy_positives это позволяет точно
проверить отсутствие совмещения a и b.
"""

from collections.abc import Sequence


def positives_prefix(a: Sequence[int], i: int) -> list[int]:
    """Pos(i): положительные элементы a[0:i] в исходном порядке."""
    return [value for value in a[:i] if value > 0]


def count_precondition(a: Sequence[int], x: int) -> bool:
    del x
    return len(a) >= 0


def count_postcondition(a: Sequence[int], x: int, result: int) -> bool:
    return result == sum(value == x for value in a)


def count_invariant(a: Sequence[int], x: int, i: int, c: int) -> bool:
    return (
        0 <= i <= len(a)
        and c == sum(value == x for value in a[:i])
    )


def maximum_precondition(a: int, b: int, c: int) -> bool:
    del a, b, c
    return True


def maximum_postcondition(a: int, b: int, c: int, result: int) -> bool:
    return result in (a, b, c) and result >= max(a, b, c)


def minimum_precondition(a: Sequence[int]) -> bool:
    return len(a) > 0


def minimum_postcondition(a: Sequence[int], result: int) -> bool:
    return (
        len(a) > 0
        and all(result <= value for value in a)
        and any(result == value for value in a)
    )


def minimum_invariant(a: Sequence[int], i: int, m: int) -> bool:
    prefix = a[:i]
    return (
        1 <= i <= len(a)
        and all(m <= value for value in prefix)
        and any(m == value for value in prefix)
    )


def _independent_lists(a: Sequence[int], b: Sequence[int]) -> bool:
    """Проверяемое отсутствие совмещения для поддерживаемого представления.

    Два разных встроенных list не разделяют изменяемые ячейки элементов.
    Ограничение на list исключает нестандартные просмотры общего хранилища,
    для которых одной проверки ``a is not b`` было бы недостаточно.
    """
    return type(a) is list and type(b) is list and a is not b


def copy_precondition(a: Sequence[int], b: Sequence[int]) -> bool:
    return (
        _independent_lists(a, b)
        and len(a) >= 0
        and len(b) >= len(a)
    )


def copy_postcondition(
    a: Sequence[int], b: Sequence[int], result: int
) -> bool:
    expected = positives_prefix(a, len(a))
    return (
        0 <= result <= len(a)
        and len(b) >= len(a)
        and result == len(expected)
        and list(b[:result]) == expected
    )


def copy_invariant(
    a: Sequence[int], b: Sequence[int], i: int, j: int
) -> bool:
    expected = positives_prefix(a, i)
    return (
        _independent_lists(a, b)
        and len(b) >= len(a)
        and 0 <= i <= len(a)
        and 0 <= j <= i
        and j == len(expected)
        and list(b[:j]) == expected
    )


def loop_variant(n: int, i: int) -> int:
    """Общий вариант трёх циклов: t = N - i."""
    return n - i
