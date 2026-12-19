"""X v0.1.0 engineering release workspace.

Own lexer/parser/AST/static semantics/typed IR.  The only current backend
borrows C++20/g++ and is planned to be replaced; see xlang.backends.
"""
from __future__ import annotations

__version__ = "0.1.0"
X_LANGUAGE_VERSION = "X v0.1.0"

from .driver import BuildResult, Compiler, compile_file, compile_text

__all__ = ["__version__", "X_LANGUAGE_VERSION", "Compiler", "BuildResult", "compile_file", "compile_text"]
