"""Basic-block partitioning and control-flow graph construction."""
from dataclasses import dataclass, field
from typing import Dict, List, Set


@dataclass
class BasicBlock:
    index: int
    instructions: list
    successors: Set[int] = field(default_factory=set)
    predecessors: Set[int] = field(default_factory=set)
    reachable: bool = False

    @property
    def name(self):
        return "B%d" % (self.index + 1)


@dataclass
class ControlFlowGraph:
    function: str
    blocks: List[BasicBlock]
    label_to_block: Dict[str, int]

    @property
    def reachable_blocks(self):
        return [block for block in self.blocks if block.reachable]

    def to_dot(self, reachable_only=False, prefix=""):
        blocks = [b for b in self.blocks if b.reachable or not reachable_only]
        included = {b.index for b in blocks}
        lines = ["digraph cfg_%s {" % _dot_id(self.function), "  rankdir=TB;"]
        for block in blocks:
            body = "\\l".join(_dot_escape(instruction_text(i)) for i in block.instructions)
            suffix = "\\l[unreachable]" if not block.reachable else ""
            lines.append('  %s [shape=box,label="%s\\l%s%s"];' %
                         (prefix + block.name, _dot_escape(block.name), body, suffix))
        for block in blocks:
            for successor in sorted(block.successors):
                if successor in included:
                    lines.append("  %s -> %sB%d;" % (prefix + block.name, prefix, successor + 1))
        lines.append("}")
        return "\n".join(lines)


def instruction_text(instruction):
    from .render import format_instruction
    return format_instruction(instruction)


def _dot_id(text):
    return "".join(ch if ch.isalnum() else "_" for ch in text)


def _dot_escape(text):
    return str(text).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def build_cfg(function_ir):
    instructions = function_ir.instructions
    if not instructions:
        return ControlFlowGraph(function_ir.name, [], {})
    labels = {}
    for i, instruction in enumerate(instructions):
        if instruction.opcode == "label":
            if instruction.target in labels:
                raise ValueError("повторная метка %s в функции %s" %
                                 (instruction.target, function_ir.name))
            labels[instruction.target] = i

    leaders = {0}
    for i, instruction in enumerate(instructions):
        if instruction.opcode == "label":
            leaders.add(i)
        if instruction.opcode in ("goto", "cond", "return") and i + 1 < len(instructions):
            leaders.add(i + 1)
    ordered = sorted(leaders)
    blocks = []
    instruction_to_block = {}
    for block_id, start in enumerate(ordered):
        end = ordered[block_id + 1] if block_id + 1 < len(ordered) else len(instructions)
        block = BasicBlock(block_id, instructions[start:end])
        blocks.append(block)
        for i in range(start, end):
            instruction_to_block[i] = block_id

    label_to_block = {name: instruction_to_block[index] for name, index in labels.items()}
    for index, block in enumerate(blocks):
        if not block.instructions:
            continue
        last = block.instructions[-1]
        next_block = index + 1 if index + 1 < len(blocks) else None
        if last.opcode == "goto":
            _add_target(block, last.target, label_to_block, function_ir.name)
        elif last.opcode == "cond":
            _add_target(block, last.target, label_to_block, function_ir.name)
            if next_block is not None:
                block.successors.add(next_block)
        elif last.opcode == "return":
            pass
        elif next_block is not None:
            block.successors.add(next_block)
    for block in blocks:
        for successor in block.successors:
            blocks[successor].predecessors.add(block.index)

    pending = [0]
    while pending:
        index = pending.pop()
        block = blocks[index]
        if block.reachable:
            continue
        block.reachable = True
        pending.extend(sorted(block.successors, reverse=True))
    return ControlFlowGraph(function_ir.name, blocks, label_to_block)


def _add_target(block, target, labels, function):
    if target not in labels:
        raise ValueError("переход на неизвестную метку %r в функции %s" % (target, function))
    block.successors.add(labels[target])


def program_cfg_dot(functions, reachable_only=False):
    graphs = [build_cfg(fn) for fn in functions]
    if len(graphs) == 1:
        return graphs[0].to_dot(reachable_only)
    lines = ["digraph funny_cfg {", "  compound=true;"]
    for graph in graphs:
        lines.append("  subgraph cluster_%s {" % _dot_id(graph.function))
        lines.append('    label="%s";' % _dot_escape(graph.function))
        dot = graph.to_dot(reachable_only, prefix=_dot_id(graph.function) + "_").splitlines()[2:-1]
        lines.extend("  " + line for line in dot)
        lines.append("  }")
    lines.append("}")
    return "\n".join(lines)
