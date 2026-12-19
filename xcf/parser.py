"""Recursive-descent parser for the XCF-0 headed surface subset.

Parsing is deliberately independent from name/type/range checks.  For example,
an unknown function call or an out-of-range integer is a syntactically well
formed AST and is rejected by the analyzer instead.
"""
from __future__ import annotations

from .ast import (
    CheckedAdd,
    FunctionDef,
    IntCall,
    IntExpr,
    IntLiteral,
    NameRef,
    PrintStmt,
    Program,
    RestTail,
    StrConcat,
    StrExpr,
    StrFromInt,
    StrLiteral,
    SumReturn,
    UiStmt,
    ValueExpr,
)
from .diagnostics import SourceSpan, error
from .lexer import Lexer
from .tokens import LexedLine, Token


class Parser:
    def __init__(self, text: str, source: str = "<memory>") -> None:
        self.source = source
        self.lines: tuple[LexedLine, ...] = Lexer(text, source).lex()

    def _skip_noise(self, i: int) -> int:
        while i < len(self.lines) and self.lines[i].blank and not self._header_at(i):
            i += 1
        return i

    def _header_at(self, i: int) -> bool:
        return i < len(self.lines) and self.lines[i].raw.strip().startswith("#x")

    def parse(self) -> Program:
        i = self._skip_noise(0)
        if self._header_at(i):
            line = self.lines[i]
            header = line.raw.strip()
            if header != "#x headed":
                raise error(
                    "XCF2003", "XCF-0 只接受可选的有头标头 #x headed；其他模式尚未接线",
                    SourceSpan(self.source, line.number, 1),
                )
            i += 1

        functions: list[FunctionDef] = []
        statements: list[PrintStmt | UiStmt] = []
        while True:
            i = self._skip_noise(i)
            if i >= len(self.lines):
                break
            line = self.lines[i]
            if line.indent != 0:
                raise error(
                    "XCF2005", "顶层只允许 dif 定义、printif 或 uibox，不能有意外缩进",
                    SourceSpan(self.source, line.number, 1),
                )
            tokens = line.tokens
            first = tokens[0]
            if first.kind != "IDENT":
                raise error(
                    "XCF2001", "顶层只支持 dif 函数定义、printif 与 uibox 语句", first.span
                )
            if first.value == "dif":
                fn, i = self._parse_function(i)
                functions.append(fn)
            elif first.value == "printif":
                statements.append(self._parse_printif(tokens))
                i += 1
            elif first.value == "uibox":
                statements.append(self._parse_uibox(tokens))
                i += 1
            else:
                raise error(
                    "XCF2001", "顶层只支持 dif 函数定义、printif 与 uibox 语句", first.span
                )
        if not functions and not statements:
            raise error(
                "XCF2002", "XCF 源程序为空：至少需要一条顶层语句（printif/uibox）或函数定义",
                SourceSpan(self.source, 1, 1),
            )
        return Program(tuple(functions), tuple(statements), self.source)

    # ---- token helpers ---------------------------------------------------

    def _expect(self, tokens: tuple[Token, ...], i: int, kind: str, message: str) -> Token:
        token = tokens[i] if i < len(tokens) else tokens[-1]
        if token.kind != kind:
            hint = f"（遇到 {token.value!r}）" if token.kind != "EOF" else "（已到行尾）"
            raise error("XCF2001", message + hint, token.span)
        return token

    def _parse_literal(self, tokens: tuple[Token, ...], i: int) -> tuple[IntLiteral, int] | None:
        token = tokens[i] if i < len(tokens) else tokens[-1]
        if token.kind == "INT":
            return IntLiteral(int(token.value), token.span), i + 1
        if token.kind == "MINUS":
            number = tokens[i + 1] if i + 1 < len(tokens) else tokens[-1]
            if number.kind != "INT":
                raise error("XCF2013", "负号后须直接跟十进制整数字面量", token.span)
            return IntLiteral(-int(number.value), token.span), i + 2
        return None

    def _parse_int_expr(self, tokens: tuple[Token, ...], i: int) -> tuple[IntExpr, int]:
        literal = self._parse_literal(tokens, i)
        if literal is not None:
            return literal
        token = tokens[i] if i < len(tokens) else tokens[-1]
        if token.kind != "IDENT":
            raise error("XCF2013", "这里需要有界 int 字面量、变量或函数调用", token.span)
        name = token.value
        self._expect(tokens, i + 1, "LPAREN", f"{name} 后须有 ( 开始实参表")
        args: list[IntExpr] = []
        j = i + 2
        if j < len(tokens) and tokens[j].kind == "RPAREN":
            j += 1
        else:
            while True:
                arg, j = self._parse_int_expr(tokens, j)
                args.append(arg)
                if j < len(tokens) and tokens[j].kind == "COMMA":
                    j += 1
                    continue
                break
            self._expect(tokens, j, "RPAREN", f"{name}(...) 缺少右括号")
            j += 1
        return IntCall(name, tuple(args), token.span), j

    def _parse_string_atom(self, tokens: tuple[Token, ...], i: int) -> tuple[StrExpr, int]:
        token = tokens[i] if i < len(tokens) else tokens[-1]
        if token.kind == "STR":
            return StrLiteral(token.value, token.span), i + 1
        if token.kind == "IDENT" and token.value == "str":
            self._expect(tokens, i + 1, "LPAREN", "str 后须有 (")
            inner, j = self._parse_int_expr(tokens, i + 2)
            self._expect(tokens, j, "RPAREN", "str(...) 缺少右括号")
            return StrFromInt(inner, token.span), j + 1
        if token.kind == "LPAREN":
            inner, j = self._parse_string_expr(tokens, i + 1)
            self._expect(tokens, j, "RPAREN", "文本表达式缺少右括号")
            return inner, j + 1
        raise error(
            "XCF2026", "这里需要 str 字面量、str(int) 结果或括号内文本拼接", token.span
        )

    def _parse_string_expr(self, tokens: tuple[Token, ...], i: int) -> tuple[StrExpr, int]:
        first, j = self._parse_string_atom(tokens, i)
        parts: list[StrExpr] = [first]
        while j < len(tokens) and tokens[j].kind == "PLUS":
            part, j = self._parse_string_atom(tokens, j + 1)
            parts.append(part)
        if len(parts) == 1:
            return first, j
        return StrConcat(tuple(parts), parts[0].span), j

    def _finish_call(self, tokens: tuple[Token, ...], name: str) -> tuple[tuple[IntExpr, ...], int]:
        i = 1
        self._expect(tokens, i, "LPAREN", f"{name} 后须有 (")
        i += 1
        if i < len(tokens) and tokens[i].kind == "RPAREN":
            return (), i + 1
        args: list[IntExpr] = []
        while True:
            arg, i = self._parse_int_expr(tokens, i)
            args.append(arg)
            if i < len(tokens) and tokens[i].kind == "COMMA":
                i += 1
                continue
            self._expect(tokens, i, "RPAREN", f"{name}(...) 缺少右括号")
            return tuple(args), i + 1

    def _parse_printif(self, tokens: tuple[Token, ...]) -> PrintStmt:
        first = tokens[0]
        self._expect(tokens, 1, "LPAREN", "printif 后须有 (")
        start = tokens[2] if len(tokens) > 2 else tokens[-1]
        value: ValueExpr
        if start.kind in {"STR", "LPAREN"} or (start.kind == "IDENT" and start.value == "str"):
            value, j = self._parse_string_expr(tokens, 2)
        else:
            value, j = self._parse_int_expr(tokens, 2)
        self._expect(tokens, j, "RPAREN", "printif(...) 缺少右括号")
        self._expect(tokens, j + 1, "EOF", "printif(...) 后不能再跟内容")
        return PrintStmt(value, first.span)

    def _parse_uibox(self, tokens: tuple[Token, ...]) -> UiStmt:
        first = tokens[0]
        self._expect(tokens, 1, "LPAREN", "uibox 后须有 (")
        title, j = self._parse_string_expr(tokens, 2)
        self._expect(tokens, j, "COMMA", "uibox 的标题与正文之间须有 ,")
        body, j = self._parse_string_expr(tokens, j + 1)
        self._expect(tokens, j, "RPAREN", "uibox(...) 缺少右括号")
        self._expect(tokens, j + 1, "EOF", "uibox(...) 后不能再跟内容")
        return UiStmt(title, body, first.span)

    # ---- declarations ----------------------------------------------------

    def _parse_sum_atom(self, tokens: tuple[Token, ...], i: int) -> tuple[IntExpr, int]:
        token = tokens[i] if i < len(tokens) else tokens[-1]
        if token.kind == "ELLIPSIS":
            return RestTail(token.span), i + 1
        literal = self._parse_literal(tokens, i)
        if literal is not None:
            return literal
        if token.kind == "IDENT":
            if i + 1 < len(tokens) and tokens[i + 1].kind == "LPAREN":
                return self._parse_int_expr(tokens, i)
            return NameRef(token.value, token.span), i + 1
        raise error("XCF2022", "函数体右侧目前只支持 a+b+…… 形式的求和项", token.span)

    def _parse_sum(self, tokens: tuple[Token, ...], i: int) -> tuple[IntExpr, int]:
        left, i = self._parse_sum_atom(tokens, i)
        while i < len(tokens) and tokens[i].kind == "PLUS":
            right, i = self._parse_sum_atom(tokens, i + 1)
            left = CheckedAdd(left, right, left.span)
        return left, i

    def _parse_function(self, line_index: int) -> tuple[FunctionDef, int]:
        line = self.lines[line_index]
        tokens = line.tokens
        first = tokens[0]
        name_tok = self._expect(tokens, 1, "IDENT", "dif 后缺少函数名")
        self._expect(tokens, 2, "LPAREN", "函数名后须有 ( 开始参数类型")
        j = 3
        types: list[str] = []
        type_tok = self._expect(tokens, j, "IDENT", "括号里须先写参数类型")
        types.append(type_tok.value)
        j += 1
        while j < len(tokens) and tokens[j].kind == "SLASH":
            j += 1
            type_tok = self._expect(tokens, j, "IDENT", "/ 后缺少参数类型")
            types.append(type_tok.value)
            j += 1
        variadic = j < len(tokens) and tokens[j].kind == "ELLIPSIS"
        if variadic:
            j += 1
        self._expect(tokens, j, "RPAREN", "dif 参数类型列表缺少右括号")
        self._expect(tokens, j + 1, "COLON", "dif 头部末尾须有 :")
        self._expect(tokens, j + 2, "EOF", "dif 头部以 : 结束，函数体须另起缩进行")

        i = line_index + 1
        i = self._skip_noise(i)
        if i >= len(self.lines):
            raise error("XCF2024", f"dif {name_tok.value} 缺少缩进函数体", first.span)
        body_line = self.lines[i]
        if body_line.indent == 0:
            raise error(
                "XCF2024", f"dif {name_tok.value} 的函数体须缩进",
                SourceSpan(self.source, body_line.number, 1),
            )
        bt = body_line.tokens
        target = self._expect(bt, 0, "IDENT", "函数体须以目标名和 = 开头")
        self._expect(bt, 1, "ASSIGN", "函数体目前只支持 名称=表达式")
        expression, end = self._parse_sum(bt, 2)
        self._expect(bt, end, "EOF", "函数体行末有多余记号")
        body_stmt = SumReturn(target.value, expression, target.span)

        j = i + 1
        while j < len(self.lines):
            nxt = self.lines[j]
            if nxt.blank:
                j += 1
                continue
            if nxt.indent > 0:
                raise error(
                    "XCF2023", "XCF-0 的当前切片每个 dif 只支持一行求和函数体；暂不接纳更多语句",
                    SourceSpan(self.source, nxt.number, 1),
                )
            break

        fn = FunctionDef(
            name=name_tok.value,
            parameter_types=tuple(types),
            variadic=variadic,
            body=(body_stmt,),
            span=first.span,
        )
        return fn, i + 1


def parse_text(text: str, source: str = "<memory>") -> Program:
    return Parser(text, source).parse()
