"""Сериализация аннотированного AST.

Формат узла (JSON-объект):
    kind, line, column      -- вид узла и позиция его первого токена
    type                    -- тип выражения (строка: "int", "bool[]", "(int) -> int", ...);
                               у Parameter/VarDecl -- разрешённый тип переменной
    symbol                  -- числовой id символа (у Name, Parameter, VarDecl, Function, левой части Assign)
    ...остальные поля узла как в AST из HW2 (дочерние узлы вложены)
Дополнительно:
    Function.signature      -- тип функции
    Function.symbols        -- таблица символов функции (параметры, возвращаемые, все локальные)
    Program.symbols         -- глобальные символы (функции)
    VarDecl.inferred        -- true, если тип выведен, а не задан аннотацией
"""
from funnyc.parser.parser import Node
from .typesys import show


def node_to_dict(node):
    a = node.ann
    d = {"kind": node.kind, "line": node.line, "column": node.column}
    if "type" in a:
        d["type"] = show(a["type"])
    for k, v in node.fields.items():
        if k == "type" and "type" in a:
            continue                      # аннотация, как написал автор, заменена разрешённым типом
        d[k] = _conv(v)
    if "symbol" in a:
        d["symbol"] = a["symbol"]
    if "signature" in a:
        d["signature"] = show(a["signature"])
    if "inferred" in a:
        d["inferred"] = a["inferred"]
    if "symbols" in a:
        d["symbols"] = [s if isinstance(s, dict) else s.to_dict(show) for s in a["symbols"]]
    return d


def _conv(v):
    if isinstance(v, Node):
        return node_to_dict(v)
    if isinstance(v, (list, tuple)):
        return [_conv(x) for x in v]
    return v


def pretty(node, indent=0):
    """Текстовое дерево: `Kind поле=значение : тип @строка:столбец`."""
    pad = "  " * indent
    a = node.ann
    scalars, children = [], []
    for k, v in node.fields.items():
        if isinstance(v, Node) or (isinstance(v, list) and v and all(isinstance(x, Node) for x in v)):
            children.append((k, v))
        elif isinstance(v, list):
            continue
        elif v is not None and not (k == "type" and "type" in a):
            scalars.append("%s=%r" % (k, v))
    head = node.kind
    if scalars:
        head += " " + " ".join(scalars)
    if "type" in a:
        head += " : " + show(a["type"])
    if "signature" in a:
        head += " : " + show(a["signature"])
    head += "  @%d:%d" % (node.line, node.column)
    lines = [pad + head]
    for k, v in children:
        lines.append(pad + "  " + k + ":")
        for x in (v if isinstance(v, list) else [v]):
            lines.append(pretty(x, indent + 2))
    return "\n".join(lines)
