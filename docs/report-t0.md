# T0 — лексер, парсер, AST

## 1. Что реализовано

- **Лексер.** Спецификация токенов Funny в виде регулярных выражений;
  построение НКА по Томпсону, детерминизация (subset construction),
  минимизация Хопкрофта. Токенизация по принципу maximal munch, явная
  ловушка для недопустимых символов, позиции `line:column`.
- **Парсер.** Рекурсивный спуск для объявлений, операторов и всех уровней
  приоритета выражений (`==>`; `||`; `&&`; сравнения; `+ -`; `* / %`;
  унарные; индексирование и вызовы).
- **AST.** Узлы с `kind`, позициями и дочерними объектами; вывод в JSON и
  в виде текстового дерева.
- **Обессахаривание.** `a[i] = v` превращается в
  `Assign(a, ArrayUpdate(a, i, v))`; вложенные обновления
  `a[i][j] = v` собираются изнутри наружу.
- **Вывод типов локальных.** Тип локальной без аннотации берётся из
  первого корректного присваивания или инициализатора; параметры и
  возвращаемые значения обязаны иметь явную аннотацию.
- **Тесты.** 29 лексических golden-кейсов, positive/negative программы
  парсера, 132 проверки семантики и вывода типов.

## 2. Архитектура

```text
source text
  -> funnyc.lexer    (regex -> NFA -> DFA -> minimized DFA; tokenize)
  -> funnyc.parser   (recursive descent -> AST; array-update desugaring)
  -> funnyc.sema     (symbol tables, unification, annotated AST)
```

Основные модули:

| Модуль | Назначение |
|---|---|
| `funnyc/lexer/regex_engine.py` | regex AST, конструкция Томпсона |
| `funnyc/lexer/automata.py` | объединение НКА, subset construction, ловушка |
| `funnyc/lexer/minimize.py` | минимизация Хопкрофта |
| `funnyc/lexer/tokenizer.py` | maximal munch, позиции токенов |
| `funnyc/parser/parser.py` | рекурсивный спуск и AST |
| `funnyc/parser/lexer.py` | адаптер ДКА-лексера для парсера |
| `funnyc/sema/checker.py` | области видимости, типы, диагностики |
| `funnyc/sema/typesys.py` | типы, унификация, occurs-check |

## 3. Как собрать и запустить

Из корня репозитория:

```bash
python3 -m funnyc.cli lexer all
python3 -m funnyc.cli tokens examples/arrays.fun
python3 -m funnyc.cli ast examples/arrays.fun --format tree
python3 -m funnyc.cli sema tests/sema/positive/arrays.fun --format json
```

Проверки:

```bash
python3 tests/parser/run_tests.py
python3 tests/parser/run_lexer_regression.py
python3 tests/lexer/regex_equivalence_test.py
python3 tests/sema/run_sema_tests.py
```

## 4. Ограничения

- Нет строковых литералов, `for`, `break`, `return expr;`.
- Парсер сообщает первую синтаксическую ошибку; семантический анализ
  собирает все ошибки по программе.
- Эталонные дампы токенов/AST пока хранятся в тестах лексера и парсера,
  а не в отдельной папке `tests/golden/`.

## 5. Бонусы

- Минимизация ДКА по Хопкрофту с несколькими классами принятия.
- Вывод типов локальных переменных без аннотации.
- Функциональное обновление массивов на уровне AST.
