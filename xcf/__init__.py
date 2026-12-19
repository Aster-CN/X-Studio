"""XCF-0: an extensible experimental compiler kernel for the X language.

This is infrastructure for the current approved slice, not a complete X
implementation or a frozen language standard.
"""
from .driver import Compiler, BuildResult, build_file, compile_file, compile_text, create_backend
from .diagnostics import BackendError, Diagnostic, DiagnosticError, SourceSpan
from .ir import IRModule

__version__ = "0.1.0"
__all__ = [
    "Compiler", "BuildResult", "build_file", "compile_file", "compile_text",
    "create_backend", "BackendError", "Diagnostic", "DiagnosticError",
    "SourceSpan", "IRModule", "__version__",
]
