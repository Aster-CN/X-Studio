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


def inspect_source(text: str) -> SourceMode:
    """Return the mode and matching physical line numbers (1-based)."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    c_lines: list[int] = []
    x_lines: list[int] = []
    for number, raw in enumerate(normalized.split("\n"), start=1):
        # build_file/load_path already decode UTF-8-SIG; accepting a leading
        # BOM here also covers direct Compiler.frontend callers.
        if number == 1 and raw.startswith("\ufeff"):
            raw = raw[1:]
        match = _HEADER.match(raw)
        if match is None:
            continue
        if match.group("kind") == "include":
            c_lines.append(number)
        else:
            x_lines.append(number)
    name = HEADED if (c_lines or x_lines) else HEADLESS
    return SourceMode(name, tuple(c_lines), tuple(x_lines))


def detect_mode(text: str) -> str:
    """Return ``headed`` if a C/X header is used, otherwise ``headless``."""
    return inspect_source(text).name
