# Финал — JVM-бэкенд

## 1. Что реализовано
- Все opcode IR `funny-tac-v1` транслируются в Jasmin.
- `int`, `bool`, `int[]`, `bool[]`, вложенные массивы, значения-функции.
- Команды `compile` и `run`, runtime jar, e2e-тесты.
- Частично: многозначный возврат есть в ABI бэкенда, но во фронтенде нет
  кортежного присваивания, поэтому вызвать такую функцию из Funny нельзя.

## 2. Архитектура
`AST -> sema -> IR -> codegen (abi, emit, jasmin) -> Jasmin -> .class`

| Funny | JVM |
|---|---|
| `int` / `bool` | `I` / `Z` |
| `int[]`, `bool[]` | `ImmutableIntArray` |
| `T[][]` | `ImmutableArray` |
| значение-функция | `int` (id) + статический диспетчер |
| 0 / 1 / n результатов | `V` / значение / `int[]` или `Object[]` |

Проверки времени выполнения выполняет JVM: `ArithmeticException`,
`ArrayIndexOutOfBoundsException`. `assert` бросает `AssertionError`.

## 3. Как собрать и запустить
Нужны Python 3.9+, JDK 9+ (class-файлы запускаются на Java 8+), Jasmin
(`lib/jasmin.jar`, `JASMIN_JAR` или команда `jasmin`).

```bash
make test
python3 -m funnyc.cli run examples/control_flow.fun --entry sum_to 6
```

## 4. Ограничения
- Синтаксис парсера отличается от примеров курса (`uses`, `invariant`,
  `forall`, `and`/`or`/`not`, формулы).
- `requires`, `ensures`, `assume` не исполняются.
- Нет создания массивов в языке; массивы передаются аргументами CLI.
- Неинициализированные значения равны 0 или null.

## 5. Бонусы
Из списка спецификации: типы `bool` и массивы разной вложенности.
