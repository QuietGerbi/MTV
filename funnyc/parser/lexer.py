"""Adapter from the project's HW1 DFA lexer to the HW2 parser."""
from dataclasses import dataclass
from functools import lru_cache
from typing import List, Tuple


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    line: int
    column: int
    offset: int

    def __str__(self):
        return f"{self.kind}({self.value!r}) at {self.line}:{self.column}"


class LexError(Exception):
    def __init__(self, message, line, column):
        super().__init__(f"{line}:{column}: {message}")
        self.msg = message          # HW3: сообщение без префикса позиции
        self.line, self.column = line, column


@lru_cache(maxsize=1)
def _min_dfa():
    # Автомат строится один раз на процесс (раньше -- при каждом вызове tokenize).
    from funnyc.lexer.build import build_lexer_automaton
    return build_lexer_automaton().min_dfa


def _pos(source: str, offset: int) -> Tuple[int, int]:
    line = source.count("\n", 0, offset) + 1
    column = offset - source.rfind("\n", 0, offset)
    return line, column


def tokenize_all(source: str) -> Tuple[List[Token], List[LexError]]:
    """Токены (с EOF) + ВСЕ лексические ошибки (HW3: не останавливаемся на первой)."""
    from funnyc.lexer.tokenizer import tokenize as dfa_tokenize
    raw_tokens, raw_errors = dfa_tokenize(_min_dfa(), source)
    errors = []
    for pos, char in raw_errors:
        line, column = _pos(source, pos)
        errors.append(LexError(f"лексическая ошибка: недопустимый символ {char!r}", line, column))
    out = []
    for t in raw_tokens:
        line, column = _pos(source, t.start)
        out.append(Token(t.type, t.lexeme, line, column, t.start))
    line, column = _pos(source, len(source))
    out.append(Token("EOF", "", line, column, len(source)))
    return out, errors


def tokenize(source: str) -> List[Token]:
    tokens, errors = tokenize_all(source)
    if errors:
        raise errors[0]
    return tokens
