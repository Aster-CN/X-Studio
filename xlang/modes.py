"""Source-mode recognition for the unified headed/headless front end.

Aster's 2026-12-20 first-hand rule: a source file is headed when it uses a
C-style ``#include<...>`` header or an X-style ``#xiflook<...>`` header;
otherwise it is headless.  The two header spellings are equivalent.  Header
contents may be empty or arbitrary, and the historical ``#x headed`` /
``#x headless`` markers are ordinary comments, not mode switches.

Headers are mode markers in X v0.1.1 Beta; they are not a claim that C
preprocessor include semantics or the full X ``#xiflook`` feature are wired.
"""
from __future__ import annotations

from dataclasses import dataclass
import re

HEADED = "headed"
HEADLESS = "headless"

# Match a header only when it starts a physical line.  The angle brackets are
# required; the enclosed text can be empty, contain spaces, or contain '<'.
_HEADER = re.compile(
    r"^[ \t]*#[ \t]*(?P<kind>include|xiflook)[ \t]*<[^>\r\n]*>"
)


@dataclass(frozen=True, slots=True)
class SourceMode:
    """Detected source mode plus the physical lines carrying each header."""

    name: str
    c_header_lines: tuple[int, ...] = ()
    x_header_lines: tuple[int, ...] = ()

    @property
    def headed(self) -> bool:
        return self.name == HEADED

    @property
    def badge(self) -> str:
        """Compact status for the X Studio editor header."""
        if not self.headed:
            return "● 无头 · 未用 C/X 头"
        if self.c_header_lines and self.x_header_lines:
            return "● 有头 · C 头 + X 头"
        if self.c_header_lines:
            return "● 有头 · C 头 #include<>"
        return "● 有头 · X 头 #xiflook<>"


@dataclass(frozen=True, slots=True)
class HeaderSpan:
    """A valid mode header in normalized source text.

    ``start`` and ``end`` are character offsets into ``text`` with CRLF/CR
    normalized to LF.  Indentation is excluded so editors highlight the
    actual header token, not the spaces before it.
    """

    start: int
    end: int
    kind: str
    line: int


def header_spans(text: str) -> tuple[HeaderSpan, ...]:
    """Return valid C/X mode headers, using the same rule as mode detection."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    spans: list[HeaderSpan] = []
    offset = 0
    for number, raw in enumerate(normalized.split("\n"), start=1):
        prefix = 1 if number == 1 and raw.startswith("\ufeff") else 0
        match = _HEADER.match(raw[prefix:])
        if match is not None:
            token = match.group(0)
            indent = len(token) - len(token.lstrip(" \t"))
            start = offset + prefix + match.start() + indent
            end = offset + prefix + match.end()
            spans.append(HeaderSpan(start, end, match.group("kind"), number))
        offset += len(raw) + 1
    return tuple(spans)


def inspect_source(text: str) -> SourceMode:
    """Return the mode and matching physical line numbers (1-based)."""
    spans = header_spans(text)
    c_lines = tuple(span.line for span in spans if span.kind == "include")
    x_lines = tuple(span.line for span in spans if span.kind == "xiflook")
    name = HEADED if (c_lines or x_lines) else HEADLESS
    return SourceMode(name, c_lines, x_lines)


def detect_mode(text: str) -> str:
    """Return ``headed`` if a C/X header is used, otherwise ``headless``."""
    return inspect_source(text).name
