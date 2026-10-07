"""HW3: семантический анализ Funny (таблицы символов, типы, унификация, диагностика)."""
from .diagnostics import Diagnostic
from .checker import Checker
from .annotate import node_to_dict, pretty
from . import typesys


class AnalysisResult:
    def __init__(self):
        self.ast = None            # Node (с аннотациями) или None, если не удалось разобрать
        self.errors = []           # список Diagnostic, отсортирован по позиции
        self.stage = "lexical"     # на какой фазе остановились: lexical | syntax | semantic | done

    @property
    def ok(self):
        return not self.errors

    def to_dict(self):
        return {"ok": self.ok,
                "errors": [e.to_dict() for e in self.errors],
                "ast": node_to_dict(self.ast) if self.ast is not None else None}


def analyze(source):
    """Текст программы -> AnalysisResult (аннотированный AST + все найденные ошибки).

    Фазы выполняются последовательно; ошибки одной фазы собираются целиком,
    но следующая фаза не запускается (AST/токены неполны)."""
    from funnyc.parser.lexer import tokenize_all
    from funnyc.parser.parser import Parser, ParseError

    res = AnalysisResult()
    tokens, lex_errors = tokenize_all(source)
    if lex_errors:
        res.errors = [Diagnostic("E_LEX", e.msg, e.line, e.column, "lexical") for e in lex_errors]
        return res

    res.stage = "syntax"
    parser = Parser(tokens)
    try:
        res.ast = parser.parse()
    except ParseError as first:
        errs = parser.errors or [first]
        res.errors = [Diagnostic("E_SYNTAX", e.detail, e.token.line, e.token.column, "syntax")
                      for e in errs]
        return res

    res.stage = "semantic"
    res.errors = Checker(res.ast).run()
    # HW4 consumes this object directly. Keep semantic status on the AST so a
    # caller cannot accidentally lower a tree that has type/name errors.
    res.ast.ann["semantic_ok"] = not res.errors
    res.stage = "done"
    return res
