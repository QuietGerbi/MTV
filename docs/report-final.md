# Финал — JVM-бэкенд

## 1. Что реализовано
- Все opcode IR `funny-tac-v1` транслируются в Jasmin.
- `int`, `bool`, `int[]`, `bool[]`, вложенные массивы (`T[][]`…), значения-функции.
- Команды `compile` и `run`, автоматическая сборка `funny-runtime.jar`, e2e-тесты.
- Частично: многозначный возврат есть в ABI бэкенда (`int[]` / `Object[]`), но во фронтенде нет
  кортежного присваивания (`q, m = divmod(a, b)`), поэтому вызвать такую функцию из Funny нельзя.

## 2. Архитектура
`AST -> sema -> IR -> codegen (abi, emit, jasmin) -> Jasmin -> .class`

| Funny | JVM |
|---|---|
| `int` / `bool` | `I` / `Z` |
| `int[]`, `bool[]` | `ImmutableIntArray` |
| `T[][]`… | `ImmutableArray` |
| значение-функция | `int` (symbol id) + статический диспетчер |
| 0 / 1 / n результатов | `V` / значение / `int[]` или `Object[]` |

Проверки времени выполнения выполняет JVM: `ArithmeticException` (деление на 0),
`ArrayIndexOutOfBoundsException`. `assert` бросает `AssertionError` с координатами источника.

## 3. Как собрать и запустить
Нужны Python 3.9+, JDK 9+ (class-файлы запускаются на Java 8+), Jasmin
(`lib/jasmin.jar`, `JASMIN_JAR` или команда `jasmin`).

```bash
# все тесты (лексер, парсер, сема, IR, e2e)
make test

# или по отдельности:
python3 tests/parser/run_tests.py
python3 tests/parser/run_lexer_regression.py
python3 tests/lexer/regex_equivalence_test.py
python3 tests/sema/run_sema_tests.py
python3 tests/ir/run_ir_tests.py
JASMIN_JAR=lib/jasmin.jar python3 tests/e2e/run_e2e.py

# примеры
python3 -m funnyc.cli run examples/control_flow.fun --entry sum_to 6
python3 -m funnyc.cli compile examples/arrays.fun -o out --entry change
cd out && java -cp ".:funny-runtime.jar" Arrays "[4,5]"
```

## 4. Известные ограничения и баги

| Проблема | Где | Вариант решения |
|---|---|---|
| Constant folding не оборачивает в 32 бита | `funnyc/ir/optimize.py:_evaluate()` | Использовать `wrap32` для арифметики |
| IR-интерпретатор не проверяет индексы массива | `funnyc/ir/interpreter.py` | Добавить проверку `index < 0` и `index >= length` |
| Нет ошибки на литерал > INT_MAX | `funnyc/sema/checker.py:expr_Int` | Уже есть проверка диапазона |
| Парсер не поддерживает кортежное присваивание | `funnyc/parser/parser.py`, `sema/checker.py`, `ir/lower.py` | Расширить грамматику: `pat ("," pat)* "=" expr` |
| Комментарии в `.fun` не поддерживаются | `funnyc/lexer/tokenizer.py` | Добавить `// ...` и `/* ... */` |
| Синтаксис курса (`uses`, `invariant`, `forall`, `and`/`or`/`not`) | — | Требует спецификации языка |
| `requires`/`ensures`/`assume` — парсятся, не исполняются | — | Как и в IR интерпретаторе |

## 5. Бонусы (из списка спецификации)
- ✅ Тип `bool`
- ✅ Массивы произвольной вложенности
- ⚠️ Множественный возврат — в ABI готов, в фронтенде нет
