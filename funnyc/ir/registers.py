"""Backward liveness and greedy interference-graph coloring."""
from collections import defaultdict
from .cfg import build_cfg


def analyze_liveness(function):
    cfg = build_cfg(function)
    use, define = {}, {}
    for block in cfg.blocks:
        block_use, block_def = set(), set()
        for inst in block.instructions:
            for operand in inst.uses():
                if operand not in block_def:
                    block_use.add(operand)
            block_def.update(inst.defs())
        use[block.index], define[block.index] = block_use, block_def

    live_in = {b.index: set() for b in cfg.blocks}
    live_out = {b.index: set() for b in cfg.blocks}
    changed = True
    while changed:
        changed = False
        for block in reversed(cfg.blocks):
            if not block.reachable:
                continue
            out = set()
            for successor in block.successors:
                if cfg.blocks[successor].reachable:
                    out.update(live_in[successor])
            incoming = use[block.index] | (out - define[block.index])
            if out != live_out[block.index] or incoming != live_in[block.index]:
                live_out[block.index] = out
                live_in[block.index] = incoming
                changed = True
    return cfg, live_in, live_out


def build_interference(function):
    cfg, live_in, live_out = analyze_liveness(function)
    graph = defaultdict(set)
    for operand in function.params:
        graph[operand]
    for operand in function.returns:
        graph[operand]
    for block in cfg.blocks:
        if not block.reachable:
            continue
        live = set(live_out[block.index])
        _clique(graph, live)
        for inst in reversed(block.instructions):
            defs = inst.defs()
            uses = inst.uses()
            for defined in defs:
                graph[defined]
                for value in live:
                    if value != defined:
                        graph[defined].add(value)
                        graph[value].add(defined)
            live.difference_update(defs)
            live.update(uses)
            _clique(graph, live)
    # Parameters are simultaneous incoming values, even if a parameter only
    # appears in a later block and has no defining IR instruction.
    _clique(graph, set(function.params))
    return {node: set(neighbors) for node, neighbors in graph.items()}


def _clique(graph, values):
    values = list(values)
    for i, left in enumerate(values):
        graph[left]
        for right in values[i + 1:]:
            if left != right:
                graph[left].add(right)
                graph[right].add(left)


def color_graph(graph, register_limit=None):
    """Greedy coloring, ordered by descending degree then stable operand name."""
    order = sorted(graph, key=lambda n: (-len(graph[n]), _stable(n)))
    colors = {}
    for node in order:
        unavailable = {colors[neighbor] for neighbor in graph[node] if neighbor in colors}
        color = 0
        while color in unavailable:
            color += 1
        colors[node] = color
    used = (max(colors.values()) + 1) if colors else 0
    spills = []
    if register_limit is not None:
        spills = [node for node, color in colors.items() if color >= register_limit]
    return {"colors": colors, "used_colors": used, "register_limit": register_limit,
            "spills": spills, "order": order}


def _stable(operand):
    return (operand.kind, str(operand.value))
