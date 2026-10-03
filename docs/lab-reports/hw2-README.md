# HW2 — Funny parser (LL(1) recursive descent)

Python 3.7+, standard library only.

## Run

```bash
python3 main.py tests/positive/basic.fun
python3 main.py tests/positive/basic.fun --format tree
cat tests/positive/basic.fun | python3 main.py
python3 tests/run_tests.py
python3 tests/run_lexer_regression.py
python3 tests/regex_equivalence_test.py
```

Exit code is `0` on success and `1` for lexical/syntax errors. Diagnostics use `line:column`.

## Parser and AST

The parser uses recursive descent for declarations, statements, and each expression-precedence level. AST is JSON by default. Every node has a `kind`; child nodes and arrays are nested objects/lists. The public API is `from funny_parser import parse, parse_tokens, to_json`.

For integration with the existing P02 lexer, adapt its output to `funny_parser.lexer.Token`-compatible objects (`kind`, `value`, `line`, `column`, and an EOF token), then call `parse_tokens(tokens)`. The original HW1 package is included under `funny_lexer/`. The parser adapter in `funny_parser/lexer.py` builds the minimized DFA using `build_lexer_automaton()` and tokenizes through the original `funny_lexer.tokenizer.tokenize()`. It converts source offsets to line/column positions and raises a positioned lexical error on the first invalid character. The HW1 token specification already contains `:`, `!`, `&&`, `||`, and `==>`; HW2 contract/boolean keywords and `%` were added to the token specification because the parser grammar uses them.

## Supported subset

- `function name(params) [returns (params)]`
- zero or more `requires expr;` / `ensures expr;` clauses before body (semicolon optional)
- blocks, `x = expr;`, `a[i] = expr;`, `if (expr) { ... } [else { ... }]`, `while (expr) { ... }`, `assert expr;`, `assume expr;`
- integer/boolean literals, identifiers, calls, indexing, unary `! - +`, arithmetic, comparisons, `&&`, `||`, and implication `==>`.

Indexed assignment is lowered during parsing to functional updates in the AST: `a[i] = v` becomes `Assign(target=Name("a"), value=ArrayUpdate(array=Name("a"), index=i, value=v))`. Nested updates rebuild each enclosing array from the inside out. This keeps the AST aligned with the functional-copy semantics described in the assignment.

## Precedence and associativity

From low to high: `==>` (right-associative), `||`, `&&`, comparisons (`== != < <= > >=`), `+ -`, `* / %`, unary (`! - +`), postfix indexing/calls. All operators except implication are left-associative. Comparisons are parsed left-associatively; semantic validation can reject chained comparisons if the language specification requires that.

## Error recovery

This version reports the first lexical or syntax error and exits; it does not attempt multi-error panic-mode recovery. The parse loop and block loop check progress, so malformed input cannot silently spin forever. Error messages include the current token's line and column.

## Documented deviations / assumptions

The assignment references `docs/funny.ru.md` and P03/P04 materials, but those documents were not among the uploaded files, so the grammar here is an explicit runnable subset based on the HW2 brief rather than a claim of exact equivalence to those sources. In particular:
1. function declarations use the `function` keyword;
2. function parameters and return parameters allow optional `: type`;
3. `requires`/`ensures` clauses appear before the body; each accepts an optional semicolon;
4. `if`/`while` require parenthesized conditions and braced bodies; `else` is a braced block;
5. array update uses an explicit `ArrayUpdate` AST node to represent functional copying;
6. no declarations, strings, `for`, `break`, or multi-error recovery are included.
Update `grammar.ebnf` if the course grammar specifies different spellings or productions.

## Files

- `funny_parser/lexer.py` — position-aware adapter to the real HW1 DFA lexer
- `funny_lexer/` — integrated HW1 lexer modules and original regression cases (with the HW2 token additions)
- `funny_parser/parser.py` — AST and recursive-descent parser with explicit precedence levels
- `grammar.ebnf` — final grammar for this subset
- `tests/positive`, `tests/negative` — parser acceptance/rejection programs
- `tests/run_lexer_regression.py` — original HW1 token tests against both DFA variants
- `tests/regex_equivalence_test.py` — preserved HW1 regular-expression equivalence test
