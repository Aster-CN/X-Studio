"""Token and physical-line records for the X v0.1.1 front end."""
from __future__ import annotations

from dataclasses import dataclass

from xcf.diagnostics import SourceSpan


@dataclass(frozen=True, slots=True)
class Token:
    kind: str
    value: str
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class LexedLine:
    number: int
    raw: str
    indent: int
    tokens: tuple[Token, ...]

    @property
    def blank(self) -> bool:
        return len(self.tokens) == 1 and self.tokens[0].kind == "EOF"
