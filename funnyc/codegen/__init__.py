"""JVM backend: funny-tac-v1 IR -> Jasmin assembly."""
from .jasmin import CodegenError, generate

__all__ = ["CodegenError", "generate"]
