"""Четыре процедуры, для которых в REPORT.md построены доказательства.

Функции намеренно содержат только конструкции учебного подмножества:
присваивание, последовательность, if (в том числе без else), while и
индексированный доступ к массиву. Предусловия не проверяются внутри функций:
это допущения троек Хоара, а не дополнительные ветви программ.
"""

from collections.abc import MutableSequence, Sequence


def count_occurrences(a: Sequence[int], x: int) -> int:
    """Возвращает число вхождений x в a; массив a не изменяется."""
    n = len(a)
    c = 0
    i = 0
    while i < n:
        if a[i] == x:
            c = c + 1
        i = i + 1
    return c


def maximum_of_three(a: int, b: int, c: int) -> int:
    """Возвращает максимум трёх целых чисел."""
    m = a
    if b > m:
        m = b
    if c > m:
        m = c
    return m


def minimum(a: Sequence[int]) -> int:
    """Возвращает минимум непустого массива; массив a не изменяется."""
    n = len(a)
    m = a[0]
    i = 1
    while i < n:
        if a[i] < m:
            m = a[i]
        i = i + 1
    return m


def copy_positives(a: Sequence[int], b: MutableSequence[int]) -> int:
    """Копирует положительные элементы a в префикс b и возвращает их число.

    Предусловие: len(b) >= len(a), а a и b — разные массивы.
    Элементы b после записанного префикса не изменяются.
    """
    n = len(a)
    j = 0
    i = 0
    while i < n:
        if a[i] > 0:
            b[j] = a[i]
            j = j + 1
        i = i + 1
    return j
