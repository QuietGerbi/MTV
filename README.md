# Funny compiler for the JVM

Compiler for the teaching language **Funny** (TV/DSL course). The pipeline is:

```text
Funny source
  -> lexer (regex -> NFA -> DFA -> minimized DFA)
  -> parser (recursive descent, AST, functional array-update desugaring)
  -> semantic analysis (symbols, types, local type inference)
  -> three-address IR (CFG, local optimizations)
  -> JVM bytecode (final stage, in progress)
```

## Repository layout

```text
funnyc/
  lexer/        DFA construction, tokenizer and lexer CLI
  parser/       recursive-descent parser and AST
  sema/         symbols, types, diagnostics, annotated AST
  ir/           TAC lowering, CFG, optimizations, IR interpreter
  codegen/      JVM backend (final stage)
  cli.py        unified command-line interface
tests/
  lexer/        lexer golden cases and regex-equivalence checks
  parser/       positive/negative parser programs
  sema/         semantic-analysis suite
  ir/           IR regression tests
  e2e/          JVM end-to-end tests (final stage)
examples/       Funny programs used by the tests and reports
docs/
  grammar.ebnf
  report-t0.md / report-t1.md / report-final.md
  lab-reports/  reports for the individual course assignments
bonus/
  spin/         HW5: Spin/Promela LTL model checking
  hoare/        HW6: Hoare logic and weakest preconditions
runtime/        ImmutableIntArray and runtime support
lib/            third-party build tools (Jasmin)
```

## Quick start

Python 3.9+ is required for the compiler; no third-party Python packages
are used.

```bash
# everything in the lexer module: build DFA, export tables, run 29 cases
python3 -m funnyc.cli lexer all

# token dump
python3 -m funnyc.cli tokens examples/arrays.fun

# syntax-only AST
python3 -m funnyc.cli ast examples/arrays.fun --format tree

# semantic analysis, annotated AST and diagnostics
python3 -m funnyc.cli sema examples/arrays.fun --format errors
python3 -m funnyc.cli sema tests/sema/positive/arrays.fun --format json

# IR, CFG and optimizations
python3 -m funnyc.cli ir examples/f.src --opt=const,algebraic,dce --metrics
python3 -m funnyc.cli ir examples/control_flow.fun --dump-ir --opt=const,dce
```

`compile` and `run` are part of the final stage and currently print a
"not implemented yet" message.

## Tests

```bash
python3 tests/parser/run_tests.py
python3 tests/parser/run_lexer_regression.py
python3 tests/lexer/regex_equivalence_test.py
python3 tests/sema/run_sema_tests.py
python3 tests/ir/run_ir_tests.py
```

Bonus projects are self-contained:

```bash
cd bonus/hoare && python3 run_checks.py && python3 -m unittest discover -s tests -v
cd bonus/spin  && python3 run.py        # requires Spin in PATH
```

## Status

| Stage | State |
|---|---|
| Lexer | complete |
| Parser, AST, array-update desugaring | complete |
| Semantics, symbol tables, type inference | complete |
| Parameter immutability (`E_ASSIGN_TO_PARAM`) | complete |
| TAC, CFG, const propagation, DCE, CSE, coloring | complete |
| JVM code generation, `compile` / `run` | in progress |
| JVM end-to-end tests and exceptions | in progress |

## Reports

- `docs/report-t0.md` — lexer, parser, AST, local type inference.
- `docs/report-t1.md` — semantics, IR and code-generation prototype.
- `docs/report-final.md` — full backend, CLI, runtime and tests.

The original assignment reports are kept in `docs/lab-reports/` for
reference.
