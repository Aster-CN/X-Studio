"""Indentation-aware recursive-descent parser for X v0.1.1 source in both modes.

Both modes share the currently wired minimal subset.  Source mode comes only
from the new C/X header rule in :mod:`xlang.modes`; historical ``#x`` markers
are ordinary line comments.
"""
from __future__ import annotations

from dataclasses import fields, is_dataclass
import math

from .ast import (
    AppendStmt,
    Assignment,
    BinaryOp,
    BoolLiteral,
    BreakStmt,
    Call,
    Compare,
    ContinueStmt,
    Expr,
    ExprStmt,
    FloatLiteral,
    ForStmt,
    IfStmt,
    IntLiteral,
    IndexAccess,
    IndexAssignment,
    ListLiteral,
    LinkStmt,
    LogicalOp,
    MemberAccess,
    PrintStmt,
    Program,
    RestTail,
    ReturnStmt,
    DifFunction,
    StrLiteral,
    Stmt,
    SumFunction,
    UiStmt,
    UnaryNeg,
    UnaryNot,
    VarRef,
    WhileStmt,
)
from xcf.diagnostics import SourceSpan, error

from .lexer import Lexer
from .modes import detect_mode, header_spans
from .basiclib import (
    DEFAULT_LIBRARY,
    SOURCE_LIBRARY_NAMES,
    ordered_source_libraries,
    read_astdio_source,
    read_source_library,
    resolve_libraries,
)
from .tokens import LexedLine, Token

_COMPARE_KINDS = frozenset({"EQ", "NE", "LT", "LE", "GT", "GE"})
_SQRT2_VALUE = math.sqrt(2.0)
_KEYWORDS = frozenset({
    "dif", "printif", "int", "if", "ifs", "elif", "else", "for", "while",
    "break", "continue",
    "wlier", "ste", "str", "list", "scunif", "ifinput", "andifs", "loint",
    "fulaot", "fulaots", "falot", "float", "floats", "double", "afts",
    "ifos", "rootos", "rtos", "return", "ruturn", "rututn", "uibox", "len",
    "and", "or", "not",
})


def _collect_call_names(value: object, names: set[str]) -> None:
    """Collect syntactic Call names from an AST subtree (for lazy prelude)."""
    if isinstance(value, Call):
        names.add(value.name)
    if is_dataclass(value):
        for field in fields(value):
            if field.name in {"span", "source"}:
                continue
            _collect_call_names(getattr(value, field.name), names)
    elif isinstance(value, (tuple, list)):
        for item in value:
            _collect_call_names(item, names)


class Parser:
    def __init__(
        self, text: str, source: str = "<memory>", *, load_astdio: bool = True
    ) -> None:
        self.source = source
        self.libraries = resolve_libraries(text, source)
        self.mode = detect_mode(text)
        self.lines: tuple[LexedLine, ...] = Lexer(text, source).lex()
        self._load_astdio = load_astdio

    def _skip_noise(self, i: int) -> int:
        while i < len(self.lines) and self.lines[i].blank:
            i += 1
        return i

    def parse(self) -> Program:
        try:
            program = self._parse_program()
            return self._load_source_libraries(program)
        except RecursionError:
            # Deeply nested parentheses or control blocks are user input, not
            # an interpreter crash.  Keep the public contract a single X
            # diagnostic instead of leaking Python's traceback.
            raise error(
                "XV2014",
                "表达式或控制块嵌套过深，超过解析器的安全递归上限；请简化嵌套或拆成多条语句",
                SourceSpan(self.source, 1, 1),
            ) from None

    def _load_source_libraries(self, program: Program) -> Program:
        """Prepend allow-listed X-source ``dif`` libraries to this program.

        The library is parsed by the same Parser in its own source file.  It
        may only contribute value functions, never top-level side effects or
        further includes in this first experiment.
        """
        library_functions: list[SumFunction | DifFunction] = []
        for name in ordered_source_libraries(self.libraries):
            if name not in SOURCE_LIBRARY_NAMES:
                continue
            path, text = read_source_library(name)
            for header in header_spans(text):
                raise error(
                    "XV1014",
                    f"实验 X 源库 {name} 暂不接收模式头或其他 #xiflook 引入；"
                    "只能包含 ##/#…# 注释与 dif 定义",
                    SourceSpan(str(path), header.line, 1),
                )
            library = Parser(text, str(path), load_astdio=False).parse()
            if library.statements:
                first = library.statements[0]
                raise error(
                    "XV1014",
                    f"实验 X 源库 {name} 只能含 dif 定义，不能含顶层可执行语句",
                    first.span,
                )
            for function in library.functions:
                if not isinstance(function, DifFunction):
                    raise error(
                        "XV1014",
                        f"实验 X 源库 {name} 只接收 dif 函数定义，不接收旧式求和函数体",
                        function.span,
                    )
                library_functions.append(function)
        astdio_functions: list[DifFunction] = []
        if self._load_astdio and DEFAULT_LIBRARY in self.libraries:
            ast_path, ast_text = read_astdio_source()
            for header in header_spans(ast_text):
                raise error(
                    "XV1014",
                    "基本库 astdio.xh 的源码层只接收 ##/#…# 注释与 dif 定义，不能含模式头",
                    SourceSpan(str(ast_path), header.line, 1),
                )
            default_library = Parser(ast_text, str(ast_path), load_astdio=False).parse()
            if default_library.statements:
                raise error(
                    "XV1014",
                    "基本库 astdio.xh 的源码层只接收 dif 定义，不能含顶层可执行语句",
                    default_library.statements[0].span,
                )
            for function in default_library.functions:
                if not isinstance(function, DifFunction):
                    raise error(
                        "XV1014",
                        "基本库 astdio.xh 的源码层只接收 dif 函数定义",
                        function.span,
                    )
                astdio_functions.append(function)
            # The default prelude is demand-loaded: unrelated programs keep
            # exactly their own functions.  Calls made by other imported
            # source libraries also participate in the closure.
            wanted: set[str] = set()
            _collect_call_names(program, wanted)
            for function in library_functions:
                _collect_call_names(function, wanted)
            selected: set[str] = set()
            changed = True
            while changed:
                changed = False
                for function in astdio_functions:
                    if function.name in wanted and function.name not in selected:
                        selected.add(function.name)
                        _collect_call_names(function, wanted)
                        changed = True
            astdio_functions = [
                function for function in astdio_functions if function.name in selected
            ]
        library_functions = astdio_functions + library_functions
        if not library_functions:
            return program
        return Program(
            tuple(library_functions) + program.functions,
            program.statements,
            program.source,
            program.mode,
        )

    def _parse_program(self) -> Program:
        i = 0
        functions: list[SumFunction | DifFunction] = []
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
        return Program(tuple(functions), tuple(statements), self.source, self.mode)

    # ---- small token helpers ---------------------------------------------

    def _int_literal_value(self, token: Token) -> int:
        # Python limits decimal-to-int conversion to 4300 digits by default
        # (and counts leading zeroes too).  Do the range check on the token
        # first so any oversized user literal becomes XV3101, not ValueError.
        digits = token.value.lstrip("0") or "0"
        # loint(...) is the explicit wide-literal constructor and admits up
        # to |±2^64| (20 decimal digits).  Ordinary positions are still
        # range-checked by sema (int vs loint), so the parser must preserve
        # those values rather than rejecting them too early.
        if len(digits) > 20:
            raise error(
                "XV3101",
                "int 字面量位数过多，超出本语法代有界 int 范围；请改用 loint(...)、"
                "显式类型转换或拆成算术表达式",
                token.span,
            )
        return int(digits)

    def _expect(self, tokens: tuple[Token, ...], i: int, kind: str, message: str) -> Token:
        token = tokens[i] if i < len(tokens) else tokens[-1]
        if token.kind != kind:
            hint = f"（遇到 {token.value!r}）" if token.kind != "EOF" else "（已到行尾）"
            raise error("XV2001", message + hint, token.span)
        return token

    def _parse_literal(self, tokens: tuple[Token, ...], i: int) -> tuple[IntLiteral, int] | None:
        token = tokens[i] if i < len(tokens) else tokens[-1]
        if token.kind == "INT":
            return IntLiteral(self._int_literal_value(token), token.span), i + 1
        if token.kind == "FLOAT":
            return FloatLiteral(float(token.value), token.span), i + 1
        if token.kind == "SQRT2":
            # Keep the binary64 sqrt(2) here: binary32 narrowing is done by
            # the default float type/backend, while explicit floats(^//) and
            # double(^//) preserve this binary64 precision (Aster §89).
            return FloatLiteral(_SQRT2_VALUE, token.span), i + 1
        if token.kind == "MINUS":
            number = tokens[i + 1] if i + 1 < len(tokens) else tokens[-1]
            if number.kind != "INT":
                return None
            return IntLiteral(-self._int_literal_value(number), token.span), i + 2
        return None

    # ---- expressions -------------------------------------------------------

    def _parse_expr(self, tokens: tuple[Token, ...], i: int) -> tuple[Expr, int]:
        return self._parse_or(tokens, i)

    def _logical_spelling(self, token: Token) -> None:
        """Reject the other mode's spelling before asking the semantic layer."""
        if token.kind in {"ANDAND", "OROR", "BANG"} and self.mode != "headed":
            raise error(
                "XV2030",
                "无头模式使用 and/or/not 作为逻辑运算符，不使用 C 风符号 &&/||/!",
                token.span,
            )
        if token.kind == "IDENT" and token.value in {"and", "or", "not"} \
                and self.mode != "headless":
            raise error(
                "XV2030",
                "有头模式使用 &&/||/! 作为逻辑运算符，不使用 Python 风 and/or/not",
                token.span,
            )

    def _parse_or(self, tokens: tuple[Token, ...], i: int) -> tuple[Expr, int]:
        left, i = self._parse_and(tokens, i)
        while i < len(tokens):
            token = tokens[i]
            if token.kind != "OROR" and not (
                token.kind == "IDENT" and token.value == "or"
            ):
                break
            self._logical_spelling(token)
            right, i = self._parse_and(tokens, i + 1)
            left = LogicalOp("||", left, right, left.span)
        return left, i

    def _parse_and(self, tokens: tuple[Token, ...], i: int) -> tuple[Expr, int]:
        # Python's ``not`` binds looser than comparison, while C's ``!``
        # binds tighter than comparison.  Aster confirmed the two mode
        # spellings keep those respective precedences (2026-12-28).
        left, i = (
            self._parse_not(tokens, i)
            if self.mode == "headless"
            else self._parse_comparison(tokens, i)
        )
        while i < len(tokens):
            token = tokens[i]
            if token.kind != "ANDAND" and not (
                token.kind == "IDENT" and token.value == "and"
            ):
                break
            self._logical_spelling(token)
            right, i = (
                self._parse_not(tokens, i + 1)
                if self.mode == "headless"
                else self._parse_comparison(tokens, i + 1)
            )
            left = LogicalOp("&&", left, right, left.span)
        return left, i

    def _parse_not(self, tokens: tuple[Token, ...], i: int) -> tuple[Expr, int]:
        token = tokens[i] if i < len(tokens) else tokens[-1]
        if token.kind == "BANG" or (
            token.kind == "IDENT" and token.value == "not"
        ):
            self._logical_spelling(token)
            operand, j = self._parse_not(tokens, i + 1)
            return UnaryNot(operand, token.span), j
        return self._parse_comparison(tokens, i)

    def _parse_comparison(self, tokens: tuple[Token, ...], i: int) -> tuple[Expr, int]:
        left, i = self._parse_additive(tokens, i)
        token = tokens[i] if i < len(tokens) else tokens[-1]
        if token.kind in _COMPARE_KINDS:
            right, i = self._parse_additive(tokens, i + 1)
            return Compare(token.value, left, right, left.span), i
        return left, i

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
        if token.kind == "BANG":
            self._logical_spelling(token)
            operand, j = self._parse_unary(tokens, i + 1)
            return UnaryNot(operand, token.span), j
        if token.kind == "IDENT" and token.value in {"and", "or", "not"}:
            # Headed mode must report the mode-specific spelling mistake
            # rather than treating the Python word as an ordinary variable.
            self._logical_spelling(token)
        return self._parse_primary(tokens, i)

    def _parse_primary_atom(self, tokens: tuple[Token, ...], i: int) -> tuple[Expr, int]:
        token = tokens[i] if i < len(tokens) else tokens[-1]
        if token.kind == "IDENT" and token.value in {"true", "True", "false", "False"}:
            return BoolLiteral(token.value in {"true", "True"}, token.value, token.span), i + 1
        if token.kind == "INT":
            return IntLiteral(self._int_literal_value(token), token.span), i + 1
        if token.kind == "FLOAT":
            return FloatLiteral(float(token.value), token.span), i + 1
        if token.kind == "SQRT2":
            return FloatLiteral(_SQRT2_VALUE, token.span), i + 1
        if token.kind == "STR":
            return StrLiteral(token.value, token.span), i + 1
        if token.kind == "LPAREN":
            inner, j = self._parse_expr(tokens, i + 1)
            self._expect(tokens, j, "RPAREN", "括号表达式缺少右括号")
            return inner, j + 1
        if token.kind == "IDENT":
            # General JSON enters through the conventional ``json`` namespace.
            # Keep the first slice deliberately small: only a fully-qualified
            # ``json.valid(...)`` call is accepted here; other dotted forms
            # continue through the existing list member-access postfix.
            if (
                token.value == "json"
                and i + 3 < len(tokens)
                and tokens[i + 1].kind == "DOT"
                and tokens[i + 2].kind == "IDENT"
                and tokens[i + 3].kind == "LPAREN"
            ):
                member = tokens[i + 2]
                j = i + 4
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
                    self._expect(tokens, j, "RPAREN", f"json.{member.value}(...) 缺少右括号")
                    j += 1
                return Call("json." + member.value, tuple(args), token.span), j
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

    def _parse_primary(self, tokens: tuple[Token, ...], i: int) -> tuple[Expr, int]:
        """Parse literals/calls, list literals and the minimal postfix forms."""
        token = tokens[i] if i < len(tokens) else tokens[-1]
        if token.kind == "LBRACKET":
            items: list[Expr] = []
            j = i + 1
            if j < len(tokens) and tokens[j].kind == "RBRACKET":
                j += 1
            else:
                while True:
                    item, j = self._parse_expr(tokens, j)
                    items.append(item)
                    if j < len(tokens) and tokens[j].kind == "COMMA":
                        j += 1
                        continue
                    break
                self._expect(tokens, j, "RBRACKET", "list 字面量缺少右方括号 ]")
                j += 1
            expr: Expr = ListLiteral(tuple(items), token.span)
        else:
            expr, j = self._parse_primary_atom(tokens, i)
        while j < len(tokens):
            if tokens[j].kind == "DOT":
                name = tokens[j + 1] if j + 1 < len(tokens) else tokens[-1]
                if name.kind != "IDENT":
                    raise error("XV2013", ". 后需要成员名（最小 list 仅支持 .lst/.append）", name.span)
                expr = MemberAccess(expr, name.value, name.span)
                j += 2
                continue
            if tokens[j].kind == "LBRACKET":
                index, k = self._parse_expr(tokens, j + 1)
                self._expect(tokens, k, "RBRACKET", "索引缺少右方括号 ]")
                expr = IndexAccess(expr, index, tokens[j].span)
                j = k + 1
                continue
            break
        return expr, j

    def _parse_condition(self, tokens: tuple[Token, ...], i: int) -> tuple[Expr, int]:
        condition, i = self._parse_expr(tokens, i)
        if isinstance(condition, (Compare, BoolLiteral, VarRef, LogicalOp, UnaryNot)):
            return condition, i
        token = tokens[i] if i < len(tokens) else tokens[-1]
        raise error(
            "XV2020", "ifs/while 的条件需要 bool 值或比较表达式（== != < <= > >=）", token.span
        )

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
            ## `if` continues with `elif`; `ifs` carries its own elif by
            ## repeating `ifs` at the chain's indentation (Aster, 2026-12-20).
            continuation = "elif" if first.value == "if" else "ifs"
            if head.kind != "IDENT" or head.value != continuation:
                break
            cond, j = self._parse_condition(branch_tokens, 1)
            self._expect(branch_tokens, j, "COLON", f"{continuation} 条件末尾须有 :")
            self._expect(branch_tokens, j + 1, "EOF", f"{continuation} 条件行末有多余记号")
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
        return IfStmt(tuple(branches), else_body, first.span, first.value), i

    def _parse_while(self, line_index: int, indent: int) -> tuple[WhileStmt, int]:
        line = self.lines[line_index]
        first = line.tokens[0]
        condition, j = self._parse_condition(line.tokens, 1)
        self._expect(line.tokens, j, "COLON", "while 条件末尾须有 :")
        self._expect(line.tokens, j + 1, "EOF", "while 条件行末有多余记号")
        body, i = self._parse_suite(line_index + 1, indent, first.span)
        return WhileStmt(condition, body, first.span), i

    def _parse_for(self, line_index: int, indent: int) -> tuple[ForStmt, int]:
        """Parse only the first-hand X-0.1.5 shape ``for i in 最大值:``."""
        line = self.lines[line_index]
        tokens = line.tokens
        first = tokens[0]
        if len(tokens) < 4 or tokens[1].kind != "IDENT":
            raise error(
                "XV2006", "for 的写法是 for i in 最大值:；需要循环变量名", first.span
            )
        name_token = tokens[1]
        if name_token.value == "in" or name_token.value in _KEYWORDS:
            raise error(
                "XV2006", "for 后面需要一个普通循环变量名，不能使用关键字或 in", name_token.span
            )
        if tokens[2].kind != "IDENT" or tokens[2].value != "in":
            raise error(
                "XV2006", "for 的写法是 for i in 最大值:；变量名后需要 in", tokens[2].span
            )
        limit, j = self._parse_expr(tokens, 3)
        self._expect(tokens, j, "COLON", "for 最大值后须有 :")
        self._expect(tokens, j + 1, "EOF", "for 行末有多余记号")
        body, i = self._parse_suite(line_index + 1, indent, first.span)
        return ForStmt(name_token.value, limit, body, first.span), i

    def _parse_statement(self, line_index: int, indent: int) -> tuple[Stmt, int]:
        line = self.lines[line_index]
        if line.indent != indent:
            raise error(
                "XV2005", "语句缩进与所属块不一致",
                SourceSpan(self.source, line.number, 1),
            )
        tokens = line.tokens
        first = tokens[0]
        # Aster §31b confirms `&` and `=&=` as two spellings of one link
        # operator whose minimum example is `1&2` printing `1，2`.  It leaves
        # storable results, propagation, chains and nesting undefined.  Keep
        # this first slice to one standalone two-operand statement so the
        # backend never invents a type or result for the operator.
        depth = 0
        links: list[int] = []
        nested_links = False
        for j, token in enumerate(tokens[:-1]):
            if token.kind == "LPAREN":
                depth += 1
            elif token.kind == "RPAREN":
                depth = max(0, depth - 1)
            elif token.kind == "LINK":
                if depth:
                    nested_links = True
                else:
                    links.append(j)
        if links or nested_links:
            if nested_links:
                raise error(
                    "XV2031",
                    "链接 &/=&= 当前只支持独立的二操作数语句；括号内嵌套/结果值写法尚未获得定义",
                    tokens[0].span,
                )
            if len(links) != 1:
                raise error(
                    "XV2031",
                    "链接 &/=&= 当前只支持恰好两个操作数；连续链接与结合性尚未获得定义",
                    tokens[links[1]].span,
                )
            at = links[0]
            left, left_end = self._parse_expr(tokens, 0)
            if left_end != at:
                raise error(
                    "XV2031",
                    "链接 &/=&= 左侧当前只能是独立的可打印表达式，不可嵌在赋值或其它表达式中",
                    tokens[at].span,
                )
            right, right_end = self._parse_expr(tokens, at + 1)
            if right_end == at + 1:
                raise error("XV2031", "链接 &/=&= 右侧缺少表达式", tokens[at].span)
            self._expect(tokens, right_end, "EOF", "链接 &/=&= 当前只支持两个操作数，行末不能再跟内容")
            return LinkStmt(left, right, tokens[at].value, first.span), line_index + 1
        arrow = next(
            (j for j, token in enumerate(tokens) if token.kind == "ASSIGN_RIGHT"),
            None,
        )
        if arrow is not None:
            # ``表达式 ==> 变量`` assigns the left expression to the variable
            # at the arrow tip.  It lowers to the existing Assignment node, so
            # type, scope and both backends are shared with ordinary ``=``.
            expression, j = self._parse_expr(tokens, 0)
            if j != arrow:
                raise error(
                    "XV2001", "==> 左侧须是一个完整表达式，箭头方向只能指向接收变量",
                    tokens[arrow].span,
                )
            target = tokens[arrow + 1] if arrow + 1 < len(tokens) else tokens[-1]
            if target.kind != "IDENT":
                raise error(
                    "XV2001", "==> 的箭头方向必须指向普通变量名，不能指向字面量",
                    target.span,
                )
            self._expect(
                tokens, arrow + 2, "EOF", "==> 右侧只能是一个变量名，不能是表达式或函数调用",
            )
            return Assignment(target.value, expression, expression.span), line_index + 1
        if first.kind != "IDENT":
            raise error("XV2001", "这里需要 X 语句", first.span)
        word = first.value
        if word in {"ifs", "if"}:
            return self._parse_if(line_index, indent)
        if word == "while":
            return self._parse_while(line_index, indent)
        if word == "for":
            return self._parse_for(line_index, indent)
        if word == "break":
            self._expect(tokens, 1, "EOF", "break 单独成行，行末不能跟表达式")
            return BreakStmt(first.span), line_index + 1
        if word == "continue":
            self._expect(tokens, 1, "EOF", "continue 单独成行，行末不能跟表达式")
            return ContinueStmt(first.span), line_index + 1
        if word in {"elif", "else"}:
            raise error("XV2021", f"{word} 前面没有同一缩进级别的 ifs", first.span)
        if word == "dif":
            raise error("XV2022", "dif 只能在顶层定义，不能写在语句块里", first.span)
        if word == "printif":
            return self._parse_printif(tokens), line_index + 1
        if word == "uibox":
            return self._parse_uibox(tokens), line_index + 1
        if word == "ruturn":
            if len(tokens) < 2 or tokens[1].kind == "EOF":
                return ReturnStmt(None, first.span), line_index + 1
            expression, j = self._parse_expr(tokens, 1)
            self._expect(tokens, j, "EOF", "ruturn 行末有多余记号")
            return ReturnStmt(expression, first.span), line_index + 1
        if len(tokens) > 1 and tokens[1].kind == "LPAREN":
            expression, j = self._parse_expr(tokens, 0)
            self._expect(tokens, j, "EOF", "函数调用语句行末有多余记号")
            return ExprStmt(expression, first.span), line_index + 1
        if len(tokens) > 1 and tokens[1].kind in {"LBRACKET", "DOT"}:
            candidate, j = self._parse_primary(tokens, 0)
            if isinstance(candidate, MemberAccess) and candidate.name == "append" \
                    and j < len(tokens) and tokens[j].kind == "LPAREN":
                if j + 1 < len(tokens) and tokens[j + 1].kind == "RPAREN":
                    raise error("XV2013", "append(...) 需要且只需要一个参数", candidate.span)
                argument, k = self._parse_expr(tokens, j + 1)
                self._expect(tokens, k, "RPAREN", "append(...) 缺少右圆括号 )")
                self._expect(tokens, k + 1, "EOF", "append(...) 行末有多余记号")
                return AppendStmt(candidate.target, argument, first.span), line_index + 1
            if isinstance(candidate, IndexAccess) and j < len(tokens) \
                    and tokens[j].kind == "ASSIGN":
                value, k = self._parse_expr(tokens, j + 1)
                self._expect(tokens, k, "EOF", "索引赋值语句行末有多余记号")
                return IndexAssignment(candidate.target, candidate.index, value, first.span), line_index + 1
        if len(tokens) > 1 and tokens[1].kind in {"ASSIGN", "ASSIGN_LEFT"}:
            # ``变量 <== 表达式`` is the left-pointing spelling of the same
            # directional assignment; the arrow tip is the receiver.
            expression, j = self._parse_expr(tokens, 2)
            self._expect(tokens, j, "EOF", "赋值语句行末有多余记号")
            return Assignment(first.value, expression, first.span), line_index + 1
        raise error(
            "XV2001",
            "这条语句尚不支持；X Studio 当前支持 = / <== / ==> 赋值、if…elif…else、ifs…ifs…else、while、for i in 最大值、break、continue、printif、uibox 与 dif",
            first.span,
        )

    # ---- current dif sum-body shape ----------------------------------------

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
        raise error("XV2022", "当前 dif 求和体须为 a+b+…… 形式的求和项", token.span)

    def _parse_sum_expr(self, tokens: tuple[Token, ...], i: int) -> tuple[Expr, int]:
        left, i = self._parse_sum_atom(tokens, i)
        while i < len(tokens) and tokens[i].kind == "PLUS":
            right, i = self._parse_sum_atom(tokens, i + 1)
            left = BinaryOp("+", left, right, left.span)
        return left, i

    def _parse_sum_function(self, line_index: int) -> tuple[SumFunction | DifFunction, int]:
        line = self.lines[line_index]
        tokens = line.tokens
        first = tokens[0]
        name_tok = self._expect(tokens, 1, "IDENT", "dif 后缺少函数名")
        self._expect(tokens, 2, "LPAREN", "函数名后须有 ( 开始参数类型")
        j = 3
        types: list[str] = []
        names: list[str] = []
        if j < len(tokens) and tokens[j].kind == "RPAREN":
            pass
        else:
            type_tok = self._expect(tokens, j, "IDENT", "括号里须先写参数类型")
            types.append(type_tok.value)
            j += 1
        if types and j < len(tokens) and tokens[j].kind == "COLON":
            # Python-style named parameter: `a: int`.  The first identifier
            # was read into types above because the legacy syntax puts the
            # type first; move it to the name list for this branch.
            names.append(types.pop())
            j += 1
            ty = self._expect(tokens, j, "IDENT", "参数名后须有 : 和类型")
            types.append(ty.value)
            j += 1
            while j < len(tokens) and tokens[j].kind == "COMMA":
                nm = self._expect(tokens, j + 1, "IDENT", ", 后缺少参数名")
                self._expect(tokens, j + 2, "COLON", f"参数 {nm.value} 后须有 :")
                ty = self._expect(tokens, j + 3, "IDENT", "参数名后须有类型")
                names.append(nm.value)
                types.append(ty.value)
                j += 4
        elif types:
            while j < len(tokens) and tokens[j].kind == "SLASH":
                j += 1
                type_tok = self._expect(tokens, j, "IDENT", "/ 后缺少参数类型")
                types.append(type_tok.value)
                j += 1
        variadic = j < len(tokens) and tokens[j].kind == "ELLIPSIS"
        if variadic:
            j += 1
        self._expect(tokens, j, "RPAREN", "dif 参数类型列表缺少右括号")
        j += 1
        return_type: str | None = None
        if j < len(tokens) and tokens[j].kind == "ARROW":
            rt = self._expect(tokens, j + 1, "IDENT", "-> 后缺少返回类型")
            return_type = rt.value
            j += 2
        self._expect(tokens, j, "COLON", "dif 头部末尾须有 :")
        self._expect(tokens, j + 1, "EOF", "dif 头部以 : 结束，函数体须另起缩进行")

        if variadic and return_type is not None:
            raise error(
                "XV2026",
                "旧求和形 dif 返回类型固定为 int，不支持 -> 返回类型注解；请删除注解，"
                "或改用带参数名和 ruturn 的值返回体",
                first.span,
            )

        if not variadic:
            # New value-returning form: ordinary statements followed by
            # ``ruturn <int-expression>``.  Legacy variadic sum bodies stay
            # on their original single-line path below.
            body, next_i = self._parse_suite(line_index + 1, 0, first.span)
            return DifFunction(
                name_tok.value, tuple(types), body, first.span,
                parameter_names=tuple(names), return_type=return_type,
            ), next_i

        i = self._skip_noise(line_index + 1)
        if i >= len(self.lines) or self.lines[i].indent == 0:
            raise error("XV2024", f"dif {name_tok.value} 缺少缩进函数体", first.span)
        body_line = self.lines[i]
        bt = body_line.tokens
        target = self._expect(bt, 0, "IDENT", "函数体须以目标名和 = 开头")
        self._expect(bt, 1, "ASSIGN", "当前 dif 求和体须写成 函数名=a+b+……")
        expression, end = self._parse_sum_expr(bt, 2)
        self._expect(bt, end, "EOF", "函数体行末有多余记号")
        j = i + 1
        k = self._skip_noise(j)
        if k < len(self.lines) and self.lines[k].indent > 0:
            raise error(
                "XV2023", "v0.1.1 的 dif 只接线当前固定求和体；一个函数只能有这一行返回式",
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
