"""Система типов Funny (HW3) и унификация.

Поддерживаемые типы
    int, bool          -- примитивы
    T[]                -- массив с элементом типа T (в том числе int[][])
    (T1,..,Tn) -> R    -- функция (тип функций; записать в аннотации нельзя,
                          но он есть у имён функций и у локальных, выведенных
                          из присваивания `g = f;`)
Служебные
    TVar               -- тип-переменная для локальных без аннотации
    ERROR              -- «ошибочный» тип: уже была диагностика, поэтому он
                          совместим с чем угодно и подавляет каскад ошибок
    Builtin            -- тип встроенной полиморфной функции length
"""


class Type:
    pass


class Prim(Type):
    __slots__ = ("name",)

    def __init__(self, name):
        self.name = name


INT = Prim("int")
BOOL = Prim("bool")


class Array(Type):
    __slots__ = ("elem",)

    def __init__(self, elem):
        self.elem = elem


class Func(Type):
    __slots__ = ("params", "returns")

    def __init__(self, params, returns):
        self.params = tuple(params)
        self.returns = tuple(returns)


class Builtin(Type):
    __slots__ = ("descr",)

    def __init__(self, descr):
        self.descr = descr


class TVar(Type):
    _counter = 0
    __slots__ = ("ref", "uid")

    def __init__(self):
        TVar._counter += 1
        self.uid = TVar._counter
        self.ref = None


class _ErrorType(Type):
    pass


ERROR = _ErrorType()
LENGTH = Builtin("forall T. (T[]) -> int")


def prune(t):
    """Разыменовать цепочку привязанных TVar."""
    while isinstance(t, TVar) and t.ref is not None:
        t = t.ref
    return t


def is_open(t):
    """Тип -- ещё не привязанная переменная (вывод пока невозможен)."""
    return isinstance(prune(t), TVar)


def _occurs(v, t):
    t = prune(t)
    if t is v:
        return True
    if isinstance(t, Array):
        return _occurs(v, t.elem)
    if isinstance(t, Func):
        return any(_occurs(v, x) for x in t.params + t.returns)
    return False


def unify(a, b):
    """Унифицировать два типа. True -- успех (с побочным эффектом: привязка TVar)."""
    a, b = prune(a), prune(b)
    if a is b:
        return True
    if isinstance(a, TVar):
        if b is ERROR:
            a.ref = ERROR           # после ошибки не плодим «не удалось вывести тип»
            return True
        if _occurs(a, b):
            return False
        a.ref = b
        return True
    if isinstance(b, TVar):
        return unify(b, a)
    if a is ERROR or b is ERROR:
        return True
    if isinstance(a, Array) and isinstance(b, Array):
        return unify(a.elem, b.elem)
    if isinstance(a, Func) and isinstance(b, Func):
        return (len(a.params) == len(b.params) and len(a.returns) == len(b.returns)
                and all(unify(x, y) for x, y in zip(a.params, b.params))
                and all(unify(x, y) for x, y in zip(a.returns, b.returns)))
    return False                    # разные примитивы / разные конструкторы


def show(t):
    t = prune(t)
    if isinstance(t, Prim):
        return t.name
    if isinstance(t, Array):
        return show(t.elem) + "[]"
    if isinstance(t, Func):
        ps = "(" + ", ".join(show(x) for x in t.params) + ")"
        if len(t.returns) == 1:
            rs = show(t.returns[0])
        else:
            rs = "(" + ", ".join(show(x) for x in t.returns) + ")"
        return ps + " -> " + rs
    if isinstance(t, Builtin):
        return t.descr
    if isinstance(t, TVar):
        return "?T%d" % t.uid
    return "<error>"


def parse_type_name(text):
    """'int' / 'bool' / 'int[]' / 'bool[][]' -> Type; неизвестное имя -> None."""
    dims = 0
    while text.endswith("[]"):
        text = text[:-2]
        dims += 1
    base = {"int": INT, "bool": BOOL}.get(text)
    if base is None:
        return None
    for _ in range(dims):
        base = Array(base)
    return base
