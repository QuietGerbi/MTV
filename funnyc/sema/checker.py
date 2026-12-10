"""Семантический анализ Funny (HW3): имена, области видимости, типы.

Проход 1: собрать сигнатуры всех функций (чтобы работали рекурсия и вызовы
          функций, объявленных ниже по тексту).
Проход 2: проверить каждую функцию: параметры -> requires -> возвращаемые ->
          ensures -> тело.
Ошибки накапливаются в self.diags; анализ после первой ошибки продолжается,
а «ошибочные» выражения получают тип ERROR, подавляющий каскад.
"""
from .diagnostics import Diagnostic
from .symtab import SymbolTable
from .typesys import (INT, BOOL, ERROR, LENGTH, Array, Func, TVar, prune,
                      is_open, unify, show, parse_type_name)

ARITH = {"+", "-", "*", "/", "%"}
ORDER = {"<", "<=", ">", ">="}
EQUALITY = {"==", "!="}
LOGIC = {"&&", "||", "==>"}


class FuncInfo:
    def __init__(self, ptypes, rtypes, ftype):
        self.ptypes, self.rtypes, self.ftype = ptypes, rtypes, ftype
        self.sym = None


def _values(n):
    """Склонение: 2 значения, 5 значений."""
    return "значения" if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14 else "значений"


def _pos(node):
    return (node.line, node.column)


def _is_lowered_update(assign):
    """Присваивание вида a[i]=v, которое парсер превратил в a = ArrayUpdate(a, i, v)."""
    v = assign.fields["value"]
    return v.kind == "ArrayUpdate" and v.fields["array"] is assign.fields["target"]


class Checker:
    def __init__(self, program):
        self.program = program
        self.diags = []
        self._seen = set()
        self.symtab = SymbolTable()
        self.infos = {}
        # состояние текущей функции
        self.func_symbols = []
        self.decl_positions = {}
        self.pending = set()      # имена, чьё объявление ещё проверяется (var x = ... x ...)
        self.hidden = {}          # имя -> причина недоступности (возвращаемые в requires)

    # ------------------------------------------------------------------ utils
    def error(self, code, message, pos):
        if hasattr(pos, "line"):
            pos = _pos(pos)
        key = (pos, code, message)
        if key in self._seen:     # один и тот же узел может быть посещён дважды (a[i][j] = v)
            return
        self._seen.add(key)
        self.diags.append(Diagnostic(code, message, pos[0], pos[1]))

    @staticmethod
    def at(pos):
        return "%d:%d" % pos

    # --------------------------------------------------------------- program
    def run(self):
        self.symtab.push("global")
        self.symtab.declare("length", "builtin", LENGTH, (0, 0))
        funcs = self.program.fields["functions"]
        for fn in funcs:
            self.collect_signature(fn)
        for fn in funcs:
            self.check_function(fn)
        self.program.ann["symbols"] = [
            s.to_dict(show) for s in self.symtab.scope.symbols.values() if s.kind == "function"]
        self.symtab.pop()
        self.diags.sort(key=lambda d: (d.line, d.column, d.code))
        return self.diags

    # ------------------------------------------------------------------ types
    def resolve_annotation(self, node, what):
        """Тип из аннотации Parameter/VarDecl; ERROR (+диагностика) при проблеме."""
        text = node.fields["type"]
        name = node.fields["name"]
        if text is None:
            self.error("E_MISSING_TYPE",
                       f"у {what} '{name}' нет явной аннотации типа (ожидалось '{name}: тип')", node)
            return ERROR
        ty = parse_type_name(text)
        if ty is None:
            self.error("E_UNKNOWN_TYPE",
                       f"неизвестный тип '{text}' (поддерживаются int, bool и массивы T[])",
                       node.marks.get("type", _pos(node)))
            return ERROR
        return ty

    # ------------------------------------------------------------- signatures
    def collect_signature(self, fn):
        name = fn.fields["name"]
        ptypes = [self.resolve_annotation(p, "параметра") for p in fn.fields["params"]]
        rtypes = [self.resolve_annotation(r, "возвращаемого значения") for r in fn.fields["returns"]]
        info = FuncInfo(ptypes, rtypes, Func(ptypes, rtypes))
        self.infos[id(fn)] = info
        npos = fn.marks["name"]
        prev = self.symtab.lookup_local(name)
        if prev is not None:
            self.error("E_REDECLARED",
                       f"функция '{name}' уже объявлена ({self.at((prev.line, prev.column))})", npos)
        else:
            info.sym = self.symtab.declare(name, "function", info.ftype, npos)
            fn.ann["symbol"] = info.sym.id
        fn.ann["signature"] = info.ftype

    # --------------------------------------------------------------- function
    def check_function(self, fn):
        info = self.infos[id(fn)]
        f = fn.fields
        self.func_symbols = []
        self.decl_positions = {}
        self.pending = set()
        self.collect_decls(f["body"])

        self.symtab.push("function")
        for p, ty in zip(f["params"], info.ptypes):
            sym = self.declare_var(p.fields["name"], "param", ty, _pos(p))
            p.ann["type"] = ty
            p.ann["symbol"] = sym.id

        # в requires видны только параметры
        self.hidden = {r.fields["name"]: f"возвращаемое значение '{r.fields['name']}' недоступно в requires"
                       for r in f["returns"]}
        for e in f["requires"]:
            self.expect_bool(e, "условие requires")
        self.hidden = {}

        for r, ty in zip(f["returns"], info.rtypes):
            sym = self.declare_var(r.fields["name"], "return", ty, _pos(r))
            r.ann["type"] = ty
            r.ann["symbol"] = sym.id
        for e in f["ensures"]:
            self.expect_bool(e, "условие ensures")

        # тело функции -- та же область, что и параметры (var x при параметре x = повторное объявление)
        self.check_stmts(f["body"].fields["statements"])
        self.pop_scope()
        fn.ann["symbols"] = self.func_symbols

    def collect_decls(self, node):
        """Предсбор позиций объявлений (var / первое присваивание) для диагностики
        «использование до объявления»."""
        k = node.kind
        if k == "Block":
            for s in node.fields["statements"]:
                self.collect_decls(s)
        elif k == "If":
            self.collect_decls(node.fields["then"])
            if node.fields["else"] is not None:
                self.collect_decls(node.fields["else"])
        elif k == "While":
            self.collect_decls(node.fields["body"])
        elif k == "VarDecl":
            self.decl_positions.setdefault(node.fields["name"], []).append(node.marks["name"])
        elif k == "Assign" and not _is_lowered_update(node):
            t = node.fields["target"]
            self.decl_positions.setdefault(t.fields["name"], []).append(_pos(t))

    # ----------------------------------------------------------------- scopes
    def declare_var(self, name, kind, ty, pos):
        prev = self.symtab.lookup_local(name)
        if prev is not None:
            self.error("E_REDECLARED",
                       f"'{name}' уже объявлено в этой области видимости ({self.at((prev.line, prev.column))})",
                       pos)
            return prev
        sym = self.symtab.declare(name, kind, ty, pos)
        self.func_symbols.append(sym)
        return sym

    def pop_scope(self):
        scope = self.symtab.pop()
        for sym in scope.symbols.values():
            if sym.kind == "local" and is_open(sym.type) and not sym.reported:
                self.error("E_CANNOT_INFER",
                           f"не удалось вывести тип '{sym.name}': нет аннотации и ни одного присваивания",
                           (sym.line, sym.column))

    # ------------------------------------------------------------- statements
    def check_stmts(self, stmts):
        for s in stmts:
            self.stmt(s)

    def stmt(self, node):
        k = node.kind
        f = node.fields
        if k == "Block":
            self.symtab.push("block")
            self.check_stmts(f["statements"])
            self.pop_scope()
        elif k == "If":
            self.expect_bool(f["condition"], "условие if")
            self.stmt(f["then"])
            if f["else"] is not None:
                self.stmt(f["else"])
        elif k == "While":
            self.expect_bool(f["condition"], "условие while")
            self.stmt(f["body"])
        elif k == "Assert":
            self.expect_bool(f["expression"], "выражение assert")
        elif k == "Assume":
            self.expect_bool(f["expression"], "выражение assume")
        elif k == "VarDecl":
            self.check_vardecl(node)
        elif k == "Assign":
            self.check_assign(node)
        elif k == "TupleAssign":
            self.check_tuple_assign(node)
        else:  # pragma: no cover
            raise ValueError("unknown statement kind %r" % k)

    def expect_bool(self, expr, ctx):
        t = self.expr(expr)
        if not unify(t, BOOL):
            self.error("E_TYPE_MISMATCH", f"{ctx} должно иметь тип bool, получен {show(t)}", expr)

    def check_vardecl(self, node):
        f = node.fields
        name, init = f["name"], f["init"]
        npos = node.marks["name"]
        declared = self.resolve_annotation(node, "переменной") if f["type"] is not None else None
        vt = None
        if init is not None:
            self.pending.add(name)
            vt = self.expr(init)
            self.pending.discard(name)
        origin = None
        inferred = False
        if declared is not None:
            ty = declared
            if vt is not None and not unify(declared, vt):
                self.error("E_TYPE_MISMATCH",
                           f"инициализатор имеет тип {show(vt)}, а '{name}' объявлена как {show(declared)}",
                           init)
        elif vt is not None:
            ty, inferred, origin = vt, True, npos          # бонус: тип по инициализатору
        else:
            ty, inferred = TVar(), True                    # тип определит первое присваивание
        sym = self.declare_var(name, "local", ty, npos)
        if sym.type is ty:
            sym.inferred, sym.origin = inferred, origin
        node.ann["symbol"] = sym.id
        node.ann["type"] = sym.type
        node.ann["inferred"] = f["type"] is None

    def check_assign(self, node):
        target, value = node.fields["target"], node.fields["value"]
        name = target.fields["name"]
        if _is_lowered_update(node):
            # a[i]... = v: массив обязан существовать; типизация -- в ArrayUpdate
            sym = self.symtab.lookup(name)
            if sym is not None and sym.kind == "param":
                self.error("E_ASSIGN_TO_PARAM",
                           f"'{name}' -- параметр; элементы массива-параметра изменять нельзя",
                           target)
            self.expr(value)
            if sym is not None:
                target.ann["symbol"] = sym.id
                target.ann["type"] = sym.type
            return
        self.pending.add(name)
        vt = self.expr(value)
        self.pending.discard(name)
        sym = self.symtab.lookup(name)
        if sym is None:
            # первое присваивание неизвестному имени = неявное объявление локальной (бонус)
            sym = self.declare_var(name, "local", vt, _pos(target))
            sym.inferred, sym.origin = True, _pos(target)
        elif sym.kind in ("function", "builtin"):
            self.error("E_ASSIGN_TO_FUNCTION", f"'{name}' -- функция, ей нельзя присваивать", target)
            sym = None
        elif sym.kind == "param":
            self.error("E_ASSIGN_TO_PARAM",
                       f"'{name}' -- параметр; параметры нельзя изменять (включая элементы массива)",
                       target)
            target.ann["symbol"] = sym.id
            target.ann["type"] = sym.type
            return
        else:
            was_open = is_open(sym.type)
            if not unify(sym.type, vt):
                if sym.inferred and sym.origin is not None:
                    self.error("E_INFER_CONFLICT",
                               f"противоречие: тип '{name}' выведен как {show(sym.type)} "
                               f"(по {self.at(sym.origin)}), а присваивается {show(vt)}", value)
                else:
                    self.error("E_TYPE_MISMATCH",
                               f"нельзя присвоить значение типа {show(vt)} переменной '{name}' "
                               f"типа {show(sym.type)}", value)
            elif was_open and not is_open(sym.type):
                sym.inferred, sym.origin = True, _pos(target)   # тип выведен по этому присваиванию
        if sym is not None:
            target.ann["symbol"] = sym.id
            target.ann["type"] = sym.type
        else:
            target.ann["type"] = ERROR

    def check_tuple_assign(self, node):
        targets = node.fields["targets"]
        value = node.fields["value"]
        # The value should be a Call node; get the function type from its callee
        if value.kind != "Call":
            self.error("E_TUPLE_ASSIGN", "кортежное присваивание ожидает вызов функции", value)
            for t in targets:
                t.ann["type"] = ERROR
            return
        callee = value.fields["function"]
        callee_ty = self.expr(callee)  # This will be a Func type
        callee_ty = prune(callee_ty)
        if not isinstance(callee_ty, Func) or not callee_ty.returns or len(callee_ty.returns) != len(targets):
            self.error("E_TUPLE_ASSIGN",
                       f"кортежное присваивание: ожидалось {len(targets)} значений, функция возвращает {len(callee_ty.returns) if isinstance(callee_ty, Func) and callee_ty.returns else 0}",
                       value)
            for t in targets:
                t.ann["type"] = ERROR
            return
        # Type-check the call arguments manually (without expr_Call to avoid E_CALL_RESULT for multi-return)
        args = value.fields["arguments"]
        opos = value.marks["op"]
        arg_types = [self.expr(a) for a in args]
        fname = callee.fields["name"] if callee.kind == "Name" else "выражения"
        if len(args) != len(callee_ty.params):
            self.error("E_ARG_COUNT",
                       f"неверное число аргументов при вызове '{fname}': "
                       f"ожидалось {len(callee_ty.params)}, передано {len(args)}", opos)
        for i, (a, at, pt) in enumerate(zip(args, arg_types, callee_ty.params), 1):
            if not unify(pt, at):
                self.error("E_ARG_TYPE",
                           f"аргумент {i} вызова '{fname}': ожидался {show(pt)}, получен {show(at)}", a)
        # Annotate the call node with the array type (for IR lowering)
        value.ann["type"] = Array(INT)
        callee.ann["type"] = callee_ty
        for a in args:
            a.ann["type"] = a.ann.get("type", ERROR)
        for i, (target, ret_ty) in enumerate(zip(targets, callee_ty.returns)):
            name = target.fields["name"]
            sym = self.symtab.lookup(name)
            if sym is None:
                sym = self.declare_var(name, "local", ret_ty, _pos(target))
                sym.inferred, sym.origin = True, _pos(target)
            elif sym.kind in ("function", "builtin"):
                self.error("E_ASSIGN_TO_FUNCTION", f"'{name}' -- функция, ей нельзя присваивать", target)
            elif sym.kind == "param":
                self.error("E_ASSIGN_TO_PARAM",
                           f"'{name}' -- параметр; параметры нельзя изменять", target)
            elif not unify(sym.type, ret_ty):
                self.error("E_TYPE_MISMATCH",
                           f"в кортежном присваивании элемент {i}: нельзя присвоить {show(ret_ty)} в '{name}' типа {show(sym.type)}",
                           target)
            target.ann["symbol"] = sym.id if sym else 0
            target.ann["type"] = ret_ty

    # ------------------------------------------------------------ expressions
    def expr(self, node):
        ty = getattr(self, "expr_" + node.kind)(node)
        node.ann["type"] = ty
        return ty

    def expr_Int(self, node):
        # Числовой литерал должен помещаться в int32 (JVM ldc/ldc_w -- 32 бита).
        value = node.fields.get("value", 0)
        if not (-2147483648 <= value <= 2147483647):
            self.error("E_LITERAL_RANGE",
                       "числовой литерал %d вне диапазона int32 [-2147483648, 2147483647]" % value,
                       node)
        return INT

    def expr_Bool(self, node):
        return BOOL

    def report_unknown(self, node):
        name = node.fields["name"]
        pos = _pos(node)
        if name in self.hidden:
            self.error("E_UNKNOWN_NAME", self.hidden[name], node)
        elif name in self.pending:
            self.error("E_USE_BEFORE_DECL",
                       f"'{name}' используется до завершения собственного объявления", node)
        else:
            decls = self.decl_positions.get(name, [])
            later = [p for p in decls if p > pos]
            earlier = [p for p in decls if p < pos]
            if later:
                self.error("E_USE_BEFORE_DECL",
                           f"'{name}' используется до объявления (первое объявление/присваивание: "
                           f"{self.at(min(later))})", node)
            elif earlier:
                self.error("E_UNKNOWN_NAME",
                           f"'{name}' недоступно в этой области видимости "
                           f"(объявлено в {self.at(min(earlier))} во вложенном блоке)", node)
            else:
                self.error("E_UNKNOWN_NAME", f"неизвестное имя '{name}'", node)

    def expr_Name(self, node):
        name = node.fields["name"]
        sym = self.symtab.lookup(name)
        if sym is None:
            self.report_unknown(node)
            return ERROR
        node.ann["symbol"] = sym.id
        sym.used = True
        if sym.kind == "builtin":
            self.error("E_BUILTIN_AS_VALUE", f"встроенную функцию '{name}' можно только вызывать", node)
            return ERROR
        if is_open(sym.type):
            sym.reported = True
            self.error("E_NO_TYPE_YET",
                       f"тип '{name}' ещё неизвестен: переменная используется до первого присваивания", node)
            return ERROR
        return sym.type

    def expr_Unary(self, node):
        op = node.fields["operator"]
        t = self.expr(node.fields["operand"])
        want = BOOL if op == "!" else INT
        if not unify(t, want):
            self.error("E_TYPE_MISMATCH",
                       f"операнд унарного '{op}' должен иметь тип {show(want)}, получен {show(t)}",
                       node.fields["operand"])
        return want

    def expr_Binary(self, node):
        op = node.fields["operator"]
        left, right = node.fields["left"], node.fields["right"]
        lt, rt = self.expr(left), self.expr(right)
        if op in ARITH or op in ORDER or op in LOGIC:
            want = BOOL if op in LOGIC else INT
            for side, t in ((left, lt), (right, rt)):
                if not unify(t, want):
                    self.error("E_TYPE_MISMATCH",
                               f"операнд оператора '{op}' должен иметь тип {show(want)}, получен {show(t)}",
                               side)
            return INT if op in ARITH else BOOL
        # == и !=
        if not unify(lt, rt):
            self.error("E_TYPE_MISMATCH",
                       f"нельзя сравнивать значения типов {show(lt)} и {show(rt)} оператором '{op}'",
                       node.marks["op"])
        elif isinstance(prune(lt), Func):
            self.error("E_TYPE_MISMATCH", f"значения функциональных типов нельзя сравнивать ('{op}')",
                       node.marks["op"])
        return BOOL

    def _array_elem(self, node, t):
        t = prune(t)
        if t is ERROR:
            return ERROR
        if isinstance(t, Array):
            return t.elem
        self.error("E_NOT_ARRAY", f"значение типа {show(t)} нельзя индексировать", node)
        return ERROR

    def _check_index(self, index):
        it = self.expr(index)
        if not unify(it, INT):
            self.error("E_TYPE_MISMATCH", f"индекс массива должен иметь тип int, получен {show(it)}", index)

    def expr_Index(self, node):
        at = self.expr(node.fields["array"])
        self._check_index(node.fields["index"])
        return self._array_elem(node.fields["array"], at)

    def expr_ArrayUpdate(self, node):
        arr, index, value = node.fields["array"], node.fields["index"], node.fields["value"]
        at = self.expr(arr)
        self._check_index(index)
        vt = self.expr(value)
        elem = self._array_elem(arr, at)
        if not unify(elem, vt):
            self.error("E_TYPE_MISMATCH",
                       f"нельзя записать значение типа {show(vt)} в элемент массива типа {show(at)} "
                       f"(элемент имеет тип {show(elem)})", value)
        return at if isinstance(prune(at), Array) else ERROR

    def expr_Call(self, node):
        callee, args = node.fields["function"], node.fields["arguments"]
        opos = node.marks["op"]
        # builtin length
        if callee.kind == "Name":
            sym = self.symtab.lookup(callee.fields["name"])
            if sym is not None and sym.kind == "builtin":
                callee.ann["symbol"], callee.ann["type"] = sym.id, sym.type
                return self.call_length(node, args, opos)
        ct = prune(self.expr(callee))
        arg_types = [self.expr(a) for a in args]
        if ct is ERROR:
            return ERROR
        fname = callee.fields["name"] if callee.kind == "Name" else "выражения"
        if not isinstance(ct, Func):
            who = f"'{fname}'" if callee.kind == "Name" else "значение"
            self.error("E_NOT_CALLABLE", f"{who} имеет тип {show(ct)} и не является функцией", callee)
            return ERROR
        if len(args) != len(ct.params):
            self.error("E_ARG_COUNT",
                       f"неверное число аргументов при вызове '{fname}': "
                       f"ожидалось {len(ct.params)}, передано {len(args)}", opos)
        for i, (a, at, pt) in enumerate(zip(args, arg_types, ct.params), 1):
            if not unify(pt, at):
                self.error("E_ARG_TYPE",
                           f"аргумент {i} вызова '{fname}': ожидался {show(pt)}, получен {show(at)}", a)
        if len(ct.returns) == 1:
            return ct.returns[0]
        n = len(ct.returns)
        what = "не возвращает значений" if n == 0 else f"возвращает {n} {_values(n)}"
        self.error("E_CALL_RESULT",
                   f"функция '{fname}' {what}, а в выражении нужно ровно одно значение", node)
        return ERROR

    def call_length(self, node, args, opos):
        arg_types = [self.expr(a) for a in args]
        if len(args) != 1:
            self.error("E_ARG_COUNT",
                       f"неверное число аргументов при вызове 'length': ожидалось 1, передано {len(args)}",
                       opos)
        elif not unify(Array(TVar()), arg_types[0]):
            self.error("E_ARG_TYPE",
                       f"аргумент 1 вызова 'length': ожидался массив, получен {show(arg_types[0])}", args[0])
        return INT
