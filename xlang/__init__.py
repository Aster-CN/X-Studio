"""X v0.1.1 Beta engineering workspace (grammar generation X-0.1.3).

Own lexer/parser/AST/static semantics/typed IR.  The only current backend
borrows C++20/g++ and is planned to be replaced; see xlang.backends.
"""
from __future__ import annotations

__version__ = "0.1.1-beta"
X_LANGUAGE_VERSION = "X v0.1.1"
RELEASE_CHANNEL = "beta"
RELEASE_LABEL = "X v0.1.1 Beta"
X_GRAMMAR_GENERATION = "X-0.1.3"
M_COMPATIBILITY_GENERATION = "M-0.1.1"

from .driver import BuildResult, Compiler, compile_file, compile_text

__all__ = [
    "__version__", "X_LANGUAGE_VERSION", "RELEASE_CHANNEL", "RELEASE_LABEL",
    "X_GRAMMAR_GENERATION", "M_COMPATIBILITY_GENERATION",
    "Compiler", "BuildResult", "compile_file", "compile_text",
]
