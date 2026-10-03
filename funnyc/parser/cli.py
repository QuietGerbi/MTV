#!/usr/bin/env python3
"""Parser CLI: Funny source -> AST."""
import argparse
import sys
from pathlib import Path
from funnyc.parser import parse, to_json, LexError, ParseError

def main(argv=None):
    ap = argparse.ArgumentParser(description="Funny recursive-descent parser")
    ap.add_argument("file", nargs="?", help="source file; stdin if omitted")
    ap.add_argument("--format", choices=("json", "tree"), default="json", help="AST output format")
    ap.add_argument("--compact", action="store_true", help="compact JSON")
    ns = ap.parse_args(argv)
    source = Path(ns.file).read_text(encoding="utf-8") if ns.file else sys.stdin.read()
    try:
        ast = parse(source)
    except (ParseError, LexError) as e:
        print(f"Ошибка: {e}", file=sys.stderr)
        return 1
    print(ast.pretty() if ns.format == "tree" else to_json(ast, None if ns.compact else 2))
    return 0
if __name__ == "__main__":
    raise SystemExit(main())
