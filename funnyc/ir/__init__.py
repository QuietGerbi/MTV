"""Funny middle-end public API."""
from funnyc.sema import analyze
from .lower import LoweringError, lower_program
from .model import FunctionIR, Instruction, IRProgram, Operand
from .cfg import BasicBlock, ControlFlowGraph, build_cfg, program_cfg_dot
from .optimize import OPTIMIZATIONS, optimize_program
from .registers import analyze_liveness, build_interference, color_graph
from .api import compile_annotated_ast, metrics
from .interpreter import execute, IRRuntimeError

__all__ = ["LoweringError", "lower_program", "FunctionIR", "Instruction", "IRProgram",
           "Operand", "BasicBlock", "ControlFlowGraph", "build_cfg", "program_cfg_dot",
           "OPTIMIZATIONS", "optimize_program", "analyze_liveness",
           "build_interference", "color_graph", "compile_annotated_ast", "metrics",
           "execute", "IRRuntimeError", "analyze"]
