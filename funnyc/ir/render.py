"""Human-readable and JSON IR renderers."""
import json


def format_operand(operand):
    if operand is None:
        return ""
    if operand.kind == "temp":
        return "t%d" % operand.value
    if operand.kind == "var":
        prefix = operand.name or "v"
        return "%s$%d" % (prefix, operand.value)
    if operand.kind == "function":
        return "@%s$%d" % (operand.name or "fn", operand.value)
    if operand.kind == "const":
        if operand.value is True:
            return "true"
        if operand.value is False:
            return "false"
        return str(operand.value)
    return str(operand.value)


def format_instruction(instruction):
    op = instruction.opcode
    dest = format_operand(instruction.dest)
    args = [format_operand(x) for x in instruction.args]
    if op == "copy":
        return "%s = %s" % (dest, args[0])
    if op == "binop":
        return "%s = %s %s %s" % (dest, args[0], instruction.operator, args[1])
    if op == "unop":
        return "%s = %s%s" % (dest, instruction.operator, args[0])
    if op == "cond":
        if instruction.operator is not None and len(args) == 2:
            return "if %s %s %s goto %s" % (
                args[0], instruction.operator, args[1], instruction.target)
        return "if %s goto %s" % (args[0], instruction.target)
    if op == "goto":
        return "goto %s" % instruction.target
    if op == "label":
        return "%s:" % instruction.target
    if op == "call":
        lhs = (dest + " = ") if instruction.dest is not None else ""
        callee = format_operand(instruction.callee)
        return "%scall %s, %d (%s)" % (lhs, callee, len(args), ", ".join(args))
    if op == "return":
        return "return" + ((" " + ", ".join(args)) if args else "")
    if op == "array_load":
        return "%s = %s[%s]" % (dest, args[0], args[1])
    if op == "array_update":
        return "%s = update %s[%s] with %s" % (dest, args[0], args[1], args[2])
    if op == "assert":
        return "assert %s" % args[0]
    return op + (" " + ", ".join(args) if args else "")


def format_function(function):
    params = ", ".join(format_operand(x) for x in function.params)
    result = ", ".join(format_operand(x) for x in function.returns)
    header = "function %s(%s)" % (function.name, params)
    if result:
        header += " returns (%s)" % result
    lines = [header + " {"]
    lines.extend("  " + format_instruction(inst) for inst in function.instructions)
    lines.append("}")
    return "\n".join(lines)


def format_program(program):
    return "\n\n".join(format_function(fn) for fn in program.functions)


def json_program(program, indent=2):
    return json.dumps(program.to_dict(), ensure_ascii=False, indent=indent)
