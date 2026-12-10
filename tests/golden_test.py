#!/usr/bin/env python3
"""Test token/AST output against golden files for T0."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from funnyc.lexer.tokenizer import tokenize
from funnyc.lexer.build import build_lexer_automaton
from funnyc.parser import parse
from funnyc.sema import analyze

GOLDEN_DIR = Path(__file__).parent / "golden"

EXAMPLE_MAP = {
    "arrays": "examples/arrays.fun",
    "control_flow": "examples/control_flow.fun",
    "f": "examples/f.src",
    "short_circuit": "examples/short_circuit.fun",
}

def load_golden(name, suffix):
    path = GOLDEN_DIR / f"{name}{suffix}"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return None

def test_golden():
    dfa = build_lexer_automaton().min_dfa
    failed = 0
    
    for name, ex_path in EXAMPLE_MAP.items():
        text = Path(ex_path).read_text(encoding="utf-8")
        
        # Test tokens
        tokens, _ = tokenize(dfa, text)
        got_tokens = [{"type": t.type, "lexeme": t.lexeme, "line": t.line, "column": t.column} for t in tokens]
        exp_tokens = load_golden(name, ".tokens.json")
        if got_tokens != exp_tokens:
            print(f"FAIL {name}: tokens mismatch")
            print(f"  got:  {json.dumps(got_tokens, ensure_ascii=False)[:200]}")
            print(f"  exp:  {json.dumps(exp_tokens, ensure_ascii=False)[:200]}")
            failed += 1
        
        # Test AST
        try:
            ast = parse(text)
            got_ast = ast.to_dict()
            exp_ast = load_golden(name, ".ast.json")
            if exp_ast and got_ast != exp_ast:
                print(f"FAIL {name}: AST mismatch")
                failed += 1
        except Exception as e:
            print(f"FAIL {name}: parse error: {e}")
            failed += 1
        
        # Test sema
        result = analyze(text)
        if result.ok:
            got_sema = result.ast.to_dict()
            exp_sema = load_golden(name, ".sema.json")
            if exp_sema and got_sema != exp_sema:
                print(f"FAIL {name}: sema mismatch")
                failed += 1
    
    if failed == 0:
        print("All golden tests passed!")
    else:
        print(f"{failed} golden test(s) failed")
        sys.exit(1)

if __name__ == "__main__":
    test_golden()
