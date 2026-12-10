"""Three-address IR data model used by HW4 and by a future JVM backend."""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass(frozen=True)
class Operand:
    """An IR value: temporary, source variable, literal, or function reference."""
    kind: str
    value: Any
    name: Optional[str] = None
    type_name: Optional[str] = None

    def key(self):
        return (self.kind, type(self.value).__name__, self.value, self.name, self.type_name)


@dataclass
class Instruction:
    """One IR instruction. Only the fields used by `opcode` are populated."""
    opcode: str
    dest: Optional[Operand] = None
    args: Tuple[Operand, ...] = ()
    operator: Optional[str] = None
    target: Optional[str] = None
    callee: Optional[Operand] = None
    line: int = 0
    column: int = 0

    def uses(self):
        out = list(self.args)
        if self.callee is not None:
            out.insert(0, self.callee)
        return [x for x in out if x.kind in ("temp", "var")]

    def defs(self):
        return [self.dest] if self.dest is not None and self.dest.kind in ("temp", "var") else []

    def has_side_effect(self):
        # Calls and checks are observable. Array accesses/updates and integer
        # division can trap, even when their result is unused.
        return self.opcode in ("call", "assert", "array_load", "array_update", "jarray_load") or (
            self.opcode == "binop" and self.operator in ("/", "%"))

    def to_dict(self):
        def cv(op):
            if op is None:
                return None
            return operand_to_dict(op)
        return {
            "opcode": self.opcode,
            "dest": cv(self.dest),
            "args": [cv(x) for x in self.args],
            "operator": self.operator,
            "target": self.target,
            "callee": cv(self.callee),
            "line": self.line,
            "column": self.column,
        }


@dataclass
class FunctionIR:
    name: str
    symbol: int
    params: List[Operand]
    returns: List[Operand]
    instructions: List[Instruction]
    symbol_kinds: Dict[int, str] = field(default_factory=dict)
    symbol_names: Dict[int, str] = field(default_factory=dict)
    symbol_types: Dict[int, str] = field(default_factory=dict)

    def to_dict(self):
        return {
            "name": self.name,
            "symbol": self.symbol,
            "params": [operand_to_dict(x) for x in self.params],
            "returns": [operand_to_dict(x) for x in self.returns],
            "instructions": [x.to_dict() for x in self.instructions],
            "symbols": [
                {"id": i, "name": self.symbol_names.get(i, "?"), "kind": kind,
                 "operand": "%s$%d" % (self.symbol_names.get(i, "v"), i),
                 "type": self.symbol_types.get(i)}
                for i, kind in sorted(self.symbol_kinds.items())
            ],
        }


@dataclass
class IRProgram:
    functions: List[FunctionIR]

    def to_dict(self):
        return {"format": "funny-tac-v1", "functions": [f.to_dict() for f in self.functions]}


def operand_to_dict(op):
    data = {"kind": op.kind, "value": op.value}
    if op.name:
        data["name"] = op.name
    if op.type_name:
        data["type"] = op.type_name
    return data
