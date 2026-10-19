"""Convenience pipeline and the public contract between HW3 and HW4."""
from .lower import lower_program
from .optimize import optimize_program
from .registers import build_interference, color_graph
from .cfg import build_cfg


def compile_annotated_ast(annotated_ast, optimizations=()):
    """Compile a successful HW3 annotated AST. This function never reparses text."""
    raw = lower_program(annotated_ast)
    return raw, optimize_program(raw, optimizations)


def metrics(program, register_limit=None):
    result = {}
    for function in program.functions:
        temps = set()
        for inst in function.instructions:
            for operand in ([inst.dest] if inst.dest is not None else []) + list(inst.args):
                if operand.kind == "temp":
                    temps.add(operand.value)
            if inst.callee is not None and inst.callee.kind == "temp":
                temps.add(inst.callee.value)
        graph = build_interference(function)
        coloring = color_graph(graph, register_limit)
        cfg = build_cfg(function)
        result[function.name] = {
            # Match the assignment's example metric: count computational/body
            # instructions, excluding labels, branches and function returns.
            "instructions": sum(1 for inst in function.instructions
                                if inst.opcode not in ("label", "cond", "goto", "return")),
            "temporaries": len(temps),
            "basic_blocks": len(cfg.blocks),
            "reachable_blocks": len(cfg.reachable_blocks),
            "interference_nodes": len(graph),
            "colors": coloring["used_colors"],
            "spills": len(coloring["spills"]),
        }
    return result
