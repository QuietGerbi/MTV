#!/usr/bin/env python3
"""Regression checks for HW4 lowering, CFG, optimizations and register coloring."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from funnyc.sema import analyze
from funnyc.ir import (build_cfg, build_interference, color_graph, execute,
                      lower_program, metrics, optimize_program)


def load_program(relative_path, passes=()):
    source = (ROOT / relative_path).read_text(encoding="utf-8")
    result = analyze(source)
    if not result.ok:
        raise AssertionError("HW3 rejected %s: %r" %
                             (relative_path, [e.to_dict() for e in result.errors]))
    raw = lower_program(result.ast)
    return raw, optimize_program(raw, passes)


class HW4Tests(unittest.TestCase):
    def test_sample_constants_algebraic_and_dce(self):
        raw, optimized = load_program("examples/f.src", ("const", "algebraic", "dce"))
        before, after = raw.functions[0], optimized.functions[0]
        serialized = raw.to_dict()["functions"][0]
        self.assertEqual(serialized["params"][0]["type"], "int")
        self.assertEqual(serialized["instructions"][0]["dest"]["type"], "int")
        before_stats, after_stats = metrics(raw)["f"], metrics(optimized)["f"]
        self.assertEqual(before_stats["instructions"], 7)
        self.assertEqual(after_stats["instructions"], 3)
        self.assertEqual(before_stats["temporaries"], 4)
        self.assertEqual(after_stats["temporaries"], 2)
        self.assertEqual(after_stats["colors"], 2)
        self.assertEqual(execute(raw, "f", [-7]), -7 + 12)
        self.assertEqual(execute(raw, "f", [0]), 12)
        self.assertEqual(execute(raw, "f", [5]), 17)
        for value in (-7, 0, 5):
            self.assertEqual(execute(raw, "f", [value]), execute(optimized, "f", [value]))

    def test_loops_branches_and_calls_keep_behavior(self):
        raw, optimized = load_program("examples/control_flow.fun", ("const", "algebraic", "dce"))
        self.assertEqual(execute(raw, "sum_to", [0]), 0)
        self.assertEqual(execute(raw, "sum_to", [1]), 0)
        self.assertEqual(execute(raw, "sum_to", [6]), 15)
        self.assertEqual(execute(raw, "choose", [4]), 5)
        self.assertEqual(execute(raw, "choose", [-2]), 0)
        for name, args in (("sum_to", [0]), ("sum_to", [1]), ("sum_to", [6]),
                           ("choose", [4]), ("choose", [-2])):
            self.assertEqual(execute(raw, name, args), execute(optimized, name, args))

    def test_short_circuit_skips_rhs(self):
        raw, optimized = load_program("examples/short_circuit.fun", ("const", "algebraic", "dce"))
        for program in (raw, optimized):
            self.assertFalse(execute(program, "short_and"))
            self.assertTrue(execute(program, "short_or"))

    def test_arrays_and_length(self):
        raw, optimized = load_program("examples/arrays.fun", ("const", "algebraic", "dce"))
        for program in (raw, optimized):
            self.assertEqual(execute(program, "first", [[4, 5]]), 4)
            self.assertEqual(execute(program, "size", [[4, 5, 6]]), 3)
            self.assertEqual(execute(program, "change", [[4, 5]]), [9, 5])

    def test_cfg_reachability_and_greedy_coloring(self):
        raw, _ = load_program("examples/control_flow.fun")
        function = next(fn for fn in raw.functions if fn.name == "sum_to")
        cfg = build_cfg(function)
        self.assertGreaterEqual(len(cfg.blocks), 4)
        self.assertEqual(len(cfg.reachable_blocks), len(cfg.blocks))
        graph = build_interference(function)
        coloring = color_graph(graph)
        for node, neighbors in graph.items():
            for neighbor in neighbors:
                self.assertNotEqual(coloring["colors"][node], coloring["colors"][neighbor])

    def test_semantic_errors_stop_ir_generation(self):
        result = analyze("function f(x: int) returns (r: int) { r = true; }")
        self.assertFalse(result.ok)
        with self.assertRaisesRegex(ValueError, "ошибки"):
            lower_program(result.ast)

    def test_cfg_marks_unreachable_branch(self):
        result = analyze("""function f() returns (r: int) {
    if (true) { r = 1; } else { r = 2; }
}
""")
        self.assertTrue(result.ok, [e.to_dict() for e in result.errors])
        raw = lower_program(result.ast)
        optimized = optimize_program(raw, ("const",))
        cfg = build_cfg(optimized.functions[0])
        self.assertLess(len(cfg.reachable_blocks), len(cfg.blocks))

    def test_cse_reduces_duplicate_expression(self):
        source = """function f(x: int, y: int) returns (r: int) {
    var a: int = x + y;
    var b: int = x + y;
    r = a + b;
}
"""
        result = analyze(source)
        self.assertTrue(result.ok, [e.to_dict() for e in result.errors])
        raw = lower_program(result.ast)
        optimized = optimize_program(raw, ("cse",))
        self.assertLess(sum(i.opcode == "binop" for i in optimized.functions[0].instructions),
                        sum(i.opcode == "binop" for i in raw.functions[0].instructions))
        for args in ((1, 2), (-3, 8)):
            self.assertEqual(execute(raw, "f", args), execute(optimized, "f", args))


if __name__ == "__main__":
    unittest.main(verbosity=2)
