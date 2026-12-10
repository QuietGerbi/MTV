#!/usr/bin/env python3
"""Generate golden token/AST dumps for T0 examples."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from funnyc.lexer.tokenizer import tokenize
from funnyc.lexer.build import build_lexer_automaton
from funnyc.parser import parse
from funnyc.sema import analyze

EXAMPLES = [
    "examples/arrays.fun",
    "examples/control_flow.fun",
    "examples/f.src",
    "examples/short_circuit.fun",
]

OUT_DIR = Path(__file__).parent / "golden"
OUT_DIR.mkdir(exist_ok=True)

dfa = build_lexer_automaton().min_dfa

for ex in EXAMPLES:
    path = Path(ex)
    text = path.read_text(encoding="utf-8")
    name = path.stem
    
    # Tokens
    tokens, errors = tokenize(dfa, text)
    token_data = [{"type": t.type, "lexeme": t.lexeme, "line": t.line, "column": t.column} for t in tokens]
    (OUT_DIR / f"{name}.tokens.json").write_text(json.dumps(token_data, ensure_ascii=False, indent=2))
    
    # AST
    try:
        ast = parse(text)
        (OUT_DIR / f"{name}.ast.json").write_text(json.dumps(ast.to_dict(), ensure_ascii=False, indent=2))
    except Exception as e:
        print(f"Parse error in {ex}: {e}")
    
    # Semantic analysis (annotated AST)
    result = analyze(text)
    if result.ok:
        (OUT_DIR / f"{name}.sema.json").write_text(json.dumps(result.ast.to_dict(), ensure_ascii=False, indent=2))

print(f"Golden files written to {OUT_DIR}")
