"""Native compatibility front ends for small C and Python source subsets.

These are deliberately *not* complete C11 or Python implementations.  Each
front end accepts a small, documented source subset, lowers it to the same
typed X IR used by the native backend, and writes a Windows PE directly.
The generated program starts no Python interpreter and invokes no C compiler.
"""
from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path
import re

from xcf.diagnostics import Diagnostic, DiagnosticError, SourceSpan

from .backends.native import NativeBackend
from .ir import (
    INT_MAX,
    INT_MIN,
    IRAssign,
    IRBinary,
    IRCompare,
    IRExpr,
    IRIntConst,
    IRIntToStr,
    IRModule,
    IRPrint,
    IRStrConst,
    IRUnaryNeg,
    IRVar,
    IRIf,
    IRStmt,
    IRWhile,
    XType,
)

C11_SUBSET = (
    "注释 // 与 /* */、#include <stdio.h>、int main(void) 或 int main()、"
    "以字符串字面量调用 printf/puts、return 0"
)
PYTHON_SUBSET = (
    "注释、空语句、print(...)、同一作用域内的 int/str 变量、"
    "整数 + - *、字符串 +、比较、if/elif/else、while、+=/-=/*="
)

_C_PUNCTUATION = frozenset("{}()<>,;=+-*/%")


def _fail(code: str, message: str, source: str, line: int, column: int) -> None:
    span = SourceSpan(str(source), max(1, int(line)), max(1, int(column)))
    raise DiagnosticError(Diagnostic(code=code, message=message, span=span))


@dataclass(frozen=True, slots=True)
class _CToken:
    kind: str
    text: str
    line: int
    column: int


def _c_tokens(source: str, label: str) -> list[_CToken]:
    continued = re.search(r"\\(?:\r\n|\r|\n)", source)
    if continued is not None:
        before = source[:continued.start()]
        line = before.count("\n") + 1
        column = len(before.rsplit("\n", 1)[-1]) + 1
        _fail(
            "XNC1104",
            "原生 C11 子集暂不支持反斜杠换行续接；请交由借用 GCC 编译以保持 C 翻译阶段语义",
            label, line, column,
        )
    tokens: list[_CToken] = []
    i = 0
    line = 1
    column = 1
    length = len(source)
    while i < length:
        ch = source[i]
        if ch in " \t\r\n":
            if ch == "\n":
                line += 1
                column = 1
            else:
                column += 1
            i += 1
            continue
        if source.startswith("//", i):
            end = source.find("\n", i)
            if end < 0:
                break
            column += end - i
            i = end
            continue
        if source.startswith("/*", i):
            end = source.find("*/", i + 2)
            if end < 0:
                _fail("XNC1101", "块注释没有闭合", label, line, column)
            raw = source[i:end + 2]
            line += raw.count("\n")
            if "\n" in raw:
                column = len(raw.rsplit("\n", 1)[1]) + 1
            else:
                column += len(raw)
            i = end + 2
            continue
        if ch == "#":
            end = source.find("\n", i)
            if end < 0:
                end = length
            directive = source[i:end].strip()
            if not re.fullmatch(r"#\s*include\s*<\s*stdio\.h\s*>", directive):
                _fail(
                    "XNC1102",
                    "原生 C11 子集只支持预处理行 #include <stdio.h>",
                    label, line, column,
                )
            tokens.append(_CToken("stdio_include", directive, line, column))
            column += end - i
            i = end
            continue
        if ch.isalpha() or ch == "_":
            end = i + 1
            while end < length and (source[end].isalnum() or source[end] == "_"):
                end += 1
            tokens.append(_CToken("ident", source[i:end], line, column))
            column += end - i
            i = end
            continue
        if ch.isdigit():
            end = i + 1
            while end < length and source[end].isdigit():
                end += 1
            if end < length and (source[end].isalpha() or source[end] == "_"):
                _fail("XNC1103", "原生 C11 子集只支持十进制整数字面量", label, line, column)
            tokens.append(_CToken("number", source[i:end], line, column))
            column += end - i
            i = end
            continue
        if ch == '"':
            start_line, start_column = line, column
            j = i + 1
            decoded: list[str] = []
            while j < length:
                current = source[j]
                if current == '"':
                    break
                if current in "\r\n":
                    _fail("XNC1101", "字符串字面量没有在同一条物理行闭合", label, start_line, start_column)
                if current == "\\":
                    if j + 1 >= length:
                        _fail("XNC1101", "字符串末尾的反斜杠未完成转义", label, start_line, start_column)
                    nxt = source[j + 1]
                    escapes = {"n": "\n", "r": "\r", "t": "\t", "\\": "\\", '"': '"', "'": "'"}
                    if nxt not in escapes:
                        _fail(
                            "XNC1103",
                            f"原生 C11 子集不支持字符串转义 \\{nxt}",
                            label, start_line, start_column,
                        )
                    decoded.append(escapes[nxt])
                    j += 2
                    continue
                decoded.append(current)
                j += 1
            else:
                _fail("XNC1101", "字符串字面量没有闭合", label, start_line, start_column)
            raw = source[i:j + 1]
            tokens.append(_CToken("string", "".join(decoded), start_line, start_column))
            column += len(raw)
            i = j + 1
            continue
        if ch in _C_PUNCTUATION:
            tokens.append(_CToken(ch, ch, line, column))
            column += 1
            i += 1
            continue
        _fail("XNC1101", f"原生 C11 子集无法识别字符 {ch!r}", label, line, column)
    return tokens


class _CParser:
    def __init__(self, tokens: list[_CToken], label: str, source: str) -> None:
        self.tokens = tokens
        self.label = label
        self.source = source
        self.index = 0
        self.stdio = False
        self.returned = False

    def _peek(self) -> _CToken | None:
        return self.tokens[self.index] if self.index < len(self.tokens) else None

    def _pop(self) -> _CToken:
        token = self._peek()
        if token is None:
            _fail("XNC1101", "C 源码意外结束", self.label, 1, 1)
        self.index += 1
        return token

    def _expect(self, text: str) -> _CToken:
        token = self._pop()
        if token.text != text:
            _fail(
                "XNC1101", f"预期 {text!r}，实际为 {token.text!r}",
                self.label, token.line, token.column,
            )
        return token

    def _expect_ident(self, name: str) -> _CToken:
        token = self._pop()
        if token.kind != "ident" or token.text != name:
            _fail("XNC1101", f"预期标识符 {name}，实际为 {token.text!r}", self.label, token.line, token.column)
        return token

    def parse(self) -> tuple[IRStmt, ...]:
        while self._peek() is not None and self._peek().kind == "stdio_include":  # type: ignore[union-attr]
            if self.stdio:
                token = self._peek()
                _fail("XNC1102", "同一源码只允许一次 #include <stdio.h>", self.label, token.line, token.column)  # type: ignore[union-attr]
            self.stdio = True
            self._pop()
        self._expect_ident("int")
        self._expect_ident("main")
        self._expect("(")
        token = self._pop()
        if token.text == ")":
            pass
        elif token.kind == "ident" and token.text == "void":
            self._expect(")")
        else:
            _fail("XNC1102", "原生 C11 首片只支持 int main(void) 或 int main()", self.label, token.line, token.column)
        self._expect("{")
        statements: list[IRStmt] = []
        while True:
            next_token = self._peek()
            if next_token is None:
                _fail("XNC1101", "main 函数体缺少右花括号", self.label, token.line, token.column)
            if next_token.text == "}":
                self._pop()
                break
            statements.extend(self._statement())
            if self.returned:
                following = self._peek()
                if following is not None and following.text != "}":
                    _fail(
                        "XNC1103",
                        "原生 C11 首片不支持 return 0 之后的语句（不可达代码也请移除）",
                        self.label, following.line, following.column,
                    )
        if self._peek() is not None:
            trailing = self._peek()
            _fail(
                "XNC1102", "原生 C11 首片只支持一个 main 函数，不支持额外声明或函数",
                self.label, trailing.line, trailing.column,
            )
        return tuple(statements)

    def _statement(self) -> list[IRStmt]:
        token = self._pop()
        if token.text == ";":
            return []
        if token.kind != "ident":
            _fail("XNC1102", "此处只支持 printf/puts/return 语句", self.label, token.line, token.column)
        if token.text == "return":
            value = self._pop()
            if value.kind != "number":
                _fail("XNC1103", "return 后只支持十进制整数常量", self.label, value.line, value.column)
            self._expect(";")
            if int(value.text) != 0:
                _fail(
                    "XNC1103", "原生 C11 首片只支持 main 返回常量 0；非零退出码尚未实现",
                    self.label, value.line, value.column,
                )
            self.returned = True
            return []
        if token.text not in ("printf", "puts"):
            _fail(
                "XNC1102",
                f"原生 C11 首片尚不支持语句 {token.text!r}；可使用 printf/puts 字符串输出或 return 0",
                self.label, token.line, token.column,
            )
        if not self.stdio:
            _fail("XNC1102", f"使用 {token.text} 前需要 #include <stdio.h>", self.label, token.line, token.column)
        self._expect("(")
        literal = self._pop()
        if literal.kind != "string":
            _fail(
                "XNC1102", f"{token.text} 的参数只支持字符串字面量",
                self.label, literal.line, literal.column,
            )
        if token.text == "printf":
            if "%" in literal.text:
                _fail(
                    "XNC1102",
                    "printf 原生兼容首片只支持无格式占位符的纯字符串；% 格式化或多实参尚未实现",
                    self.label, literal.line, literal.column,
                )
            if not literal.text.endswith("\n"):
                _fail(
                    "XNC1102",
                    "printf 原生兼容首片要求字面量以 \\n 结尾（IRPrint 固定追加 LF；尚无无换行输出原语）",
                    self.label, literal.line, literal.column,
                )
        self._expect(")")
        self._expect(";")
        if token.text == "printf":
            # IRPrint appends LF; C printf emitted its own final LF.
            return [IRPrint(IRStrConst(literal.text[:-1]))]
        # C puts appends exactly one LF after the argument; IRPrint matches it.
        return [IRPrint(IRStrConst(literal.text))]


def _compile_c(source: str, label: str) -> IRModule:
    tokens = _c_tokens(source, label)
    statements = _CParser(tokens, label, source).parse()
    return IRModule(
        source=str(label), symbols=(), functions=(), statements=statements,
        mode="native-compat-c11-subset",
    )


class _PyCompiler:
    def __init__(self, source: str, label: str) -> None:
        self.source = source
        self.label = label
        self.symbols: list[tuple[str, XType]] = []
        self.types: dict[str, XType] = {}

    def _error(self, code: str, message: str, node: ast.AST) -> None:
        _fail(
            code, message, self.label,
            getattr(node, "lineno", 1), getattr(node, "col_offset", 0) + 1,
        )

    def _declare(self, name: str, ty: XType, node: ast.AST, allow_new: bool) -> None:
        if name == "print":
            self._error(
                "XNC2104",
                "原生 Python 子集不允许给内建 print 重新绑定；请交由借用 CPython 执行以保持作用域语义",
                node,
            )
        if ty not in (XType.INT, XType.STR):
            self._error("XNC2103", "原生 Python 子集的变量类型只支持 int 或 str", node)
        old = self.types.get(name)
        if old is None:
            if not allow_new:
                self._error("XNC2102", f"嵌套块内只能给顶层已声明的变量赋值：{name}", node)
            self.types[name] = ty
            self.symbols.append((name, ty))
            return
        if old is not ty:
            self._error(
                "XNC2103",
                f"变量 {name} 在该静态子集中类型固定为 {old.value}，不能再赋 {ty.value}",
                node,
            )

    def expression(self, node: ast.AST) -> IRExpr:
        if isinstance(node, ast.Constant):
            if type(node.value) is int:
                value = int(node.value)
                if not (INT_MIN <= value <= INT_MAX):
                    self._error(
                        "XNC2101",
                        "整数字面量超出该原生子集的 int 范围 ±2**32；不支持 Python 任意精度整数",
                        node,
                    )
                return IRIntConst(value)
            if type(node.value) is str:
                return IRStrConst(node.value)
            self._error("XNC2101", "原生 Python 子集只支持 int 与 str 常量", node)
        if isinstance(node, ast.Name):
            if not isinstance(node.ctx, ast.Load) or node.id not in self.types:
                self._error("XNC2102", f"未声明的变量：{node.id}", node)
            return IRVar(node.id, self.types[node.id])
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            operand = self.expression(node.operand)
            if operand.ty is not XType.INT:
                self._error("XNC2103", "一元负号只支持 int", node)
            return IRUnaryNeg(operand, XType.INT)
        if isinstance(node, ast.BinOp):
            left = self.expression(node.left)
            right = self.expression(node.right)
            if isinstance(node.op, ast.Add) and left.ty is XType.STR and right.ty is XType.STR:
                return IRBinary("+", left, right, XType.STR)
            operators: dict[type[ast.operator], str] = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}
            symbol = operators.get(type(node.op))
            if symbol is None:
                self._error("XNC2102", "原生 Python 子集的运算符暂限 + - *（不支持 /、//、%、幂）", node)
            if left.ty is not XType.INT or right.ty is not XType.INT:
                self._error("XNC2103", f"运算符 {symbol} 在该子集中只支持 int（字符串只支持 +）", node)
            return IRBinary(symbol, left, right, XType.INT)
        if isinstance(node, ast.Compare):
            if len(node.ops) != 1 or len(node.comparators) != 1:
                self._error("XNC2102", "原生 Python 子集不支持链式比较", node)
            left = self.expression(node.left)
            right = self.expression(node.comparators[0])
            compare_ops: dict[type[ast.cmpop], str] = {
                ast.Eq: "==", ast.NotEq: "!=", ast.Lt: "<",
                ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=",
            }
            symbol = compare_ops.get(type(node.ops[0]))
            if symbol is None:
                self._error("XNC2102", "不支持 is/in 等比较；原生子集只支持数值六种比较和字符串 ==/!=", node)
            if left.ty is XType.STR or right.ty is XType.STR:
                if left.ty is not XType.STR or right.ty is not XType.STR or symbol not in ("==", "!="):
                    self._error("XNC2103", "字符串比较只支持 str 与 str 的 ==/!=", node)
            elif left.ty is not XType.INT or right.ty is not XType.INT:
                self._error("XNC2103", "该子集比较两侧必须是同为 int 或同为 str", node)
            return IRCompare(symbol, left, right)
        self._error("XNC2101", f"原生 Python 子集暂不支持表达式 {type(node).__name__}", node)

    def _print_piece(self, expr: IRExpr, node: ast.AST) -> IRExpr:
        if expr.ty is XType.STR:
            return expr
        if expr.ty is XType.INT:
            return IRIntToStr(expr)
        self._error("XNC2103", "print 原生子集只能显示 int 或 str", node)

    def statement(self, node: ast.stmt, allow_new: bool) -> IRStmt | None:
        if isinstance(node, ast.Pass):
            return None
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            call = node.value
            if not isinstance(call.func, ast.Name) or call.func.id != "print":
                self._error("XNC2102", "原生 Python 子集只支持 print(...) 调用语句", node)
            if call.keywords:
                self._error("XNC2102", "print 的 sep/end/file 等关键字参数尚未实现", node)
            if any(isinstance(arg, ast.Starred) for arg in call.args):
                self._error("XNC2102", "原生 Python 子集不支持星号展开实参", node)
            if not call.args:
                return IRPrint(IRStrConst(""))
            parts = [self._print_piece(self.expression(arg), arg) for arg in call.args]
            value = parts[0]
            for part in parts[1:]:
                value = IRBinary("+", value, IRStrConst(" "), XType.STR)
                value = IRBinary("+", value, part, XType.STR)
            return IRPrint(value)
        if isinstance(node, ast.Assign):
            if len(node.targets) != 1 or not isinstance(node.targets[0], ast.Name):
                self._error("XNC2102", "原生 Python 子集只支持单个名字赋值，不支持链式/解包/下标赋值", node)
            name = node.targets[0].id
            value = self.expression(node.value)
            self._declare(name, value.ty, node, allow_new)
            return IRAssign(name, value, value.ty)
        if isinstance(node, ast.AugAssign):
            if not isinstance(node.target, ast.Name) or not isinstance(node.op, (ast.Add, ast.Sub, ast.Mult)):
                self._error("XNC2102", "原生 Python 子集的增量赋值只支持变量的 +=/-=/*=", node)
            name = node.target.id
            if name == "print":
                self._error(
                    "XNC2104",
                    "原生 Python 子集不允许重新绑定内建 print；请交由借用 CPython 执行",
                    node,
                )
            if name not in self.types:
                self._error("XNC2102", f"增量赋值前需要先声明变量：{name}", node)
            ty = self.types[name]
            value = self.expression(node.value)
            if ty is XType.STR:
                if not isinstance(node.op, ast.Add) or value.ty is not XType.STR:
                    self._error("XNC2103", "字符串只支持 += 另一个 str", node)
                symbol = "+"
            else:
                if value.ty is not XType.INT:
                    self._error("XNC2103", "int 增量赋值右侧必须是 int", node)
                symbol = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
            return IRAssign(name, IRBinary(symbol, IRVar(name, ty), value, ty), ty)
        if isinstance(node, ast.If):
            test = self.expression(node.test)
            if not isinstance(test, IRCompare):
                self._error("XNC2102", "if/while 条件在该原生子集中只支持比较表达式", node.test)
            body: list[IRStmt] = []
            for child in node.body:
                compiled = self.statement(child, False)
                if compiled is not None:
                    body.append(compiled)
            other: list[IRStmt] = []
            for child in node.orelse:
                compiled = self.statement(child, False)
                if compiled is not None:
                    other.append(compiled)
            return IRIf(((test, tuple(body)),), tuple(other))
        if isinstance(node, ast.While):
            test = self.expression(node.test)
            if not isinstance(test, IRCompare):
                self._error("XNC2102", "if/while 条件在该原生子集中只支持比较表达式", node.test)
            if node.orelse:
                self._error(
                    "XNC2105",
                    "原生 Python 子集暂不支持 while…else；请交由借用 CPython 执行，不能静默丢弃 else",
                    node,
                )
            body = []
            for child in node.body:
                compiled = self.statement(child, False)
                if compiled is not None:
                    body.append(compiled)
            return IRWhile(test, tuple(body))
        self._error(
            "XNC2102",
            f"原生 Python 子集尚未支持语句 {type(node).__name__}；当前仅支持赋值/print/if/while 等公开子集",
            node,
        )

    def compile(self, tree: ast.Module) -> tuple[IRStmt, ...]:
        statements: list[IRStmt] = []
        for index, node in enumerate(tree.body):
            if (
                index == 0
                and isinstance(node, ast.Expr)
                and isinstance(node.value, ast.Constant)
                and type(node.value.value) is str
            ):
                continue  # module docstring has no runtime effect
            compiled = self.statement(node, True)
            if compiled is not None:
                statements.append(compiled)
        return tuple(statements)


def _compile_python(source: str, label: str) -> IRModule:
    try:
        tree = ast.parse(source.lstrip("\ufeff"), filename=str(label), mode="exec")
    except SyntaxError as exc:
        _fail("XNC2001", f"Python 语法错误：{exc.msg}", label, exc.lineno or 1, exc.offset or 1)
    except RecursionError:
        _fail("XNC2201", "Python 源嵌套过深，超出原生兼容前端的分析深度", label, 1, 1)
    compiler = _PyCompiler(source, label)
    try:
        statements = compiler.compile(tree)
    except RecursionError:
        _fail("XNC2201", "Python 源嵌套过深，超出原生兼容前端的分析深度", label, 1, 1)
    return IRModule(
        source=str(label), symbols=tuple(compiler.symbols), functions=(),
        statements=statements, mode="native-compat-python-subset",
    )


def compile_module(language: str, text: str, label: str = "<native-compat>") -> IRModule:
    """Parse a supported C11/Python subset to the shared typed X IR.

    A ``DiagnosticError`` means the input is outside this explicitly finite
    subset (or invalid); it never means the whole C/Python language is
    unsupported by claim.  No external process is launched here.
    """
    if language == "C":
        return _compile_c(text, label)
    if language == "Python":
        return _compile_python(text, label)
    _fail("XNC0001", f"原生兼容前端只接受 C 或 Python，收到 {language!r}", label, 1, 1)


def compatible(language: str, text: str, label: str = "<native-compat>") -> bool:
    try:
        compile_module(language, text, label)
    except DiagnosticError:
        return False
    return True


def build(language: str, text: str, label: str, output: str | Path) -> Path:
    """Write a real native x64 PE for a supported C/Python subset."""
    module = compile_module(language, text, label)
    return NativeBackend().build(module, output)
