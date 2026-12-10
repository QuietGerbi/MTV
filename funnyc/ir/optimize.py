"""Independent, basic-block-local IR optimizations."""
from copy import deepcopy
from .cfg import build_cfg
from .model import Instruction, Operand
from .registers import analyze_liveness

OPTIMIZATIONS = ("const", "algebraic", "dce", "cse")
_COMMUTATIVE = {"+", "*", "==", "!=", "&&", "||"}


def wrap32(value):
    """Свернуть целое в диапазон int32 (как на JVM: переполнение по модулю 2**32)."""
    value &= 0xFFFFFFFF
    return value - 0x100000000 if value >= 0x80000000 else value


def optimize_program(program, enabled=()):
    unknown = set(enabled) - set(OPTIMIZATIONS)
    if unknown:
        raise ValueError("неизвестные оптимизации: %s" % ", ".join(sorted(unknown)))
    result = deepcopy(program)
    for function in result.functions:
        optimize_function(function, enabled)
    return result


def optimize_function(function, enabled):
    enabled = set(enabled)
    if not enabled:
        return function
    cfg = build_cfg(function)
    _, _, live_out = analyze_liveness(function)
    new_instructions = []
    # Every pass receives a single basic block. No fact or expression survives
    # a label, branch, call, or fall-through edge.
    for block in cfg.blocks:
        instructions = list(block.instructions)
        if "const" in enabled:
            instructions = _constant_propagation(instructions)
        if "algebraic" in enabled:
            instructions = [_algebraic(inst) for inst in instructions]
        if "cse" in enabled:
            instructions = _cse(instructions)
        if "dce" in enabled:
            instructions = _dce(instructions, function.symbol_kinds, live_out.get(block.index, set()))
        new_instructions.extend(instructions)
    function.instructions = new_instructions
    return function


def _constant_propagation(instructions):
    constants = {}
    out = []
    for original in instructions:
        inst = _rewrite_uses(original, constants)
        if inst.opcode == "cond":
            condition, known = _constant_condition(inst)
            if known and condition:
                out.append(Instruction("goto", target=inst.target, line=inst.line, column=inst.column))
                continue
            if known:
                continue

        if inst.opcode == "call":
            # Calls may change memory visible through array parameters.
            constants.clear()

        if inst.dest is not None:
            constants.pop(inst.dest, None)

        replacement = None
        if inst.opcode == "binop" and all(x.kind == "const" for x in inst.args):
            value, known = _evaluate(inst.operator, inst.args[0].value, inst.args[1].value)
            if known:
                replacement = Operand("const", value, type_name=inst.dest.type_name)
        elif inst.opcode == "unop" and inst.args[0].kind == "const":
            value, known = _evaluate_unary(inst.operator, inst.args[0].value)
            if known:
                replacement = Operand("const", value, type_name=inst.dest.type_name)
        elif inst.opcode == "copy" and inst.args[0].kind == "const":
            replacement = Operand("const", inst.args[0].value, type_name=inst.dest.type_name)

        if replacement is not None and inst.dest is not None:
            constants[inst.dest] = replacement
            out.append(Instruction("copy", inst.dest, (replacement,), line=inst.line,
                                   column=inst.column))
        else:
            out.append(inst)
    return out


def _rewrite_uses(inst, constants):
    args = tuple(_resolve(arg, constants) for arg in inst.args)
    callee = _resolve(inst.callee, constants) if inst.callee is not None else None
    return Instruction(inst.opcode, inst.dest, args, inst.operator, inst.target,
                       callee, inst.line, inst.column)


def _resolve(operand, constants):
    seen = set()
    while operand in constants and operand not in seen:
        seen.add(operand)
        operand = constants[operand]
    return operand


def _constant_condition(inst):
    if inst.operator is not None and len(inst.args) == 2 and all(
            arg.kind == "const" for arg in inst.args):
        value, known = _evaluate(inst.operator, inst.args[0].value, inst.args[1].value)
        return bool(value), known
    if inst.operator is None and len(inst.args) == 1 and inst.args[0].kind == "const":
        return bool(inst.args[0].value), True
    return False, False


def _evaluate(operator, left, right):
    try:
        # Арифметика int32: переполнение сворачивается по модулю 2**32 (как на JVM).
        if operator == "+": return wrap32(left + right), True
        if operator == "-": return wrap32(left - right), True
        if operator == "*": return wrap32(left * right), True
        if operator == "/": return wrap32(_trunc_div(left, right)), right != 0
        if operator == "%":
            if right == 0: return None, False
            return wrap32(left - _trunc_div(left, right) * right), True
        if operator == "==": return left == right, True
        if operator == "!=": return left != right, True
        if operator == "<": return left < right, True
        if operator == "<=": return left <= right, True
        if operator == ">": return left > right, True
        if operator == ">=": return left >= right, True
        if operator == "&&": return bool(left) and bool(right), True
        if operator == "||": return bool(left) or bool(right), True
        if operator == "==>": return (not bool(left)) or bool(right), True
    except (ArithmeticError, TypeError):
        return None, False
    return None, False


def _trunc_div(left, right):
    quotient = abs(left) // abs(right)
    return -quotient if (left < 0) != (right < 0) else quotient


def _evaluate_unary(operator, value):
    if operator == "-": return wrap32(-value), True
    if operator == "+": return wrap32(+value), True
    if operator == "!": return not bool(value), True
    return None, False


def _algebraic(inst):
    if inst.opcode != "binop" or len(inst.args) != 2:
        return inst
    left, right = inst.args
    op = inst.operator
    zero, one = Operand("const", 0, type_name="int"), Operand("const", 1, type_name="int")
    if op == "+" and right == zero:
        return Instruction("copy", inst.dest, (left,), line=inst.line, column=inst.column)
    if op == "+" and left == zero:
        return Instruction("copy", inst.dest, (right,), line=inst.line, column=inst.column)
    if op == "-" and right == zero:
        return Instruction("copy", inst.dest, (left,), line=inst.line, column=inst.column)
    if op == "*" and right == one:
        return Instruction("copy", inst.dest, (left,), line=inst.line, column=inst.column)
    if op == "*" and left == one:
        return Instruction("copy", inst.dest, (right,), line=inst.line, column=inst.column)
    if op == "*" and (right == zero or left == zero):
        return Instruction("copy", inst.dest,
                           (Operand("const", 0, type_name=inst.dest.type_name),),
                           line=inst.line, column=inst.column)
    if op == "/" and right == one:
        return Instruction("copy", inst.dest, (left,), line=inst.line, column=inst.column)
    if op == "%" and right == one:
        return Instruction("copy", inst.dest,
                           (Operand("const", 0, type_name=inst.dest.type_name),),
                           line=inst.line, column=inst.column)
    return inst


def _cse(instructions):
    expressions = {}
    out = []
    for inst in instructions:
        if inst.opcode == "call":
            expressions.clear()
            out.append(inst)
            continue
        if inst.opcode in ("binop", "unop"):
            args = tuple(inst.args)
            if inst.opcode == "binop" and inst.operator in _COMMUTATIVE:
                args = tuple(sorted(args, key=lambda x: (x.kind, str(x.value))))
            key = (inst.opcode, inst.operator, tuple(arg.key() for arg in args))
            previous = expressions.get(key)
            if previous is not None:
                out.append(Instruction("copy", inst.dest, (previous,), line=inst.line,
                                       column=inst.column))
            else:
                expressions[key] = inst.dest
                out.append(inst)
        else:
            out.append(inst)
        if inst.dest is not None:
            _invalidate(expressions, inst.dest)
            if inst.opcode in ("binop", "unop") and inst.dest not in inst.args:
                args = tuple(inst.args)
                if inst.opcode == "binop" and inst.operator in _COMMUTATIVE:
                    args = tuple(sorted(args, key=lambda x: (x.kind, str(x.value))))
                key = (inst.opcode, inst.operator, tuple(arg.key() for arg in args))
                expressions[key] = inst.dest
        if inst.opcode in ("array_update",):
            # An update produces a new array value, but avoid stale expressions
            # if a future backend uses mutable arrays.
            _invalidate_many(expressions, inst.args)
    return out


def _invalidate(expressions, defined):
    key = defined.key()
    for expr, value in list(expressions.items()):
        if value == defined or any(arg == key for arg in expr[2]):
            expressions.pop(expr, None)


def _invalidate_many(expressions, operands):
    keys = {operand.key() for operand in operands}
    for expr, value in list(expressions.items()):
        if value.key() in keys or any(arg in keys for arg in expr[2]):
            expressions.pop(expr, None)


def _dce(instructions, symbol_kinds, live_out=()):
    # Keep values needed by successor blocks. The deletion decision itself is
    # local to this block; live-out facts only protect cross-block uses.
    live = set(live_out)
    kept = []
    for inst in reversed(instructions):
        defs = inst.defs()
        removable = False
        if len(defs) == 1 and not inst.has_side_effect():
            dest = defs[0]
            removable = dest.kind == "temp" or (
                dest.kind == "var" and symbol_kinds.get(dest.value) == "local")
            removable = removable and dest not in live
        if removable:
            continue
        live.difference_update(defs)
        live.update(inst.uses())
        kept.append(inst)
    kept.reverse()
    return kept
