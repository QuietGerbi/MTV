"""One IR function -> one static JVM method."""
from . import abi

COMPARE = {"==": "eq", "!=": "ne", "<": "lt", "<=": "le", ">": "gt", ">=": "ge"}
ARITH = {"+": "iadd", "-": "isub", "*": "imul", "/": "idiv", "%": "irem"}


class CodegenError(ValueError):
    pass


def wrap32(value):
    return (int(value) + 2 ** 31) % 2 ** 32 - 2 ** 31


def types_of(operands):
    return [op.type_name for op in operands]


class MethodEmitter:
    def __init__(self, class_name, function, functions):
        self.cls = class_name
        self.fn = function
        self.functions = functions        # name -> FunctionIR
        self.code = []
        self.slots = {}
        self.slot_types = {}
        self.labels = 0
        operands = list(function.params) + list(function.returns)
        for inst in function.instructions:
            operands += [inst.dest, inst.callee] + list(inst.args)
        for op in operands:
            if op is not None and op.kind in ("var", "temp"):
                key = (op.kind, op.value)
                if key not in self.slots:
                    if op.type_name is None:
                        raise CodegenError("%s: operand without type" % function.name)
                    self.slots[key] = len(self.slots)
                    self.slot_types[key] = op.type_name

    def add(self, *lines):
        self.code.extend("    " + line for line in lines)

    def mark(self, label):
        self.code.append(label + ":")

    def fresh(self):
        self.labels += 1
        return "J%d" % self.labels

    def load(self, op):
        if op.kind == "const":
            self.add("ldc %d" % wrap32(op.value))
        elif op.kind == "function":
            if op.name == "length":
                raise CodegenError("length cannot be used as a value")
            self.add("ldc %d" % op.value)
        else:
            prefix = "a" if abi.is_ref(op.type_name) else "i"
            self.add("%sload %d" % (prefix, self.slots[(op.kind, op.value)]))

    def store(self, op):
        prefix = "a" if abi.is_ref(op.type_name) else "i"
        self.add("%sstore %d" % (prefix, self.slots[(op.kind, op.value)]))

    def jump_if(self, operator, left, right, target):
        self.load(left)
        self.load(right)
        if abi.is_ref(left.type_name):
            # Funny arrays are values: compare contents, not references.
            self.add("invokestatic java/util/Objects/equals(Ljava/lang/Object;Ljava/lang/Object;)Z",
                     "%s %s" % ("ifne" if operator == "==" else "ifeq", target))
        else:
            self.add("if_icmp%s %s" % (COMPARE[operator], target))

    def emit(self):
        params = len(self.fn.params)
        # Zero-initialise every non-parameter slot so the verifier accepts the method.
        # Arrays (int[]/bool[]) are initialised with empty ImmutableIntArray via ImmutableIntArray.of().
        for key, slot in self.slots.items():
            if slot >= params:
                if abi.is_ref(self.slot_types[key]):
                    self.add("iconst_0", "newarray int",
                             "invokestatic ImmutableIntArray/of([I)LImmutableIntArray;",
                             "astore %d" % slot)
                else:
                    self.add("iconst_0", "istore %d" % slot)
        for inst in self.fn.instructions:
            getattr(self, "op_" + inst.opcode, self.unsupported)(inst)
        widest = max([len(i.args) for i in self.fn.instructions] + [len(self.fn.returns)])
        head = ".method public static f_%s%s" % (
            self.fn.name, abi.method_desc(types_of(self.fn.params), types_of(self.fn.returns)))
        return [head, "    .limit stack %d" % (widest + 8),
                "    .limit locals %d" % max(1, len(self.slots))] + self.code + [".end method", ""]

    def unsupported(self, inst):
        raise CodegenError("unsupported IR opcode %r" % inst.opcode)

    def op_label(self, inst):
        self.mark(inst.target)

    def op_goto(self, inst):
        self.add("goto %s" % inst.target)

    def op_copy(self, inst):
        self.load(inst.args[0])
        self.store(inst.dest)

    def op_cond(self, inst):
        if inst.operator is not None and len(inst.args) == 2:
            self.jump_if(inst.operator, inst.args[0], inst.args[1], inst.target)
        else:
            self.load(inst.args[0])
            self.add("ifne %s" % inst.target)

    def op_binop(self, inst):
        left, right = inst.args
        if inst.operator in ARITH:
            self.load(left)
            self.load(right)
            self.add(ARITH[inst.operator])
        elif inst.operator in COMPARE:
            yes, done = self.fresh(), self.fresh()
            self.jump_if(inst.operator, left, right, yes)
            self.add("iconst_0", "goto %s" % done)
            self.mark(yes)
            self.add("iconst_1")
            self.mark(done)
        else:
            raise CodegenError("unsupported operator %r" % inst.operator)
        self.store(inst.dest)

    def op_unop(self, inst):
        self.load(inst.args[0])
        if inst.operator == "-":
            self.add("ineg")
        elif inst.operator == "!":
            self.add("iconst_1", "ixor")
        self.store(inst.dest)

    def op_array_load(self, inst):
        array, index = inst.args
        cls = abi.class_of(array.type_name)
        self.load(array)
        self.load(index)
        if cls == "ImmutableIntArray":
            self.add("invokevirtual %s/get(I)I" % cls)
        else:
            self.add("invokevirtual %s/get(I)Ljava/lang/Object;" % cls,
                     "checkcast %s" % abi.class_of(inst.dest.type_name))
        self.store(inst.dest)

    def op_jarray_load(self, inst):
        array, index = inst.args
        self.load(array)
        self.load(index)
        # JVM raw array: int[] -> iaload, Object[] -> aaload
        # Check the array type (first argument), not dest
        arr_type = array.type_name
        if arr_type == "int[]":
            self.add("iaload")
        else:
            self.add("aaload")
            # For nested arrays, checkcast to the element type
            if arr_type.endswith("[]") and arr_type != "int[]":
                self.add("checkcast %s" % abi.class_of(inst.dest.type_name))
        self.store(inst.dest)

    def op_array_update(self, inst):
        array, index, value = inst.args
        cls = abi.class_of(array.type_name)
        arg = "I" if cls == "ImmutableIntArray" else "Ljava/lang/Object;"
        self.load(array)
        self.load(index)
        self.load(value)
        self.add("invokevirtual %s/with(I%s)L%s;" % (cls, arg, cls))
        self.store(inst.dest)

    def op_call(self, inst):
        callee = inst.callee
        if callee.kind == "function" and callee.name == "length":
            self.load(inst.args[0])
            self.add("invokevirtual %s/length()I" % abi.class_of(inst.args[0].type_name))
        else:
            for arg in inst.args:
                self.load(arg)
            if callee.kind == "function":
                target = self.functions[callee.name]
                self.add("invokestatic %s/f_%s%s" % (self.cls, target.name, abi.method_desc(
                    types_of(target.params), types_of(target.returns))))
            else:
                # call through a function value: dispatcher generated in jasmin.py
                params, result = types_of(inst.args), inst.dest.type_name
                self.load(callee)
                self.add("invokestatic %s/%s(%sI)%s" % (
                    self.cls, dispatcher_name(abi.signature(params, [result])),
                    "".join(map(abi.desc, params)), abi.desc(result)))
        self.store(inst.dest)

    def op_assert(self, inst):
        ok = self.fresh()
        self.load(inst.args[0])
        self.add("ifne %s" % ok, "new java/lang/AssertionError", "dup",
                 'ldc "Funny assert failed at %d:%d"' % (inst.line, inst.column),
                 "invokespecial java/lang/AssertionError/<init>(Ljava/lang/Object;)V", "athrow")
        self.mark(ok)

    def op_return(self, inst):
        values = inst.args
        if not values:
            self.add("return")
        elif len(values) == 1:
            # the optimiser may have replaced the variable with a constant
            self.load(values[0])
            self.add("areturn" if abi.is_ref(self.fn.returns[0].type_name) else "ireturn")
        else:
            types = types_of(self.fn.returns)
            scalars = abi.scalar_tuple(types)
            self.add("ldc %d" % len(values),
                     "newarray int" if scalars else "anewarray java/lang/Object")
            for i, (value, t) in enumerate(zip(values, types)):
                self.add("dup", "ldc %d" % i)
                self.load(value)
                if scalars:
                    self.add("iastore")
                else:
                    self.add(*abi.box(t), "aastore")
            self.add("areturn")


def dispatcher_name(sig):
    return "apply_" + sig.encode("ascii").hex()
