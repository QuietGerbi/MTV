# T1 — семантика, IR, прототип кодогенерации

## 1. Что реализовано

- **Семантика.** Таблицы символов и области видимости; проверка имён,
  вызовов, типов выражений и условий; диагностики с `line:column`.
- **Запрет записи в параметры.** `p = ...` и `p[i] = ...` дают
  `E_ASSIGN_TO_PARAM`; чтение параметров и их элементов разрешено.
- **Вывод типов.** Локальные без аннотации получают тип из первого
  присваивания; конфликты дают `E_INFER_CONFLICT`.
- **IR.** Трёхадресный код `funny-tac-v1`: арифметика, сравнения,
  присваивания, вызовы, ветвления, циклы, метки, возврат, массивы и
  `assert`.
- **CFG.** Базовые блоки по лидерам, рёбра переходов и fall-through,
  достижимость, DOT-вывод.
- **Оптимизации.** Распространение констант, алгебраические тождества,
  локальный DCE, CSE; анализ живости, граф конфликтов и жадная раскраска.
- **Тесты.** Семантические positive/negative программы, регрессия
  исполнения IR до и после оптимизаций.

## 2. Архитектура

```text
annotated AST
  -> funnyc.ir.lower      (TAC)
  -> funnyc.ir.cfg        (basic blocks, CFG, reachability)
  -> funnyc.ir.optimize   (const, algebraic, dce, cse)
  -> funnyc.ir.registers  (liveness, interference, coloring)
  -> funnyc.codegen       (JVM backend, final stage)
```

## 3. Как собрать и запустить

```bash
python3 -m funnyc.cli sema examples/arrays.fun --format errors
python3 -m funnyc.cli ir examples/f.src --opt=const,algebraic,dce --metrics
python3 -m funnyc.cli ir examples/control_flow.fun --dump-ir --cfg-dot cfg.dot
python3 tests/sema/run_sema_tests.py
python3 tests/ir/run_ir_tests.py
```

## 4. Ограничения

- Прототип кодогенерации под JVM ещё не завершён.
- Маппинг `int[] -> ImmutableIntArray` и многозначный возврат через
  `int[]` описаны в `runtime/`, но пока не используются бэкендом.
- `requires`, `ensures` и `assume` являются спецификациями и не
  исполняются; `assert` сохраняется в IR.
- Нет раннего `return expr;` — возврат выполняется через именованные
  возвращаемые переменные.

## 5. Бонусы

- CSE и жадная раскраска графа конфликтов.
- Интерпретатор IR для регрессионного сравнения до/после оптимизаций.
- Модель Spin (HW5) и логика Хоара (HW6) вынесены в `bonus/`.
