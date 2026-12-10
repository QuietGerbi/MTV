"""LL(1)-style recursive-descent parser for the documented Funny subset (HW2),
extended in HW3 with: node positions, `var` declarations, nested array types
and the builtin `length`."""
from dataclasses import dataclass, field
import json
from .lexer import tokenize, LexError


@dataclass(eq=False)
class Node:
    kind: str
    fields: dict = field(default_factory=dict)
    # --- HW3 ---------------------------------------------------------------
    line: int = 0                                 # позиция первого токена конструкции
    column: int = 0
    marks: dict = field(default_factory=dict)     # доп. позиции: "op", "name", "type" -> (line, column)
    ann: dict = field(default_factory=dict)       # семантические аннотации (type, symbol, ...)

    def to_dict(self):
        def cv(v):
            if isinstance(v, Node): return v.to_dict()
            if isinstance(v, list): return [cv(x) for x in v]
            if isinstance(v, tuple): return [cv(x) for x in v]
            return v
        return {"kind": self.kind, **{k: cv(v) for k, v in self.fields.items()}}

    def pretty(self, indent=0):
        pad = "  " * indent
        if not self.fields: return pad + self.kind
        lines = [pad + self.kind]
        for k, v in self.fields.items():
            if isinstance(v, Node): lines.append(pad + "  " + k + ":"); lines.append(v.pretty(indent+2))
            elif isinstance(v, list):
                lines.append(pad + "  " + k + ":")
                for x in v:
                    lines.append(x.pretty(indent+2) if isinstance(x, Node) else "  "*(indent+2)+repr(x))
            else: lines.append(pad + f"  {k}: {v!r}")
        return "\n".join(lines)


class ParseError(Exception):
    def __init__(self, message, token):
        self.token = token
        self.detail = (f"{message}; получен {token.value!r}" if token.kind != "EOF"
                       else f"{message}; получен конец ввода")   # HW3: текст без позиции
        super().__init__(f"{token.line}:{token.column}: {self.detail}")


def _pos(x):
    """Токен / Node / (line, column) -> (line, column)."""
    return x if isinstance(x, tuple) else (x.line, x.column)


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.i = 0
        self.errors = []

    @property
    def cur(self): return self.tokens[min(self.i, len(self.tokens)-1)]

    def advance(self):
        t = self.cur
        if t.kind != "EOF": self.i += 1
        return t

    def is_value(self, *values): return self.cur.value in values

    def accept(self, value=None, kind=None):
        if (value is None or self.cur.value == value) and (kind is None or self.cur.kind == kind):
            return self.advance()
        return None

    def expect(self, value=None, kind=None, what=None):
        t = self.accept(value, kind)
        if t: return t
        expected = what or repr(value) if value is not None else (kind or "токен")
        raise ParseError(f"ожидалось {expected}", self.cur)

    def ident(self):
        return self.expect(kind="IDENT", what="идентификатор").value

    def mk(self, kind, at, fields=None, **marks):
        """Создать узел с позицией `at` (токен или узел) и доп. позициями marks."""
        n = Node(kind, fields if fields is not None else {})
        n.line, n.column = _pos(at)
        for k, v in marks.items():
            if v is not None:
                n.marks[k] = _pos(v)
        return n

    def parse(self):
        if self.cur.kind == "EOF": raise ParseError("пустая программа: ожидалась функция", self.cur)
        first = self.cur
        funcs = []
        while self.cur.kind != "EOF":
            before = self.i
            try:
                funcs.append(self.function())
            except ParseError as error:
                self.errors.append(error)
                self.panic_sync({"function"})
            if self.i == before and self.cur.kind != "EOF":
                self.advance()
        if self.errors:
            raise self.errors[0]
        return self.mk("Program", first, {"functions": funcs})

    def panic_sync(self, sync_values, sync_kinds=()):
        while (self.cur.kind != "EOF"
               and self.cur.value not in sync_values
               and self.cur.kind not in sync_kinds):
            self.advance()

    def function(self):
        start = self.expect("function")
        name_tok = self.expect(kind="IDENT", what="идентификатор")
        name = name_tok.value
        params = self.parameters()
        returns = []
        if self.accept("returns"):
            returns = self.parameters()
        requires, ensures = [], []
        while self.cur.value in ("requires", "ensures"):
            if self.accept("requires"):
                e = self.expression(); self.accept(";"); requires.append(e)
            else:
                self.expect("ensures"); e = self.expression(); self.accept(";"); ensures.append(e)
        body = self.block()
        return self.mk("Function", start, {"name": name, "params": params, "returns": returns,
                                           "requires": requires, "ensures": ensures, "body": body},
                       name=name_tok)

    def parameters(self):
        self.expect("(")
        result = []
        if not self.is_value(")"):
            while True:
                name_tok = self.expect(kind="IDENT", what="идентификатор")
                typ, type_tok = None, None
                if self.accept(":"):
                    type_tok = self.cur
                    typ = self.type_name()
                result.append(self.mk("Parameter", name_tok, {"name": name_tok.value, "type": typ},
                                      type=type_tok))
                if not self.accept(","): break
        self.expect(")")
        return result

    def type_name(self):
        if self.cur.kind not in ("TYPE", "IDENT"):
            raise ParseError("ожидался тип", self.cur)
        typ = self.advance().value
        while self.accept("["):          # HW3: допускаем int[][] и т.д.
            self.expect("]")
            typ += "[]"
        return typ

    def block(self):
        start = self.expect("{")
        stmts = []
        statement_starts = {"{", "if", "while", "assert", "assume", "var"}
        while not self.is_value("}"):
            if self.cur.kind == "EOF":
                raise ParseError("ожидалась '}' для закрытия блока", self.cur)
            before = self.i
            try:
                stmts.append(self.statement())
            except ParseError as error:
                self.errors.append(error)
                self.panic_sync({";", "}"} | statement_starts, {"IDENT"})
                if self.cur.value == ";":
                    self.advance()
                elif self.i == before and self.cur.value not in ("}",) and self.cur.kind != "EOF":
                    self.advance()
            if self.i == before and self.cur.kind != "EOF" and not self.is_value("}"):
                self.advance()
        self.expect("}")
        return self.mk("Block", start, {"statements": stmts})

    def statement(self):
        if self.is_value("{"): return self.block()
        t = self.accept("if")
        if t:
            self.expect("("); cond = self.expression(); self.expect(")")
            then = self.block(); other = self.block() if self.accept("else") else None
            return self.mk("If", t, {"condition": cond, "then": then, "else": other})
        t = self.accept("while")
        if t:
            self.expect("("); cond = self.expression(); self.expect(")")
            return self.mk("While", t, {"condition": cond, "body": self.block()})
        t = self.accept("assert")
        if t:
            e = self.expression(); self.expect(";"); return self.mk("Assert", t, {"expression": e})
        t = self.accept("assume")
        if t:
            e = self.expression(); self.expect(";"); return self.mk("Assume", t, {"expression": e})
        t = self.accept("var")
        if t:
            return self.var_decl(t)
        if self.cur.kind == "IDENT":
            # Parse LHS: could be single target or comma-separated list for tuple assignment
            targets = []
            while True:
                name_tok = self.advance()
                target = self.mk("Name", name_tok, {"name": name_tok.value})
                while True:
                    lb = self.accept("[")
                    if not lb: break
                    idx = self.expression(); self.expect("]")
                    target = self.mk("Index", target, {"array": target, "index": idx}, op=lb)
                targets.append(target)
                if not self.accept(","):
                    break
                # Next iteration parses another target
            self.expect("=", what="'=' в присваивании")
            value = self.expression(); self.expect(";")
            if len(targets) == 1:
                return self.lower_assignment(targets[0], value)
            else:
                return self.mk("TupleAssign", targets[0], {"targets": targets, "value": value})
        raise ParseError("ожидался оператор, блок, if, while, assert, assume или var", self.cur)

    def var_decl(self, start):
        """HW3: var IDENT [ ":" type ] [ "=" expression ] ";" """
        name_tok = self.expect(kind="IDENT", what="идентификатор")
        typ, type_tok = None, None
        if self.accept(":"):
            type_tok = self.cur
            typ = self.type_name()
        init = self.expression() if self.accept("=") else None
        self.expect(";")
        return self.mk("VarDecl", start, {"name": name_tok.value, "type": typ, "init": init},
                       name=name_tok, type=type_tok)

    def lower_assignment(self, target, value):
        if target.kind == "Name":
            return self.mk("Assign", target, {"target": target, "value": value})
        if target.kind != "Index":
            raise ParseError("недопустимая цель присваивания", self.cur)
        array = target.fields["array"]
        index = target.fields["index"]
        rebuilt = self.mk("ArrayUpdate", target, {
            "array": array,
            "index": index,
            "value": value,
        }, op=target.marks.get("op"))
        return self.lower_assignment(array, rebuilt)

    COMPARISONS = {"==", "!=", "<", "<=", ">", ">="}

    def expression(self):
        return self.implication()

    def implication(self):
        left = self.disjunction()
        t = self.accept("==>")
        if t:
            return self.mk("Binary", left, {"operator": "==>", "left": left,
                                            "right": self.implication()}, op=t)
        return left

    def disjunction(self):
        left = self.conjunction()
        while True:
            t = self.accept("||")
            if not t:
                t = self.accept("or")
            if not t: return left
            left = self.mk("Binary", left, {"operator": "||", "left": left,
                                            "right": self.conjunction()}, op=t)

    def conjunction(self):
        left = self.comparison()
        while True:
            t = self.accept("&&")
            if not t:
                t = self.accept("and")
            if not t: return left
            left = self.mk("Binary", left, {"operator": "&&", "left": left,
                                            "right": self.comparison()}, op=t)

    def comparison(self):
        left = self.sum()
        while self.cur.value in self.COMPARISONS:
            t = self.advance()
            left = self.mk("Binary", left, {"operator": t.value, "left": left,
                                            "right": self.sum()}, op=t)
        return left

    def sum(self):
        left = self.product()
        while self.cur.value in ("+", "-"):
            t = self.advance()
            left = self.mk("Binary", left, {"operator": t.value, "left": left,
                                            "right": self.product()}, op=t)
        return left

    def product(self):
        left = self.unary()
        while self.cur.value in ("*", "/", "%"):
            t = self.advance()
            left = self.mk("Binary", left, {"operator": t.value, "left": left,
                                            "right": self.unary()}, op=t)
        return left

    def unary(self):
        if self.cur.value in ("!", "not", "-", "+"):
            t = self.advance()
            op = "!" if t.value == "not" else t.value
            return self.mk("Unary", t, {"operator": op, "operand": self.unary()}, op=t)
        return self.postfix()

    def postfix(self):
        node = self.primary()
        while True:
            t = self.accept("[")
            if t:
                idx = self.expression()
                self.expect("]")
                node = self.mk("Index", node, {"array": node, "index": idx}, op=t)
                continue
            t = self.accept("(")
            if t:
                args = []
                if not self.is_value(")"):
                    while True:
                        args.append(self.expression())
                        if not self.accept(","):
                            break
                self.expect(")")
                node = self.mk("Call", node, {"function": node, "arguments": args}, op=t)
                continue
            return node

    def primary(self):
        if self.accept("("):
            e = self.expression()
            self.expect(")")
            return e
        if self.cur.kind == "INT":
            t = self.advance()
            return self.mk("Int", t, {"value": int(t.value)})
        t = self.accept("true")
        if t:
            return self.mk("Bool", t, {"value": True})
        t = self.accept("false")
        if t:
            return self.mk("Bool", t, {"value": False})
        if self.cur.kind in ("IDENT", "KW_LENGTH"):     # HW3: builtin length(...)
            t = self.advance()
            return self.mk("Name", t, {"name": t.value})
        raise ParseError("ожидалось выражение", self.cur)


def parse(source: str) -> Node:
    return Parser(tokenize(source)).parse()

def parse_tokens(tokens) -> Node:
    """Integration hook: accepts a sequence of Token-like objects ending in EOF."""
    return Parser(tokens).parse()

def to_json(ast: Node, indent=2) -> str:
    return json.dumps(ast.to_dict(), ensure_ascii=False, indent=indent)
