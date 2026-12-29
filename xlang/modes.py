"""Shared lexical layout: mode headers and X-0.1.1 comment delimiters.

Aster's 2026-12-20 first-hand rule: a source file is headed when it uses a
C-style ``#include<...>`` header or an X-style ``#xiflook<...>`` header;
otherwise it is headless.  X-0.1.3 (Aster, 2026-12-20) removes the C header
from X compilation: ``#include`` is a diagnostic in an X source and is valid
only in the C language workspace.  An empty X header means ``astdio.xh``;
other X library files must be named explicitly.

X-0.1.1 comments (Aster, 2026-12-20):
* ``##`` begins a single-line comment through the end of that physical line.
* A single ``#`` opens a block comment closed by the next single ``#``; the
  pair may span lines and is recommended for multi-line comments.
* A bare ``#`` no longer comments out the rest of a line.  An unclosed block
  opener is a lexical diagnostic.  Blocks do not nest.

The lexer, mode detector and editor all use this scanner so ``#`` inside a
string or an already-open comment is never mistaken for a delimiter.
"""
from __future__ import annotations

from dataclasses import dataclass
import re

HEADED = "headed"
HEADLESS = "headless"

# A header is recognized only at the start of a physical line.  The plain
# (non-lookbehind) pattern is used together with the scanner's line-start
# test.  Angle brackets are required; contents may be empty or arbitrary.
_HEADER = re.compile(
    r"[ \t]*#[ \t]*(?P<kind>include|xiflook)[ \t]*<[^>\r\n]*>"
)


@dataclass(frozen=True, slots=True)
class SourceMode:
    """Detected source mode plus the physical lines carrying each header."""

    name: str
    c_header_lines: tuple[int, ...] = ()
    x_header_lines: tuple[int, ...] = ()
    libraries: tuple[str, ...] = ()

    @property
    def headed(self) -> bool:
        return bool(self.x_header_lines)

    @property
    def badge(self) -> str:
        """Compact status for the X Studio editor header."""
        if self.c_header_lines:
            return "● X-0.1.3 已禁用 C 头 · 请用 #xiflook<>"
        if not self.headed:
            return "● 无头 · 默认 astdio.xh"
        names = "、".join(self.libraries) or "astdio.xh"
        return f"● 有头 · X 头 · {names}"


@dataclass(frozen=True, slots=True)
class HeaderSpan:
    """A valid mode header in normalized source text (offsets are end-exclusive)."""

    start: int
    end: int
    kind: str
    line: int


@dataclass(frozen=True, slots=True)
class CommentSpan:
    """One lexical comment in normalized source text."""

    start: int
    end: int
    kind: str  # "line" for ##..., "block" for a #...# pair (possibly multiline)
    closed: bool = True


def normalize_source(text: str) -> str:
    """Normalize newlines and strip an optional leading UTF-8 BOM."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if normalized.startswith("\ufeff"):
        normalized = normalized[1:]
    return normalized


def scan_layout(
    text: str,
) -> tuple[tuple[HeaderSpan, ...], tuple[CommentSpan, ...], int | None]:
    """Return ``(headers, comments, unclosed_block_offset)`` in one pass.

    Offsets address :func:`normalize_source` output.  Inside a block comment
    the first ``#`` closes it, so blocks do not nest and a second ``##``
    on the closing line is handled from the following character onward.
    Quoted strings and comments already begun are never scanned for headers.
    """
    normalized = normalize_source(text)
    n = len(normalized)
    headers: list[HeaderSpan] = []
    comments: list[CommentSpan] = []
    i = 0
    line = 1
    line_start = 0
    in_block = False
    block_start = -1

    while i < n:
        if i == line_start and not in_block:
            match = _HEADER.match(normalized, i)
            if match is not None:
                raw = match.group(0)
                indent = len(raw) - len(raw.lstrip(" \t"))
                headers.append(
                    HeaderSpan(i + indent, match.end(), match.group("kind"), line)
                )
                i = match.end()
                continue
        ch = normalized[i]
        if ch == "\n":
            i += 1
            line += 1
            line_start = i
            continue
        if in_block:
            if ch == "#":
                comments.append(CommentSpan(block_start, i + 1, "block"))
                in_block = False
            i += 1
            continue
        if ch == "#":
            if i + 1 < n and normalized[i + 1] == "#":
                end = normalized.find("\n", i)
                if end < 0:
                    end = n
                comments.append(CommentSpan(i, end, "line"))
                i = end
                continue
            in_block = True
            block_start = i
            i += 1
            continue
        if ch in "\"'":
            quote = ch
            if normalized.startswith(quote * 3, i):
                # Aster §27d–§27f: triple-quoted strings may span lines and use
                # the same backslash escapes as ordinary string literals.  They
                # must be opaque to header/comment scanning across every
                # physical line they cover, so a '#' in their body is data.
                i += 3
                while i < n:
                    if normalized[i] == "\\":
                        i += 2
                        continue
                    if normalized.startswith(quote * 3, i):
                        i += 3
                        break
                    i += 1
                continue
            i += 1
            while i < n and normalized[i] != "\n":
                if normalized[i] == "\\":
                    i += 2
                    continue
                if normalized[i] == quote:
                    i += 1
                    break
                i += 1
            continue
        i += 1

    if in_block:
        comments.append(CommentSpan(block_start, n, "block", closed=False))
        return tuple(headers), tuple(comments), block_start
    return tuple(headers), tuple(comments), None


def header_spans(text: str) -> tuple[HeaderSpan, ...]:
    """Return valid C/X mode headers, ignoring strings and block comments."""
    spans = scan_layout(text)[0]
    if text.startswith("\ufeff"):
        spans = tuple(
            HeaderSpan(s.start + 1, s.end + 1, s.kind, s.line) for s in spans
        )
    return spans


def comment_spans(text: str) -> tuple[CommentSpan, ...]:
    """Return comment spans for the editor, including an unclosed block."""
    spans = scan_layout(text)[1]
    if text.startswith("\ufeff"):
        spans = tuple(
            CommentSpan(s.start + 1, s.end + 1, s.kind, s.closed) for s in spans
        )
    return spans


def inspect_source(text: str) -> SourceMode:
    """Return the mode and matching physical line numbers (1-based)."""
    spans = header_spans(text)
    c_lines = tuple(span.line for span in spans if span.kind == "include")
    x_lines = tuple(span.line for span in spans if span.kind == "xiflook")
    # X compilation never accepts a C header in X-0.1.3.
    name = HEADED if x_lines else HEADLESS
    # HeaderSpan offsets include a leading BOM when one is present (the editor
    # also uses original-text offsets).  Keep the BOM here while normalizing
    # newlines so slicing can never shift the library name by one character.
    aligned = text.replace("\r\n", "\n").replace("\r", "\n")
    libraries: list[str] = []
    for span in spans:
        if span.kind != "xiflook":
            continue
        raw = aligned[span.start:span.end]
        inner = raw[raw.index("<") + 1:raw.rindex(">")].strip()
        requested = ([p.strip() for p in re.split(r"[,，;；]", inner)
                      if p.strip()] if inner else ["astdio.xh"])
        for item in requested:
            if item not in libraries:
                libraries.append(item)
    if "astdio.xh" not in libraries:
        libraries.insert(0, "astdio.xh")
    return SourceMode(name, c_lines, x_lines, tuple(libraries))


def detect_mode(text: str) -> str:
    """Return ``headed`` only for an X header; C headers are not X mode."""
    return inspect_source(text).name
