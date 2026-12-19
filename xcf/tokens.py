"""Token and lexed-line value objects shared by the front end."""
from __future__ import annotations

from dataclasses import dataclass

from .diagnostics import SourceSpan


@dataclass(frozen=True, slots=True)
class Token:
    """A lexical token.  STR carries its decoded text; other kinds carry lexeme."""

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
