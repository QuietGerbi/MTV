#!/usr/bin/env python3
"""IR CLI: annotated AST -> three-address IR -> CFG/optimizations."""
import argparse
import json
import sys
from pathlib import Path

from funnyc.sema import analyze
from funnyc.ir import (LoweringError, build_cfg, build_interference, color_graph,
                       lower_program, metrics, optimize_program, program_cfg_dot)
from funnyc.ir.render import format_program, json_program


def _dump(path, content):
    if path == "-":
        print(content)
        return
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content + ("\n" if not content.endswith("\n") else ""), encoding="utf-8")


def _escape_dot(text):
    return str(text).replace("\\", "\\\\").replace('"', '\\"')


def _interference_dot(functions, reachable_names=None):
    lines = ["graph funny_interference {", "  overlap=false;"]
    for fn in functions:
        graph = build_interference(fn)
        coloring = color_graph(graph)
        lines.append("  subgraph cluster_%s {" % "".join(
            ch if ch.isalnum() else "_" for ch in fn.name))
        lines.append('    label="%s";' % _escape_dot(fn.name))
        for operand in sorted(graph, key=lambda op: (op.kind, str(op.value))):
            label = _escape_dot(_format(operand))
            color = coloring["colors"].get(operand, 0) + 1
            lines.append('    "%s_%s" [label="%s / c%d"];' %
                         (fn.name, _format(operand), label, color))
        seen = set()
        for operand, neighbors in graph.items():
            for neighbor in neighbors:
                edge = frozenset((operand, neighbor))
                if edge in seen:
                    continue
                seen.add(edge)
                lines.append('    "%s_%s" -- "%s_%s";' %
                             (fn.name, _format(operand), fn.name, _format(neighbor)))
        lines.append("  }")
    lines.append("}")
    return "\n".join(lines)


def _format(operand):
    from funnyc.ir.render import format_operand
    return format_operand(operand)


def _metrics_report(before, after):
    lines = ["HW4 metrics (control flow, labels and return excluded from instruction count)"]
    for name in before:
        b, a = before[name], after[name]
        lines.append("%s: instructions %d -> %d; temporaries %d -> %d; "
                     "blocks %d -> %d (%d reachable after); colors %d -> %d; spills %d" %
                     (name, b["instructions"], a["instructions"],
                      b["temporaries"], a["temporaries"], b["basic_blocks"],
                      a["basic_blocks"], a["reachable_blocks"], b["colors"],
                      a["colors"], a["spills"]))
    return "\n".join(lines)


def _print_frontend_errors(result, source, name):
    source_lines = source.splitlines()
    for error in result.errors:
        print("%s:%d:%d: ошибка [%s]: %s" %
              (name, error.line, error.column, error.code, error.message), file=sys.stderr)
        if 1 <= error.line <= len(source_lines):
            line = source_lines[error.line - 1].replace("\t", " ")
            print("    " + line, file=sys.stderr)
            print("    " + " " * max(0, error.column - 1) + "^", file=sys.stderr)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Funny HW4 middle-end")
    parser.add_argument("file", nargs="?", help="Funny source file; stdin when omitted")
    parser.add_argument("--opt", default="", metavar="LIST",
                        help="comma-separated local passes: const,algebraic,dce,cse")
    parser.add_argument("--dump-ir", "--dump-ir-before", nargs="?", const="-", dest="ir_before",
                        metavar="PATH", help="write raw IR text (stdout if PATH omitted)")
    parser.add_argument("--dump-ir-opt", "--dump-ir-after", nargs="?", const="-", dest="ir_after",
                        metavar="PATH", help="write optimized IR text (stdout if PATH omitted)")
    parser.add_argument("--dump-ir-json-before", metavar="PATH")
    parser.add_argument("--dump-ir-json-after", metavar="PATH")
    parser.add_argument("--cfg-dot-before", metavar="PATH",
                        help="write raw IR CFG in Graphviz DOT")
    parser.add_argument("--cfg-dot", metavar="PATH",
                        help="write optimized CFG in Graphviz DOT")
    parser.add_argument("--igraph-dot-before", metavar="PATH",
                        help="write raw IR interference graphs in Graphviz DOT")
    parser.add_argument("--igraph-dot", metavar="PATH",
                        help="write optimized IR interference graphs in Graphviz DOT")
    parser.add_argument("--metrics", action="store_true", help="print before/after metrics")
    parser.add_argument("--report", metavar="PATH", help="write before/after metrics to PATH")
    parser.add_argument("--registers", type=int, metavar="K",
                        help="register limit used to count spills")
    parser.add_argument("--dump-ast", action="store_true", help="also print HW3 annotated AST JSON")
    options = parser.parse_args(argv)

    if options.registers is not None and options.registers < 1:
        parser.error("--registers должен быть положительным")
    try:
        optimizations = [x.strip() for x in options.opt.split(",") if x.strip()]
        unknown = set(optimizations) - {"const", "algebraic", "dce", "cse"}
        if unknown:
            parser.error("неизвестные --opt: %s" % ", ".join(sorted(unknown)))
        source = Path(options.file).read_text(encoding="utf-8") if options.file else sys.stdin.read()
    except OSError as error:
        print("ошибка чтения: %s" % error, file=sys.stderr)
        return 2

    name = options.file or "<stdin>"
    frontend = analyze(source)
    if not frontend.ok or frontend.ast is None:
        _print_frontend_errors(frontend, source, name)
        return 1
    try:
        raw = lower_program(frontend.ast)
        optimized = optimize_program(raw, optimizations)
    except (LoweringError, ValueError) as error:
        print("ошибка HW4: %s" % error, file=sys.stderr)
        return 1

    before_stats = metrics(raw, options.registers)
    after_stats = metrics(optimized, options.registers)
    requested = any((options.ir_before, options.ir_after,
                     options.dump_ir_json_before, options.dump_ir_json_after,
                     options.cfg_dot_before, options.cfg_dot, options.igraph_dot_before,
                     options.igraph_dot, options.metrics, options.report, options.dump_ast))
    if options.ir_before:
        content = format_program(raw)
        if options.ir_before == "-" and options.ir_after == "-":
            content = "=== IR before optimization ===\n" + content
        _dump(options.ir_before, content)
    if options.ir_after:
        content = format_program(optimized)
        if options.ir_after == "-" and options.ir_before == "-":
            content = "=== IR after optimization ===\n" + content
        _dump(options.ir_after, content)
    if options.dump_ir_json_before:
        _dump(options.dump_ir_json_before, json_program(raw))
    if options.dump_ir_json_after:
        _dump(options.dump_ir_json_after, json_program(optimized))
    if options.cfg_dot_before:
        _dump(options.cfg_dot_before, program_cfg_dot(raw.functions, reachable_only=False))
    if options.cfg_dot:
        _dump(options.cfg_dot, program_cfg_dot(optimized.functions, reachable_only=False))
    if options.igraph_dot:
        _dump(options.igraph_dot, _interference_dot(optimized.functions))
    if options.igraph_dot_before:
        _dump(options.igraph_dot_before, _interference_dot(raw.functions))
    report = _metrics_report(before_stats, after_stats)
    if options.metrics:
        print(report)
    if options.report:
        _dump(options.report, report)
    if options.dump_ast:
        print(json.dumps(frontend.to_dict(), ensure_ascii=False, indent=2))
    if not requested:
        print(format_program(optimized))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
