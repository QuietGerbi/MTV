#!/usr/bin/env python3
"""Semantic-analysis CLI (symbol tables, type checking, annotated AST).

    python3 -m funnyc.cli sema FILE                  # annotated AST JSON, errors on stderr
    python3 -m funnyc.cli sema FILE --format tree    # annotated AST as a typed tree
    python3 -m funnyc.cli sema FILE --format errors  # only diagnostics
    python3 -m funnyc.cli sema FILE --parse-only     # lexer + parser, no semantic checks
    cat FILE | python3 -m funnyc.cli sema            # stdin

Exit code: 0 -- no errors, 1 -- lexical/syntax/semantic errors.
"""
import argparse
import json
import sys
from pathlib import Path

from funnyc.sema import analyze, pretty
from funnyc.parser import parse, to_json, LexError, ParseError


def print_diagnostics(errors, source, name, out=sys.stderr):
    lines = source.split("\n")
    for e in errors:
        print(f"{name}:{e.line}:{e.column}: ошибка [{e.code}]: {e.message}", file=out)
        if 1 <= e.line <= len(lines):
            text = lines[e.line - 1].replace("\t", " ")
            print("    " + text, file=out)
            print("    " + " " * (e.column - 1) + "^", file=out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Funny semantic analysis and type checking")
    ap.add_argument("file", nargs="?", help="source file; stdin if omitted")
    ap.add_argument("--format", choices=("json", "tree", "errors"), default="json",
                    help="what to print to stdout (default: json)")
    ap.add_argument("--compact", action="store_true", help="compact JSON")
    ap.add_argument("--parse-only", action="store_true", help="parse only, no semantic checks")
    ns = ap.parse_args(argv)

    source = Path(ns.file).read_text(encoding="utf-8") if ns.file else sys.stdin.read()
    name = ns.file or "<stdin>"

    if ns.parse_only:
        try:
            ast = parse(source)
        except (ParseError, LexError) as e:
            print(f"Ошибка: {e}", file=sys.stderr)
            return 1
        print(ast.pretty() if ns.format == "tree" else to_json(ast, None if ns.compact else 2))
        return 0

    res = analyze(source)
    print_diagnostics(res.errors, source, name)
    if ns.format == "json":
        print(json.dumps(res.to_dict(), ensure_ascii=False, indent=None if ns.compact else 2))
    elif ns.format == "tree" and res.ast is not None:
        print(pretty(res.ast))
    return 0 if res.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
