"""Mapping of Funny types (strings from the IR) to the JVM.

    int -> I, bool -> Z, int[]/bool[] -> ImmutableIntArray (bool as 0/1),
    T[][]... -> ImmutableArray, function value -> I (symbol id).
Several results are returned as int[] (scalars only) or Object[].
"""


def is_function(t):
    return "->" in t


def is_ref(t):
    return not is_function(t) and t.endswith("[]")


def class_of(t):
    return "ImmutableIntArray" if t.count("[]") == 1 else "ImmutableArray"


def desc(t):
    if is_ref(t):
        return "L%s;" % class_of(t)
    return "Z" if t == "bool" else "I"


def scalar_tuple(types):
    return not any(is_ref(t) for t in types)


def return_desc(types):
    if not types:
        return "V"
    if len(types) == 1:
        return desc(types[0])
    return "[I" if scalar_tuple(types) else "[Ljava/lang/Object;"


def method_desc(params, returns):
    return "(%s)%s" % ("".join(map(desc, params)), return_desc(returns))


def signature(params, returns):
    """Same spelling as funnyc.sema.typesys.show for a function type."""
    result = returns[0] if len(returns) == 1 else "(%s)" % ", ".join(returns)
    return "(%s) -> %s" % (", ".join(params), result)


def box(t):
    """Instructions that turn the value on the stack into an Object."""
    if is_ref(t):
        return []
    cls = "Boolean" if t == "bool" else "Integer"
    return ["invokestatic java/lang/%s/valueOf(%s)Ljava/lang/%s;" % (cls, desc(t), cls)]


def unbox(t):
    """Instructions that turn an Object on the stack into a value of type t."""
    if is_ref(t):
        return ["checkcast %s" % class_of(t)]
    cls, method = ("Boolean", "booleanValue") if t == "bool" else ("Integer", "intValue")
    return ["checkcast java/lang/%s" % cls,
            "invokevirtual java/lang/%s/%s()%s" % (cls, method, desc(t))]
