"""Lower the semantic AST from HW3 to flat three-address code."""
from .model import FunctionIR, Instruction, IRProgram, Operand
from funnyc.sema.typesys import show


class LoweringError(ValueError):
    pass


class FunctionLowerer:
    def __init__(self, owner, function):
        self.owner = owner
        self.function = function
        self.instructions = []
        self.temp_index = 0

    def temp(self, node=None):
        self.temp_index += 1
        typ = show(node.ann["type"]) if node is not None and "type" in node.ann else None
        return Operand("temp", self.temp_index, type_name=typ)

    def var(self, node):
        sid = node.ann.get("symbol")
        if sid is None:
            raise LoweringError("узел %s без symbol из HW3 (%d:%d)" %
                                (node.kind, node.line, node.column))
        return self.owner.variable(sid)

    def emit(self, opcode, dest=None, args=(), operator=None, target=None, callee=None, node=None):
        self.instructions.append(Instruction(
            opcode, dest, tuple(args), operator, target, callee,
            getattr(node, "line", 0), getattr(node, "column", 0)))

    def label(self):
        return self.owner.label()

    def lower(self):
        f = self.function.fields
        params = [self.var(p) for p in f["params"]]
        returns = [self.var(p) for p in f["returns"]]
        self.statement(f["body"])
        # HW3 models return values as named variables. Their values are returned
        # once execution reaches the end of the function body.
        self.emit("return", args=returns, node=self.function)
        sid = self.function.ann.get("symbol")
        if sid is None:
            raise LoweringError("функция %s не имеет symbol из HW3" % f["name"])
        kinds, names, types = {}, {}, {}
        for entry in self.function.ann.get("symbols", []):
            get = entry.get if isinstance(entry, dict) else lambda key, default=None: getattr(entry, key, default)
            symbol_id, symbol_name, symbol_kind, symbol_type = (
                get("id"), get("name"), get("kind"), get("type"))
            if symbol_id is not None:
                kinds[symbol_id] = symbol_kind
                names[symbol_id] = symbol_name
                types[symbol_id] = symbol_type if isinstance(symbol_type, str) else show(symbol_type)
        return FunctionIR(f["name"], sid, params, returns, self.instructions,
                          kinds, names, types)

    def statement(self, node):
        kind, f = node.kind, node.fields
        if kind == "Block":
            for stmt in f["statements"]:
                self.statement(stmt)
        elif kind == "VarDecl":
            if f["init"] is not None:
                value = self.expression(f["init"])
                self.emit("copy", self.var(node), (value,), node=node)
        elif kind == "Assign":
            target = self.var(f["target"])
            value = self.expression(f["value"])
            self.emit("copy", target, (value,), node=node)
        elif kind == "TupleAssign":
            targets = [self.var(t) for t in f["targets"]]
            value = self.expression(f["value"])
            # value is a raw JVM int[] or Object[]; extract each element using jarray_load
            for i, target in enumerate(targets):
                index = Operand("const", i, type_name="int")
                self.emit("jarray_load", target, (value, index), node=node)
        elif kind == "If":
            then_label, else_label = self.label(), self.label()
            done = self.label() if f["else"] is not None else else_label
            self.branch_condition(f["condition"], then_label, node)
            self.emit("goto", target=else_label, node=node)
            self.emit("label", target=then_label, node=node)
            self.statement(f["then"])
            if f["else"] is not None:
                self.emit("goto", target=done, node=node)
                self.emit("label", target=else_label, node=node)
                self.statement(f["else"])
                self.emit("label", target=done, node=node)
            else:
                self.emit("label", target=else_label, node=node)
        elif kind == "While":
            head, body, done = self.label(), self.label(), self.label()
            self.emit("label", target=head, node=node)
            self.branch_condition(f["condition"], body, node)
            self.emit("goto", target=done, node=node)
            self.emit("label", target=body, node=node)
            self.statement(f["body"])
            self.emit("goto", target=head, node=node)
            self.emit("label", target=done, node=node)
        elif kind == "Assert":
            condition = self.expression(f["expression"])
            self.emit("assert", args=(condition,), node=node)
        elif kind == "Assume":
            # `assume` constrains verification and has no runtime effect.
            return
        else:
            raise LoweringError("неподдерживаемый оператор AST %s" % kind)

    def branch_condition(self, condition, target, node):
        """Keep simple comparisons inside `cond`, as in `if x > 0 goto L1`."""
        if condition.kind == "Binary" and condition.fields["operator"] in (
                "==", "!=", "<", "<=", ">", ">="):
            left = self.expression(condition.fields["left"])
            right = self.expression(condition.fields["right"])
            self.emit("cond", args=(left, right), operator=condition.fields["operator"],
                      target=target, node=node)
            return
        value = self.expression(condition)
        self.emit("cond", args=(value,), target=target, node=node)

    def expression(self, node):
        kind, f = node.kind, node.fields
        if kind == "Int":
            return Operand("const", int(f["value"]), type_name="int")
        if kind == "Bool":
            return Operand("const", bool(f["value"]), type_name="bool")
        if kind == "Name":
            sid = node.ann.get("symbol")
            if sid is None:
                raise LoweringError("имя %s без symbol из HW3" % f["name"])
            if sid in self.owner.function_names:
                return Operand("function", sid, self.owner.function_names[sid],
                               self.owner.function_types.get(sid))
            if f["name"] == "length":
                return Operand("function", sid, "length", "(T[]) -> int")
            return self.owner.variable(sid)
        if kind == "Unary":
            value = self.expression(f["operand"])
            result = self.temp(node)
            self.emit("unop", result, (value,), f["operator"], node=node)
            return result
        if kind == "Binary":
            op = f["operator"]
            if op in ("&&", "||", "==>"):
                return self.short_circuit(node)
            left = self.expression(f["left"])
            right = self.expression(f["right"])
            result = self.temp(node)
            self.emit("binop", result, (left, right), op, node=node)
            return result
        if kind == "Call":
            callee_node = f["function"]
            callee = self.expression(callee_node)
            args = tuple(self.expression(arg) for arg in f["arguments"])
            result = self.temp(node)
            self.emit("call", result, args, callee=callee, node=node)
            return result
        if kind == "Index":
            array = self.expression(f["array"])
            index = self.expression(f["index"])
            result = self.temp(node)
            self.emit("array_load", result, (array, index), node=node)
            return result
        if kind == "ArrayUpdate":
            array = self.expression(f["array"])
            index = self.expression(f["index"])
            value = self.expression(f["value"])
            result = self.temp(node)
            self.emit("array_update", result, (array, index, value), node=node)
            return result
        raise LoweringError("неподдерживаемое выражение AST %s" % kind)

    def short_circuit(self, node):
        """Lower &&, || and ==> without evaluating a skipped right operand."""
        op, f = node.fields["operator"], node.fields
        left = self.expression(f["left"])
        result = self.temp(node)
        rhs, done = self.label(), self.label()
        if op == "&&":
            self.emit("cond", args=(left,), target=rhs, node=node)
            self.emit("copy", result, (Operand("const", False, type_name="bool"),), node=node)
            self.emit("goto", target=done, node=node)
            self.emit("label", target=rhs, node=node)
            right = self.expression(f["right"])
            self.emit("copy", result, (right,), node=node)
        elif op == "||":
            true_label = rhs
            self.emit("cond", args=(left,), target=true_label, node=node)
            right = self.expression(f["right"])
            self.emit("copy", result, (right,), node=node)
            self.emit("goto", target=done, node=node)
            self.emit("label", target=true_label, node=node)
            self.emit("copy", result, (Operand("const", True, type_name="bool"),), node=node)
        else:  # implication is equivalent to !left || right
            self.emit("cond", args=(left,), target=rhs, node=node)
            self.emit("copy", result, (Operand("const", True, type_name="bool"),), node=node)
            self.emit("goto", target=done, node=node)
            self.emit("label", target=rhs, node=node)
            right = self.expression(f["right"])
            self.emit("copy", result, (right,), node=node)
        self.emit("label", target=done, node=node)
        return result


class ProgramLowerer:
    def __init__(self, program):
        self.program = program
        self.next_label = 0
        self.function_names = {}
        self.function_types = {}
        self.symbol_kinds = {}
        self.symbol_names = {}
        self.symbol_types = {}
        for entry in program.ann.get("symbols", []):
            get = entry.get if isinstance(entry, dict) else lambda key, default=None: getattr(entry, key, default)
            sid, name, type_ = get("id"), get("name"), get("type")
            if sid is not None:
                self.function_names[sid] = name
                self.function_types[sid] = type_ if isinstance(type_, str) else show(type_)
        for fn in program.fields["functions"]:
            for entry in fn.ann.get("symbols", []):
                get = entry.get if isinstance(entry, dict) else lambda key, default=None: getattr(entry, key, default)
                sid, name, kind, type_ = get("id"), get("name"), get("kind"), get("type")
                if sid is not None:
                    self.symbol_kinds[sid] = kind
                    self.symbol_names[sid] = name
                    self.symbol_types[sid] = type_ if isinstance(type_, str) else show(type_)

    def variable(self, sid):
        return Operand("var", int(sid), self.symbol_names.get(sid), self.symbol_types.get(sid))

    def label(self):
        self.next_label += 1
        return "L%d" % self.next_label

    def lower(self):
        return IRProgram([FunctionLowerer(self, fn).lower()
                          for fn in self.program.fields["functions"]])


def lower_program(annotated_ast):
    """Lower an HW3 `Node` whose semantic analysis completed without errors."""
    if annotated_ast is None or annotated_ast.kind != "Program" or "symbols" not in annotated_ast.ann:
        raise LoweringError("ожидается успешно аннотированный AST из HW3")
    if annotated_ast.ann.get("semantic_ok") is False:
        raise LoweringError("HW3 обнаружил ошибки; генерация IR остановлена")
    return ProgramLowerer(annotated_ast).lower()
