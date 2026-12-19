"""Line-preserving lexer for X v0.1.1 headed/headless source files.

Spaces are significant for indentation; tabs are rejected.  Newlines are kept
as physical-line records so every diagnostic can point at a source line and
column.  Both ASCII and the full-width punctuation used in X examples work.
"""
from __future__ import annotations

from xcf.diagnostics import SourceSpan, error

from .tokens import LexedLine, Token

_PUNCT = {
    "(": "LPAREN", "（": "LPAREN",
    ")": "RPAREN", "）": "RPAREN",
    ":": "COLON", "：": "COLON",
    ",": "COMMA", "，": "COMMA",
    "/": "SLASH", "*": "STAR", "%": "PERCENT",
    "+": "PLUS", "-": "MINUS", "=": "ASSIGN",
    "<": "LT", ">": "GT",
}
_ESCAPES = {"n": "\n", "r": "\r", "t": "\t", "\\": "\\", "'": "'", '"': '"'}
_IDENT_START = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_")
_IDENT_REST = _IDENT_START | set("0123456789")
_DIGITS = set("0123456789")


class Lexer:
    def __init__(self, text: str, source: str = "<memory>") -> None:
        self.text = text
        self.source = source

    def lex(self) -> tuple[LexedLine, ...]:
        normalized = self.text.replace("\r\n", "\n").replace("\r", "\n")
        if normalized.startswith("\ufeff"):
            normalized = normalized[1:]
        return tuple(
            self._lex_line(raw, number)
            for number, raw in enumerate(normalized.split("\n"), start=1)
        )

    def _lex_line(self, raw: str, line_no: int) -> LexedLine:
        indent = 0
        while indent < len(raw) and raw[indent] in " \t":
            if raw[indent] == "\t":
                raise error(
                    "XV1003", "X v0.1.1 只接受空格缩进，不接受制表符",
                    SourceSpan(self.source, line_no, indent + 1),
                )
            indent += 1
        tokens: list[Token] = []
        i = indent
        n = len(raw)
        while i < n:
            ch = raw[i]
            col = i + 1
            span = SourceSpan(self.source, line_no, col)
            if ch == " ":
                i += 1
                continue
            if ch == "\t":
                raise error(
                    "XV1003", "X v0.1.1 只接受空格缩进与分隔，不接受制表符", span
                )
            if ch == "#":
                break
            # X examples use the two-character ellipsis "……".  Accept the
            # ASCII three-dot spelling too; both lower to the same token.
            if raw.startswith("……", i):
                tokens.append(Token("ELLIPSIS", "……", span)); i += 2; continue
            if raw.startswith("...", i):
                tokens.append(Token("ELLIPSIS", "...", span)); i += 3; continue
            if raw.startswith("==", i):
                tokens.append(Token("EQ", "==", span)); i += 2; continue
            if raw.startswith("!=", i):
                tokens.append(Token("NE", "!=", span)); i += 2; continue
            if raw.startswith("<=", i):
                tokens.append(Token("LE", "<=", span)); i += 2; continue
            if raw.startswith(">=", i):
                tokens.append(Token("GE", ">=", span)); i += 2; continue
            if ch in _PUNCT:
                tokens.append(Token(_PUNCT[ch], ch, span)); i += 1; continue
            if ch in "\"'":
                token, i = self._string(raw, i, line_no)
                tokens.append(token)
                continue
            if ch in _DIGITS:
                start = i
                while i < n and raw[i] in _DIGITS:
                    i += 1
                tokens.append(Token("INT", raw[start:i], span))
                continue
            if ch in _IDENT_START:
                start = i
                i += 1
                while i < n and raw[i] in _IDENT_REST:
                    i += 1
                tokens.append(Token("IDENT", raw[start:i], span))
                continue
            raise error("XV1001", f"X v0.1.1 不认识的字符 {ch!r}", span)
        eof_span = SourceSpan(self.source, line_no, n + 1)
        tokens.append(Token("EOF", "", eof_span))
        return LexedLine(line_no, raw, indent, tuple(tokens))

    def _string(self, raw: str, start: int, line_no: int) -> tuple[Token, int]:
        quote = raw[start]
        span = SourceSpan(self.source, line_no, start + 1)
        if raw.startswith(quote * 3, start):
            raise error("XV1002", "X v0.1.1 只接纳单行单/双引号 str；三引号文本尚未接线", span)
        i = start + 1
        n = len(raw)
        value: list[str] = []
        while i < n:
            ch = raw[i]
            if ch == quote:
                return Token("STR", "".join(value), span), i + 1
            if ch == "\\":
                escape_col = i + 1
                i += 1
                if i >= n:
                    raise error("XV1002", "str 末尾的反斜杠未完成转义", span)
                esc = raw[i]
                if esc == "u":
                    digits = raw[i + 1 : i + 5]
                    if len(digits) != 4 or any(c not in "0123456789abcdefABCDEF" for c in digits):
                        raise error(
                            "XV1002", "str 的 \\u 转义须为四位十六进制",
                            SourceSpan(self.source, line_no, escape_col),
                        )
                    codepoint = int(digits, 16)
                    if 0xD800 <= codepoint <= 0xDFFF:
                        raise error(
                            "XV1002", "str 的 \\u 转义不能是孤立代理项；请直接写 Unicode 字符",
                            SourceSpan(self.source, line_no, escape_col),
                        )
                    value.append(chr(codepoint))
                    i += 5
                    continue
                if esc not in _ESCAPES:
                    raise error(
                        "XV1002",
                        f"X v0.1.1 的 str 不认识转义 \\{esc}（支持 \\\\ \\' \\\" \\n \\r \\t \\uXXXX）",
                        SourceSpan(self.source, line_no, escape_col),
                    )
                value.append(_ESCAPES[esc]); i += 1; continue
            value.append(ch); i += 1
        raise error("XV1002", "str 字面量没有在本行内以匹配引号结束", span)


def lex(text: str, source: str = "<memory>") -> tuple[LexedLine, ...]:
    return Lexer(text, source).lex()
