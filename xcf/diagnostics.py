"""Source locations, structured diagnostics and compiler-reported errors.

This module is language-neutral infrastructure.  The XB3 facade is not imported
here: the framework must be able to grow without depending on the prototype.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SourceSpan:
    """A one-based source location; end columns are exclusive when present."""

    source: str
    line: int
    column: int
    end_line: int | None = None
    end_column: int | None = None

    def start(self) -> SourceSpan:
        return SourceSpan(self.source, self.line, self.column)


@dataclass(frozen=True, slots=True)
class Diagnostic:
    code: str
    message: str
    span: SourceSpan | None
    severity: str = "error"

    def render(self) -> str:
        where = ""
        if self.span is not None:
            where = f"{self.span.source}:{self.span.line}:{self.span.column}: "
        return f"{where}{self.severity} {self.code}: {self.message}"


class DiagnosticError(Exception):
    """A user-facing compile failure with one structured primary diagnostic."""

    def __init__(self, diagnostic: Diagnostic) -> None:
        super().__init__(diagnostic.message)
        self.diagnostic = diagnostic

    @property
    def code(self) -> str:
        return self.diagnostic.code

    def render(self) -> str:
        return self.diagnostic.render()


class BackendError(Exception):
    """A failure in a borrowed/system backend, not in the X front end."""

    def __init__(self, message: str, *, code: str = "XCF9001") -> None:
        super().__init__(message)
        self.code = code
        self.message = message

    def render(self) -> str:
        return f"backend error {self.code}: {self.message}"


def error(code: str, message: str, span: SourceSpan | None = None) -> DiagnosticError:
    return DiagnosticError(Diagnostic(code=code, message=message, span=span))
