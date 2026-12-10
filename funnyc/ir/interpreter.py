"""Small IR interpreter used by the HW4 equivalence regression runner."""
from .model import Operand


class IRRuntimeError(RuntimeError):
    pass


class FunctionRef:
    def __init__(self, name, symbol):
        self.name, self.symbol = name, symbol


def wrap32(value):
    """Свернуть целое в диапазон int32 (как на JVM: переполнение по модулю 2**32)."""
    value &= 0xFFFFFFFF
    return value - 0x100000000 if value >= 0x80000000 else value


def check_array_bounds(array, index):
    """Проверить границы массива: отрицательный индекс или выход за пределы."""
    if index < 0:
        raise IRRuntimeError("индекс массива отрицательный: %d" % index)
    if index >= len(array):
        raise IRRuntimeError("индекс %d за пределами массива длины %d" % (index, len(array)))


def execute(program, entry, arguments=(), max_steps=1000000):
    """Run an IR function with Python values and return its declared result(s)."""
    functions = {function.name: function for function in program.functions}
    if entry not in functions:
        raise IRRuntimeError("неизвестная функция %s" % entry)
    return _call(functions, functions[entry], list(arguments), [0], max_steps)


def _call(functions, function, arguments, steps, max_steps):
    if len(arguments) != len(function.params):
        raise IRRuntimeError("%s: ожидалось %d аргументов, получено %d" %
                             (function.name, len(function.params), len(arguments)))
    env = {}
    for operand, value in zip(function.params, arguments):
        env[operand] = value
    label_pc = {inst.target: i for i, inst in enumerate(function.instructions)
                if inst.opcode == "label"}
    pc = 0
    while pc < len(function.instructions):
        steps[0] += 1
        if steps[0] > max_steps:
            raise IRRuntimeError("превышен лимит шагов исполнения IR")
        inst = function.instructions[pc]
        op = inst.opcode
        if op == "label":
            pc += 1
            continue
        if op == "goto":
            pc = label_pc[inst.target]
            continue
        if op == "cond":
            if inst.operator is not None and len(inst.args) == 2:
                condition = _binary(inst.operator, _get(inst.args[0], env),
                                    _get(inst.args[1], env))
            else:
                condition = _get(inst.args[0], env)
            if bool(condition):
                pc = label_pc[inst.target]
                continue
        elif op == "copy":
            env[inst.dest] = _get(inst.args[0], env)
        elif op == "binop":
            env[inst.dest] = _binary(inst.operator, _get(inst.args[0], env),
                                     _get(inst.args[1], env))
        elif op == "unop":
            value = _get(inst.args[0], env)
            if inst.operator == "-": value = wrap32(-value)
            elif inst.operator == "+": value = wrap32(+value)
            elif inst.operator == "!": value = not bool(value)
            else: raise IRRuntimeError("неизвестный унарный оператор %s" % inst.operator)
            env[inst.dest] = value
        elif op == "call":
            callee = _get(inst.callee, env)
            values = [_get(arg, env) for arg in inst.args]
            if isinstance(callee, FunctionRef) and callee.name == "length":
                value = len(values[0])
            elif isinstance(callee, FunctionRef) and callee.name in functions:
                value = _call(functions, functions[callee.name], values, steps, max_steps)
            else:
                raise IRRuntimeError("нельзя вызвать %r" % (callee,))
            if inst.dest is not None:
                env[inst.dest] = value
        elif op == "array_load":
            array = _get(inst.args[0], env)
            index = _get(inst.args[1], env)
            check_array_bounds(array, index)
            env[inst.dest] = array[index]
        elif op == "array_update":
            array = list(_get(inst.args[0], env))
            index = _get(inst.args[1], env)
            check_array_bounds(array, index)
            array[index] = _get(inst.args[2], env)
            env[inst.dest] = array
        elif op == "assert":
            if not bool(_get(inst.args[0], env)):
                raise AssertionError("Funny assert failed at %d:%d" % (inst.line, inst.column))
        elif op == "return":
            values = tuple(_get(arg, env) for arg in inst.args)
            if not values: return None
            if len(values) == 1: return values[0]
            return values
        else:
            raise IRRuntimeError("неизвестная инструкция IR %s" % op)
        pc += 1
    return None


def _get(operand, env):
    if operand.kind == "const":
        return operand.value
    if operand.kind == "function":
        return FunctionRef(operand.name, operand.value)
    if operand not in env:
        raise IRRuntimeError("чтение неинициализированного значения %s" % operand)
    return env[operand]


def _trunc_div(left, right):
    quotient = abs(left) // abs(right)
    return -quotient if (left < 0) != (right < 0) else quotient


def _binary(op, left, right):
    if op == "+": return wrap32(left + right)
    if op == "-": return wrap32(left - right)
    if op == "*": return wrap32(left * right)
    if op == "/": return wrap32(_trunc_div(left, right))
    if op == "%": return wrap32(left - _trunc_div(left, right) * right)
    if op == "==": return left == right
    if op == "!=": return left != right
    if op == "<": return left < right
    if op == "<=": return left <= right
    if op == ">": return left > right
    if op == ">=": return left >= right
    if op == "&&": return bool(left) and bool(right)
    if op == "||": return bool(left) or bool(right)
    if op == "==>": return not bool(left) or bool(right)
    raise IRRuntimeError("неизвестный бинарный оператор %s" % op)
