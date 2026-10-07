"""Диагностические сообщения (лексические, синтаксические, семантические)."""
from dataclasses import dataclass


@dataclass
class Diagnostic:
    code: str
    message: str
    line: int
    column: int
    phase: str = "semantic"      # lexical | syntax | semantic

    def __str__(self):
        return f"{self.line}:{self.column}: ошибка [{self.code}]: {self.message}"

    def to_dict(self):
        return {"phase": self.phase, "code": self.code, "line": self.line,
                "column": self.column, "message": self.message}
