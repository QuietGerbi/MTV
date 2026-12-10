"""IRProgram -> text of one Jasmin class (functions, dispatchers, main)."""
from . import abi
from .emit import CodegenError, MethodEmitter, dispatcher_name, types_of


def generate(program, class_name, entry=None):
    functions = {f.name: f for f in program.functions}
    if entry is None:
        if "main" in functions:
            entry = "main"
        elif len(functions) == 1:
            entry = next(iter(functions))
    elif entry not in functions:
        raise CodegenError("no function named %r" % entry)
    out = [".class public %s" % class_name, ".super java/lang/Object", ""]
    for function in program.functions:
        out += MethodEmitter(class_name, function, functions).emit()
    out += _dispatchers(program, class_name)
    if entry is not None:
        out += _main(class_name, functions[entry])
    return "\n".join(out) + "\n"


def _dispatchers(program, cls):
    wanted = {}
    for function in program.functions:
        for inst in function.instructions:
            if inst.opcode == "call" and inst.callee.kind != "function":
                params, result = types_of(inst.args), inst.dest.type_name
                wanted[abi.signature(params, [result])] = (params, result)
    out = []
    for sig, (params, result) in sorted(wanted.items()):
        n = len(params)
        out += [".method public static %s(%sI)%s" % (
            dispatcher_name(sig), "".join(map(abi.desc, params)), abi.desc(result)),
            "    .limit stack %d" % (n + 4), "    .limit locals %d" % (n + 1)]
        ret = "areturn" if abi.is_ref(result) else "ireturn"
        for i, target in enumerate(program.functions):
            if abi.signature(types_of(target.params), types_of(target.returns)) != sig:
                continue
            out += ["    iload %d" % n, "    ldc %d" % target.symbol, "    if_icmpne D%d" % i]
            out += ["    %sload %d" % ("a" if abi.is_ref(t) else "i", k)
                    for k, t in enumerate(params)]
            out += ["    invokestatic %s/f_%s%s" % (cls, target.name, abi.method_desc(params, [result])),
                    "    " + ret, "D%d:" % i]
        out += ["    new java/lang/IllegalStateException", "    dup",
                "    invokespecial java/lang/IllegalStateException/<init>()V",
                "    athrow", ".end method", ""]
    return out


def _main(cls, entry):
    params, returns = types_of(entry.params), types_of(entry.returns)
    body = ["aload 0", "arraylength", "ldc %d" % len(params), "if_icmpeq ARGS_OK",
            "getstatic java/lang/System/err Ljava/io/PrintStream;",
            'ldc "%s: expected %d argument(s)"' % (entry.name, len(params)),
            "invokevirtual java/io/PrintStream/println(Ljava/lang/String;)V",
            "iconst_2", "invokestatic java/lang/System/exit(I)V", "ARGS_OK:"]
    for i, t in enumerate(params):
        body += ["aload 0", "ldc %d" % i, "aaload", 'ldc "%s"' % t,
                 "invokestatic FunnyRuntime/parse(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/Object;"]
        body += abi.unbox(t)
    body.append("invokestatic %s/f_%s%s" % (cls, entry.name, abi.method_desc(params, returns)))

    def show(t):
        return ['ldc "%s"' % t,
                "invokestatic FunnyRuntime/print(Ljava/lang/Object;Ljava/lang/String;)V"]

    if len(returns) == 1:
        body += abi.box(returns[0]) + show(returns[0])
    elif returns:
        body.append("astore 1")
        for i, t in enumerate(returns):
            body += ["aload 1", "ldc %d" % i]
            if abi.scalar_tuple(returns):
                body += ["iaload"]
                if t == "bool":
                    body += abi.box("bool")
                else:
                    body += abi.box("int")
            else:
                body += ["aaload"]
            body += show(t)
    body.append("return")
    return ([".method public static main([Ljava/lang/String;)V",
             "    .limit stack %d" % (len(params) + 8), "    .limit locals 2"]
            + [b if b.endswith(":") else "    " + b for b in body] + [".end method"])
