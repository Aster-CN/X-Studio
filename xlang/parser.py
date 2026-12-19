"""Indentation-aware recursive-descent parser for X v0.1.0 headed source.

The v0.1.0 surface implements the old already-approved bounded-sum ``dif``
form plus script variables, integer expressions, ``ifs/elif/else``, ``while``,
``printif`` and the prototype ``uibox``.  New syntax choices are explicitly
engineered for this release and are not presented as frozen Aster grammar.
"""
from __future__ import annotations

from .ast import (
    Assignment,
    BinaryOp,
    Call,
    Compare,
    Expr,
    IfStmt,
    IntLiteral,
    PrintStmt,
    Program,
    RestTail,
    StrLiteral,
    Stmt,
    SumFunction,
    UiStmt,
    UnaryNeg,
    VarRef,
    WhileStmt,
)
from xcf.diagnostics import SourceSpan, error

from .lexer import Lexer
from .tokens import LexedLine, Token

_COMPARE_KINDS = frozenset({"EQ", "NE", "LT", "LE", "GT", "GE"})
_KEYWORDS = frozenset({
    "dif", "printif", "int", "if", "ifs", "elif", "else", "for", "while",
    "wlier", "ste", "str", "list", "scunif", "ifinput", "andifs", "loint",
    "fulaot", "fulaots", "falot", "float", "floats", "dabou", "afts",
    "ifos", "rootos", "rtos", "return", "ruturn", "rututn", "uibox",
})


class Parser:
    def __init__(self, text: str, source: str = "<memory>") -> None:
        self.source = source
        self.lines: tuple[LexedLine, ...] = Lexer(text, source).lex()

    def _skip_noise(self, i: int) -> int:
        while i < len(self.lines) and self.lines[i].blank:
            i += 1
        return i

    def _header_at(self, i: int) -> bool:
        return i < len(self.lines) and self.lines[i].raw.strip().startswith("#x")

    def parse(self) -> Program:
        i = 0
        while i < len(self.lines) and self.lines[i].blank and not self._header_at(i):
            i += 1
        if self._header_at(i):
            line = self.lines[i]
            if line.raw.strip() != "#x headed":
                raise error(
                    "XV2003", "X v0.1.0 只接受可选的有头标头 #x headed；无头模式尚未接线",
                    SourceSpan(self.source, line.number, 1),
                )
            i += 1

        functions: list[SumFunction] = []
        statements: list[Stmt] = []
        while True:
            i = self._skip_noise(i)
            if i >= len(self.lines):
                break
            line = self.lines[i]
            if line.indent != 0:
                raise error(
                    "XV2005", "顶层语句或 dif 不能有意外缩进",
                    SourceSpan(self.source, line.number, 1),
                )
            first = line.tokens[0]
            if first.kind == "IDENT" and first.value == "dif":
                fn, i = self._parse_sum_function(i)
                functions.append(fn)
            else:
                stmt, i = self._parse_statement(i, 0)
                statements.append(stmt)
        if not functions and not statements:
            raise error(
                "XV2002", "X 源程序为空：至少需要一条顶层语句或 dif 定义",
                SourceSpan(self.source, 1, 1),
            )
        return Program(tuple(functions), tuple(statements), self.source)

    # ---- small token helpers ---------------------------------------------

    def _expect(self, tokens: tuple[Token, ...], i: int, kind: str, message: str) -> Token:
        token = tokens[i] if i < len(tokens) else tokens[-1]
        if token.kind != kind:
            hint = f"（遇到 {token.value!r}）" if token.kind != "EOF" else "（已到行尾）"
            raise error("XV2001", message + hint, token.span)
        return token

    def _parse_literal(self, tokens: tuple[Token, ...], i: int) -> tuple[IntLiteral, int] | None:
        token = tokens[i] if i < len(tokens) else tokens[-1]
        if token.kind == "INT":
            return IntLiteral(int(token.value), token.span), i + 1
        if token.kind == "MINUS":
            number = tokens[i + 1] if i + 1 < len(tokens) else tokens[-1]
            if number.kind != "INT":
                return None
            return IntLiteral(-int(number.value), token.span), i + 2
        return None

    # ---- expressions -------------------------------------------------------

    def _parse_expr(self, tokens: tuple[Token, ...], i: int) -> tuple[Expr, int]:
        return self._parse_additive(tokens, i)

    def _parse_additive(self, tokens: tuple[Token, ...], i: int) -> tuple[Expr, int]:
        left, i = self._parse_multiplicative(tokens, i)
        while i < len(tokens) and tokens[i].kind in {"PLUS", "MINUS"}:
            op = tokens[i].value
            right, i = self._parse_multiplicative(tokens, i + 1)
            left = BinaryOp(op, left, right, left.span)
        return left, i

    def _parse_multiplicative(self, tokens: tuple[Token, ...], i: int) -> tuple[Expr, int]:
        left, i = self._parse_unary(tokens, i)
        while i < len(tokens) and tokens[i].kind in {"STAR", "SLASH", "PERCENT"}:
            op = tokens[i].value
            right, i = self._parse_unary(tokens, i + 1)
            left = BinaryOp(op, left, right, left.span)
        return left, i

    def _parse_unary(self, tokens: tuple[Token, ...], i: int) -> tuple[Expr, int]:
        token = tokens[i] if i < len(tokens) else tokens[-1]
        if token.kind == "MINUS":
            operand, j = self._parse_unary(tokens, i + 1)
            return UnaryNeg(operand, token.span), j
        return self._parse_primary(tokens, i)

    def _parse_primary(self, tokens: tuple[Token, ...], i: int) -> tuple[Expr, int]:
        token = tokens[i] if i < len(tokens) else tokens[-1]
        if token.kind == "INT":
            return IntLiteral(int(token.value), token.span), i + 1
        if token.kind == "STR":
            return StrLiteral(token.value, token.span), i + 1
        if token.kind == "LPAREN":
            inner, j = self._parse_expr(tokens, i + 1)
            self._expect(tokens, j, "RPAREN", "括号表达式缺少右括号")
            return inner, j + 1
        if token.kind == "IDENT":
            if i + 1 < len(tokens) and tokens[i + 1].kind == "LPAREN":
                j = i + 2
                args: list[Expr] = []
                if j < len(tokens) and tokens[j].kind == "RPAREN":
                    j += 1
                else:
                    while True:
                        arg, j = self._parse_expr(tokens, j)
                        args.append(arg)
                        if j < len(tokens) and tokens[j].kind == "COMMA":
                            j += 1
                            continue
                        break
                    self._expect(tokens, j, "RPAREN", f"{token.value}(...) 缺少右括号")
                    j += 1
                return Call(token.value, tuple(args), token.span), j
            return VarRef(token.value, token.span), i + 1
        raise error(
            "XV2013",
            "这里需要 int/str 字面量、变量、函数调用或括号表达式",
            token.span,
        )

    def _parse_condition(self, tokens: tuple[Token, ...], i: int) -> tuple[Compare, int]:
        left, i = self._parse_expr(tokens, i)
        token = tokens[i] if i < len(tokens) else tokens[-1]
        if token.kind not in _COMPARE_KINDS:
            raise error(
                "XV2020", "ifs/while 的条件需要一个比较运算符（== != < <= > >=）", token.span
            )
        right, i = self._parse_expr(tokens, i + 1)
        return Compare(token.value, left, right, left.span), i

    def _parse_printif(self, tokens: tuple[Token, ...]) -> PrintStmt:
        first = tokens[0]
        self._expect(tokens, 1, "LPAREN", "printif 后须有 (")
        value, j = self._parse_expr(tokens, 2)
        self._expect(tokens, j, "RPAREN", "printif(...) 缺少右括号")
        self._expect(tokens, j + 1, "EOF", "printif(...) 后不能再跟内容")
        return PrintStmt(value, first.span)

    def _parse_uibox(self, tokens: tuple[Token, ...]) -> UiStmt:
        first = tokens[0]
        self._expect(tokens, 1, "LPAREN", "uibox 后须有 (")
        title, j = self._parse_expr(tokens, 2)
        self._expect(tokens, j, "COMMA", "uibox 的标题与正文之间须有 ,")
        body, j = self._parse_expr(tokens, j + 1)
        self._expect(tokens, j, "RPAREN", "uibox(...) 缺少右括号")
        self._expect(tokens, j + 1, "EOF", "uibox(...) 后不能再跟内容")
        return UiStmt(title, body, first.span)

    # ---- statements and blocks --------------------------------------------

    def _parse_suite(
        self, i: int, parent_indent: int, owner_span: SourceSpan
    ) -> tuple[tuple[Stmt, ...], int]:
        i = self._skip_noise(i)
        if i >= len(self.lines) or self.lines[i].indent <= parent_indent:
            raise error("XV2024", "ifs/while 后缺少缩进语句块", owner_span)
        block_indent = self.lines[i].indent
        statements: list[Stmt] = []
        while True:
            i = self._skip_noise(i)
            if i >= len(self.lines) or self.lines[i].indent < block_indent:
                break
            line = self.lines[i]
            if line.indent > block_indent:
                raise error(
                    "XV2005", "这一行比所属语句块多缩进了一层，缺少对应的控制语句",
                    SourceSpan(self.source, line.number, 1),
                )
            stmt, i = self._parse_statement(i, block_indent)
            statements.append(stmt)
        return tuple(statements), i

    def _parse_if(self, line_index: int, indent: int) -> tuple[IfStmt, int]:
        line = self.lines[line_index]
        first = line.tokens[0]
        condition, j = self._parse_condition(line.tokens, 1)
        self._expect(line.tokens, j, "COLON", "ifs 条件末尾须有 :")
        self._expect(line.tokens, j + 1, "EOF", "ifs 条件行末有多余记号")
        body, i = self._parse_suite(line_index + 1, indent, first.span)
        branches: list[tuple[Compare, tuple[Stmt, ...]]] = [(condition, body)]

        while True:
            k = self._skip_noise(i)
            if k >= len(self.lines) or self.lines[k].indent != indent:
                break
            branch_line = self.lines[k]
            branch_tokens = branch_line.tokens
            head = branch_tokens[0]
            if head.kind != "IDENT" or head.value != "elif":
                break
            cond, j = self._parse_condition(branch_tokens, 1)
            self._expect(branch_tokens, j, "COLON", "elif 条件末尾须有 :")
            self._expect(branch_tokens, j + 1, "EOF", "elif 条件行末有多余记号")
            branch_body, i = self._parse_suite(k + 1, indent, head.span)
            branches.append((cond, branch_body))

        else_body: tuple[Stmt, ...] = ()
        k = self._skip_noise(i)
        if k < len(self.lines) and self.lines[k].indent == indent:
            else_line = self.lines[k]
            et = else_line.tokens
            if et[0].kind == "IDENT" and et[0].value == "else":
                self._expect(et, 1, "COLON", "else 后面须直接跟 :")
                self._expect(et, 2, "EOF", "else: 后不能再跟条件或其它记号")
                else_body, i = self._parse_suite(k + 1, indent, et[0].span)
        return IfStmt(tuple(branches), else_body, first.span), i

    def _parse_while(self, line_index: int, indent: int) -> tuple[WhileStmt, int]:
        line = self.lines[line_index]
        first = line.tokens[0]
        condition, j = self._parse_condition(line.tokens, 1)
        self._expect(line.tokens, j, "COLON", "while 条件末尾须有 :")
        self._expect(line.tokens, j + 1, "EOF", "while 条件行末有多余记号")
        body, i = self._parse_suite(line_index + 1, indent, first.span)
        return WhileStmt(condition, body, first.span), i

    def _parse_statement(self, line_index: int, indent: int) -> tuple[Stmt, int]:
        line = self.lines[line_index]
        if line.indent != indent:
            raise error(
                "XV2005", "语句缩进与所属块不一致",
                SourceSpan(self.source, line.number, 1),
            )
        tokens = line.tokens
        first = tokens[0]
        if first.kind != "IDENT":
            raise error("XV2001", "这里需要 X 语句", first.span)
        word = first.value
        if word in {"ifs", "if"}:
            return self._parse_if(line_index, indent)
        if word == "while":
            return self._parse_while(line_index, indent)
        if word in {"elif", "else"}:
            raise error("XV2021", f"{word} 前面没有同一缩进级别的 ifs", first.span)
        if word == "dif":
            raise error("XV2022", "dif 只能在顶层定义，不能写在语句块里", first.span)
        if word == "printif":
            return self._parse_printif(tokens), line_index + 1
        if word == "uibox":
            return self._parse_uibox(tokens), line_index + 1
        if len(tokens) > 1 and tokens[1].kind == "ASSIGN":
            expression, j = self._parse_expr(tokens, 2)
            self._expect(tokens, j, "EOF", "赋值语句行末有多余记号")
            return Assignment(first.value, expression, first.span), line_index + 1
        raise error(
            "XV2001",
            "这条语句尚不支持；v0.1.0 支持赋值、ifs/elif/else、while、printif、uibox 与旧求和 dif",
            first.span,
        )

    # ---- legacy bounded-sum functions --------------------------------------

    def _parse_sum_atom(self, tokens: tuple[Token, ...], i: int) -> tuple[Expr, int]:
        token = tokens[i] if i < len(tokens) else tokens[-1]
        if token.kind == "ELLIPSIS":
            return RestTail(token.span), i + 1
        literal = self._parse_literal(tokens, i)
        if literal is not None:
            return literal
        if token.kind == "IDENT":
            if i + 1 < len(tokens) and tokens[i + 1].kind == "LPAREN":
                return self._parse_primary(tokens, i)
            return VarRef(token.value, token.span), i + 1
        raise error("XV2022", "旧求和 dif 体须为 a+b+…… 形式的求和项", token.span)

    def _parse_sum_expr(self, tokens: tuple[Token, ...], i: int) -> tuple[Expr, int]:
        left, i = self._parse_sum_atom(tokens, i)
        while i < len(tokens) and tokens[i].kind == "PLUS":
            right, i = self._parse_sum_atom(tokens, i + 1)
            left = BinaryOp("+", left, right, left.span)
        return left, i

    def _parse_sum_function(self, line_index: int) -> tuple[SumFunction, int]:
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

        i = self._skip_noise(line_index + 1)
        if i >= len(self.lines) or self.lines[i].indent == 0:
            raise error("XV2024", f"dif {name_tok.value} 缺少缩进函数体", first.span)
        body_line = self.lines[i]
        bt = body_line.tokens
        target = self._expect(bt, 0, "IDENT", "函数体须以目标名和 = 开头")
        self._expect(bt, 1, "ASSIGN", "旧求和 dif 体须写成 函数名=a+b+……")
        expression, end = self._parse_sum_expr(bt, 2)
        self._expect(bt, end, "EOF", "函数体行末有多余记号")
        j = i + 1
        k = self._skip_noise(j)
        if k < len(self.lines) and self.lines[k].indent > 0:
            raise error(
                "XV2023", "v0.1.0 的 dif 仅接线旧有界求和形；一个函数只能有这一行返回式",
                SourceSpan(self.source, self.lines[k].number, 1),
            )
        fn = SumFunction(
            name=name_tok.value,
            parameter_types=tuple(types),
            variadic=variadic,
            target=target.value,
            expression=expression,
            span=first.span,
        )
        return fn, i + 1


def parse_text(text: str, source: str = "<memory>") -> Program:
    return Parser(text, source).parse()
