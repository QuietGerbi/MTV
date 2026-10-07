"""Таблица символов: вложенные области видимости."""
from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass(eq=False)
class Symbol:
    id: int
    name: str
    kind: str                     # function | builtin | param | return | local
    type: object
    line: int
    column: int
    depth: int                    # 0 -- глобальная область, 1 -- функция, 2+ -- вложенные блоки
    inferred: bool = False        # тип выведен, а не задан аннотацией
    origin: Optional[Tuple[int, int]] = None   # где выведен тип (для сообщений о противоречии)
    reported: bool = False        # по символу уже есть диагностика про неизвестный тип
    used: bool = False

    def to_dict(self, show):
        d = {"id": self.id, "name": self.name, "kind": self.kind, "type": show(self.type),
             "line": self.line, "column": self.column, "depth": self.depth}
        if self.kind == "local":
            d["inferred"] = self.inferred
        return d


class Scope:
    def __init__(self, kind, parent):
        self.kind = kind
        self.parent = parent
        self.depth = 0 if parent is None else parent.depth + 1
        self.symbols = {}


class SymbolTable:
    def __init__(self):
        self.scope = None
        self._next_id = 1

    def push(self, kind):
        self.scope = Scope(kind, self.scope)
        return self.scope

    def pop(self):
        s = self.scope
        self.scope = s.parent
        return s

    def declare(self, name, kind, type_, pos):
        sym = Symbol(self._next_id, name, kind, type_, pos[0], pos[1], self.scope.depth)
        self._next_id += 1
        self.scope.symbols[name] = sym
        return sym

    def lookup_local(self, name):
        return self.scope.symbols.get(name)

    def lookup(self, name):
        s = self.scope
        while s is not None:
            if name in s.symbols:
                return s.symbols[name]
            s = s.parent
        return None
