#!/usr/bin/env python3
"""XB2：带参数绑定的有界 int 求和小前端（实验，不是完整 X）。

已确认样本：

    dif sum（int/int……）：
        sum=a+b+……
    printif（sum（1，2，3））

输出恰为 6（不追加换行）。XB2 按 ADR-0011 的已批准实验口径把 int 限为
[-16, 16]：字面量越界是前端错误；调用中的逐步加法越界是确定的运行期错误。

自有：词法、AST、检查、诊断、有界求值语义、C++ 文本发射与确定性求值顺序。
借宿主（计划退出）：GNU g++ 生成原生 PE；CRT 承担 stdout/stderr/退出。

本片只支持 int、`dif 名称（int/int……）：` 的单行 `名称=a+b+……` 函数体、
字面量和函数调用表达式、顶层 printif。没有变量、控制流、str/list/float、
loint、无头模式、自有运行时或自有 astdio 实现；不是 G2/G4 完成声明。
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import os
from pathlib import Path
import re
import subprocess
import sys
import uuid


ROOT = Path(__file__).resolve().parent
DEFAULT_GXX = Path(r"D:\Dev\C-MSYS\ucrt64\bin\g++.exe")
INT_MIN = -(2**4)
INT_MAX = 2**4
MIN_ARGS = 2
MAX_ARGS = 2**4
RUNTIME_OVERFLOW_EXIT = 4
RUNTIME_OVERFLOW_CODE = "XBRT01"

_IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_DIGITS_RE = re.compile(r"[0-9]+")
_KEYWORDS = {
    "dif", "printif", "int", "if", "ifs", "elif", "else", "for", "while",
    "wlier", "ste", "str", "list", "scunif", "ifinput", "andifs", "loint",
    "fulaot", "fulaots", "falot", "float", "floats", "dabou", "afts",
    "ifos", "rootos", "rtos", "return", "ruturn", "rututn",
}
_PUNCT = {
    "(": "LPAREN", "（": "LPAREN",
    ")": "RPAREN", "）": "RPAREN",
    ":": "COLON", "：": "COLON",
    ",": "COMMA", "，": "COMMA",
    "/": "SLASH",
    "+": "PLUS",
    "-": "MINUS",
    "=": "ASSIGN",
}


class Xb2Error(Exception):
    """XB2 自有前端的可定位错误（CLI 退出码 2）。"""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        source: str | None = None,
        line: int | None = None,
        col: int | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.source = source
        self.line = line
        self.col = col

    def render(self) -> str:
        where = ""
        if self.source is not None:
            where = self.source
            if self.line is not None:
                where += f":{self.line}"
                if self.col is not None:
                    where += f":{self.col}"
            where += ": "
        return f"{where}error {self.code}: {self.message}"


class BackendError(Exception):
    """借来的 g++ 后端失败（CLI 退出码 3）；不属于 XB2 自有前端。"""


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    line: int
    col: int


@dataclass(frozen=True)
class IntLiteral:
    value: int
    line: int
    col: int


@dataclass(frozen=True)
class CallExpr:
    name: str
    args: tuple["Expr", ...]
    line: int
    col: int


Expr = IntLiteral | CallExpr


@dataclass(frozen=True)
class FunctionDef:
    """`dif 名称（int/int……）：` 小切片的定义。"""

    name: str
    min_args: int
    max_args: int
    line: int
    col: int


@dataclass(frozen=True)
class PrintStmt:
    value: Expr
    line: int
    col: int


@dataclass(frozen=True)
class Program:
    functions: tuple[FunctionDef, ...]
    statements: tuple[PrintStmt, ...]
    source: str


def _shorten(text: str, limit: int = 80) -> str:
    return text if len(text) <= limit else text[: limit - 3] + "..."


def _bounded_literal(raw: str, *, negative: bool, token: Token, source: str) -> IntLiteral:
    digits = raw.lstrip("0") or "0"
    value = int(digits) if len(digits) <= 2 else INT_MAX + 1
    if negative:
        value = -value
    if value < INT_MIN or value > INT_MAX:
        shown = ("-" if negative else "") + raw
        raise Xb2Error(
            "XB2201",
            f"整数字面量 {_shorten(shown)} 超出 XB2 的 int 范围 [{INT_MIN}, {INT_MAX}]；请改用 loint",
            source=source,
            line=token.line,
            col=token.col,
        )
    return IntLiteral(value, token.line, token.col)


def _lex_line(text: str, line_no: int, base_col: int, source: str) -> list[Token]:
    """把一行做成记号；X 示例的全角括号/冒号与 ASCII 表面均可读。"""
    tokens: list[Token] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        col = base_col + i
        if ch in " \t":
            if ch == "\t":
                raise Xb2Error(
                    "XB2104",
                    "XB2 只接受空格缩进，不接受制表符",
                    source=source,
                    line=line_no,
                    col=col,
                )
            i += 1
            continue
        if ch == "#":
            break
        if ch == "…":
            start = i
            while i < n and text[i] == "…":
                i += 1
            tokens.append(Token("ELLIPSIS", text[start:i], line_no, col))
            continue
        if text.startswith("...", i):
            start = i
            while i < n and text[i] == ".":
                i += 1
            tokens.append(Token("ELLIPSIS", text[start:i], line_no, col))
            continue
        if ch in _PUNCT:
            tokens.append(Token(_PUNCT[ch], ch, line_no, col))
            i += 1
            continue
        if ch in "\"'":
            raise Xb2Error(
                "XB2102",
                "XB2 计算小切片暂不接纳字符串字面量",
                source=source,
                line=line_no,
                col=col,
            )
        if "0" <= ch <= "9":
            match = _DIGITS_RE.match(text, i)
            assert match is not None
            tokens.append(Token("INT", match.group(0), line_no, col))
            i = match.end()
            continue
        match = _IDENT_RE.match(text, i)
        if match:
            tokens.append(Token("IDENT", match.group(0), line_no, col))
            i = match.end()
            continue
        raise Xb2Error(
            "XB2101",
            f"XB2 不认识的字符 {ch!r}",
            source=source,
            line=line_no,
            col=col,
        )
    tokens.append(Token("EOF", "", line_no, base_col + n))
    return tokens


def _indent_of(raw: str, line_no: int, source: str) -> int:
    leading = raw[: len(raw) - len(raw.lstrip())]
    if "\t" in leading:
        raise Xb2Error(
            "XB2104",
            "XB2 只接受空格缩进，不接受制表符",
            source=source,
            line=line_no,
            col=raw.index("\t") + 1,
        )
    return len(leading)


def _expect(
    tokens: list[Token], i: int, kind: str, code: str, message: str, source: str
) -> Token:
    if i >= len(tokens):
        last = tokens[-1]
        raise Xb2Error(code, message, source=source, line=last.line, col=last.col)
    token = tokens[i]
    if token.kind != kind:
        hint = f"（遇到 {token.value!r}）" if token.kind != "EOF" else "（已到行尾）"
        raise Xb2Error(code, message + hint, source=source, line=token.line, col=token.col)
    return token


def _parse_expr(tokens: list[Token], i: int, source: str) -> tuple[Expr, int]:
    token = tokens[i] if i < len(tokens) else tokens[-1]
    if token.kind == "MINUS":
        raw = _expect(
            tokens, i + 1, "INT", "XB2213", "负号后须直接跟十进制整数字面量", source
        )
        return _bounded_literal(raw.value, negative=True, token=token, source=source), i + 2
    if token.kind == "INT":
        return _bounded_literal(token.value, negative=False, token=token, source=source), i + 1
    if token.kind != "IDENT":
        raise Xb2Error(
            "XB2213",
            "这里需要有界 int 字面量（可带一个负号）或函数调用",
            source=source,
            line=token.line,
            col=token.col,
        )
    name = token.value
    _expect(tokens, i + 1, "LPAREN", "XB2214", f"{name} 后须有 ( 开始实参表", source)
    args: list[Expr] = []
    j = i + 2
    if j < len(tokens) and tokens[j].kind == "RPAREN":
        j += 1
    else:
        while True:
            arg, j = _parse_expr(tokens, j, source)
            args.append(arg)
            if j < len(tokens) and tokens[j].kind == "COMMA":
                j += 1
                continue
            break
        _expect(tokens, j, "RPAREN", "XB2214", f"{name}(...) 缺少右括号", source)
        j += 1
    return CallExpr(name, tuple(args), token.line, token.col), j


class Parser:
    def __init__(self, text: str, source: str) -> None:
        self.source = source
        self.lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")

    def _skip_blank_comments(self, i: int) -> int:
        while i < len(self.lines):
            stripped = self.lines[i].strip()
            # 模式头也以 # 开头，但它不是普通注释；留给 parse() 验证，不能吞掉。
            if stripped.lower().startswith("#x"):
                break
            if stripped and not stripped.startswith("#"):
                break
            i += 1
        return i

    def parse(self) -> Program:
        lines = self.lines
        i = self._skip_blank_comments(0)
        # 兼容旧探针的可选模式头；本片只支持有头前缀。
        if i < len(lines) and lines[i].strip().startswith("#x"):
            header = lines[i].strip()
            if header != "#x headed":
                raise Xb2Error(
                    "XB2002",
                    "XB2 本片只接受有头程序；#x headed 可省略，其他模式头不支持",
                    source=self.source,
                    line=i + 1,
                    col=1,
                )
            i += 1
        functions: list[FunctionDef] = []
        statements: list[PrintStmt] = []
        while True:
            i = self._skip_blank_comments(i)
            if i >= len(lines):
                break
            raw = lines[i]
            indent = _indent_of(raw, i + 1, self.source)
            if indent != 0:
                raise Xb2Error(
                    "XB2205",
                    "顶层只允许 dif 定义或 printif，不能有意外缩进",
                    source=self.source,
                    line=i + 1,
                    col=1,
                )
            tokens = _lex_line(raw, i + 1, 1, self.source)
            first = tokens[0]
            if first.kind != "IDENT":
                raise Xb2Error(
                    "XB2201",
                    "顶层只支持 dif 函数定义与 printif 语句",
                    source=self.source,
                    line=first.line,
                    col=first.col,
                )
            if first.value == "dif":
                fn, i = self._parse_function(tokens, i)
                functions.append(fn)
            elif first.value == "printif":
                stmt = self._parse_printif(tokens)
                statements.append(stmt)
                i += 1
            else:
                raise Xb2Error(
                    "XB2201",
                    "XB2 顶层只支持 dif 函数定义与 printif 语句",
                    source=self.source,
                    line=first.line,
                    col=first.col,
                )
        if not functions and not statements:
            raise Xb2Error(
                "XB2001",
                "XB2 源程序为空：至少需要一条顶层语句或函数定义",
                source=self.source,
                line=1,
                col=1,
            )
        program = Program(tuple(functions), tuple(statements), self.source)
        check_program(program)
        return program

    def _parse_printif(self, tokens: list[Token]) -> PrintStmt:
        first = tokens[0]
        _expect(tokens, 1, "LPAREN", "XB2211", "printif 后须有 (", self.source)
        expr, j = _parse_expr(tokens, 2, self.source)
        _expect(tokens, j, "RPAREN", "XB2211", "printif(...) 缺少右括号", self.source)
        _expect(tokens, j + 1, "EOF", "XB2211", "printif(...) 后不能再跟内容", self.source)
        return PrintStmt(expr, first.line, first.col)

    def _parse_function(self, tokens: list[Token], i: int) -> tuple[FunctionDef, int]:
        source = self.source
        first = tokens[0]
        name_tok = _expect(tokens, 1, "IDENT", "XB2220", "dif 后缺少函数名", source)
        _expect(tokens, 2, "LPAREN", "XB2220", "函数名后须有 ( 开始参数类型", source)
        j = 3
        types: list[str] = []
        type_tok = _expect(tokens, j, "IDENT", "XB2220", "括号里须先写参数类型 int", source)
        if type_tok.value != "int":
            raise Xb2Error(
                "XB2221",
                "XB2 本片只支持 int 参数；暂不支持 loint/float/str",
                source=source,
                line=type_tok.line,
                col=type_tok.col,
            )
        types.append(type_tok.value)
        j += 1
        while j < len(tokens) and tokens[j].kind == "SLASH":
            j += 1
            type_tok = _expect(tokens, j, "IDENT", "XB2220", "/ 后缺少参数类型 int", source)
            if type_tok.value != "int":
                raise Xb2Error(
                    "XB2221",
                    "XB2 本片只支持 int 参数；暂不支持 loint/float/str",
                    source=source,
                    line=type_tok.line,
                    col=type_tok.col,
                )
            types.append(type_tok.value)
            j += 1
        has_ellipsis = j < len(tokens) and tokens[j].kind == "ELLIPSIS"
        if has_ellipsis:
            j += 1
        _expect(tokens, j, "RPAREN", "XB2220", "dif 参数类型列表缺少右括号", source)
        _expect(tokens, j + 1, "COLON", "XB2220", "dif 头部末尾须有 :", source)
        _expect(tokens, j + 2, "EOF", "XB2220", "dif 头部以 : 结束，函数体须另起缩进行", source)
        if len(types) != 2 or not has_ellipsis:
            raise Xb2Error(
                "XB2220",
                "XB2 本片只接受已确认的 dif 名称（int/int……）： 形状",
                source=source,
                line=first.line,
                col=first.col,
            )
        name = name_tok.value
        i += 1
        i = self._skip_blank_comments(i)
        if i >= len(self.lines):
            raise Xb2Error(
                "XB2224",
                f"dif {name} 缺少缩进函数体",
                source=source,
                line=first.line,
                col=first.col,
            )
        body_indent = _indent_of(self.lines[i], i + 1, source)
        if body_indent == 0:
            raise Xb2Error(
                "XB2224",
                f"dif {name} 的函数体须缩进",
                source=source,
                line=i + 1,
                col=1,
            )
        body_tokens = _lex_line(self.lines[i][body_indent:], i + 1, body_indent + 1, source)
        expected = ["IDENT", "ASSIGN", "IDENT", "PLUS", "IDENT", "PLUS", "ELLIPSIS", "EOF"]
        if [t.kind for t in body_tokens] != expected:
            tok = body_tokens[0]
            raise Xb2Error(
                "XB2222",
                f"XB2 本片函数体只支持 {name}=a+b+…… 这一种求和返回形式",
                source=source,
                line=tok.line,
                col=tok.col,
            )
        if body_tokens[0].value != name or body_tokens[2].value != "a" or body_tokens[4].value != "b":
            raise Xb2Error(
                "XB2222",
                f"XB2 本片函数体须写成 {name}=a+b+……（结果赋给函数名，前两参为 a、b）",
                source=source,
                line=body_tokens[0].line,
                col=body_tokens[0].col,
            )
        i += 1
        # 函数体只接纳这一行。后续同一缩进或更深的块内容拒绝；空行/注释跳过。
        while i < len(self.lines):
            stripped = self.lines[i].strip()
            if not stripped or stripped.startswith("#"):
                i += 1
                continue
            next_indent = _indent_of(self.lines[i], i + 1, source)
            if next_indent > 0:
                raise Xb2Error(
                    "XB2223",
                    "XB2 本片每个 dif 只支持一行求和函数体，不接纳额外语句",
                    source=source,
                    line=i + 1,
                    col=1,
                )
            break
        return FunctionDef(name, MIN_ARGS, MAX_ARGS, first.line, first.col), i


def _check_expr(expr: Expr, functions: dict[str, FunctionDef], source: str) -> None:
    if isinstance(expr, IntLiteral):
        return
    fn = functions.get(expr.name)
    if fn is None:
        raise Xb2Error(
            "XB2301",
            f"调用未知函数 {expr.name}(...)",
            source=source,
            line=expr.line,
            col=expr.col,
        )
    count = len(expr.args)
    if count < fn.min_args or count > fn.max_args:
        raise Xb2Error(
            "XB2302",
            f"{expr.name} 需要 {fn.min_args} 至 {fn.max_args} 个 int 实参，实际 {count} 个",
            source=source,
            line=expr.line,
            col=expr.col,
        )
    for arg in expr.args:
        _check_expr(arg, functions, source)


def check_program(program: Program) -> None:
    """本片语义闸：保留名、重复定义、调用目标和实参数量。"""
    source = program.source
    functions: dict[str, FunctionDef] = {}
    for fn in program.functions:
        if fn.name == "printif":
            raise Xb2Error(
                "XB2303",
                "printif 是输出原语，不能重定义",
                source=source,
                line=fn.line,
                col=fn.col,
            )
        if fn.name in _KEYWORDS:
            raise Xb2Error(
                "XB2304",
                f"{fn.name} 是保留名，不能用作函数名",
                source=source,
                line=fn.line,
                col=fn.col,
            )
        if fn.name in functions:
            raise Xb2Error(
                "XB2305",
                f"函数 {fn.name} 定义了不止一次",
                source=source,
                line=fn.line,
                col=fn.col,
            )
        functions[fn.name] = fn
    for stmt in program.statements:
        _check_expr(stmt.value, functions, source)


_RUNTIME_PRELUDE = [
    "// Generated by XB2 (experimental bounded-int X front end).",
    "// Own front end and checks; borrowed C++20/g++ backend and CRT stdout/stderr.",
    "#include <charconv>",
    "#include <cstdint>",
    "#include <cstdio>",
    "#include <cstdlib>",
    "#include <fcntl.h>",
    "#include <io.h>",
    "",
    "namespace {",
    "",
    f"constexpr std::int64_t xb2_int_min = {INT_MIN};",
    f"constexpr std::int64_t xb2_int_max = {INT_MAX};",
    f"constexpr int xb2_runtime_overflow_exit = {RUNTIME_OVERFLOW_EXIT};",
    "",
    "[[noreturn]] void xb2_runtime_overflow(std::int64_t left, std::int64_t right, std::int64_t result) {",
    "    // Windows CRT 文本模式会把 LF 改成 CRLF；错误行显式用二进制模式固定为 LF。",
    "    (void)_setmode(_fileno(stderr), _O_BINARY);",
    '    std::fprintf(stderr, "runtime error ' + RUNTIME_OVERFLOW_CODE
    + ': int overflow in + (%lld + %lld = %lld); use loint\\n",',
    "                 static_cast<long long>(left), static_cast<long long>(right),",
    "                 static_cast<long long>(result));",
    "    std::fflush(stderr);",
    "    std::exit(xb2_runtime_overflow_exit);",
    "}",
    "",
    "std::int64_t xb2_add(std::int64_t left, std::int64_t right) {",
    "    // Operands are already in XB2's int range, so this int64 sum cannot overflow.",
    "    const std::int64_t result = left + right;",
    "    if (result < xb2_int_min || result > xb2_int_max) {",
    "        xb2_runtime_overflow(left, right, result);",
    "    }",
    "    return result;",
    "}",
    "",
    "void xb2_printif(std::int64_t value) {",
    "    char buf[32];",
    "    const auto result = std::to_chars(buf, buf + sizeof(buf), value);",
    "    if (result.ec == std::errc{}) {",
    "        (void)std::fwrite(buf, 1u, static_cast<std::size_t>(result.ptr - buf), stdout);",
    "        std::fflush(stdout);",
    "    }",
    "}",
    "",
]


@dataclass
class _EmissionState:
    lines: list[str]
    next_temp: int = 0

    def new_temp(self) -> str:
        name = f"xb2_t{self.next_temp}"
        self.next_temp += 1
        return name


def _emit_expr(expr: Expr, state: _EmissionState) -> str:
    """按从左到右的顺序把表达式发射成有名字的 C++ 临时量。"""
    if isinstance(expr, IntLiteral):
        return f"static_cast<std::int64_t>({expr.value})"
    arg_names = [_emit_expr(arg, state) for arg in expr.args]
    temp = state.new_temp()
    state.lines.append(
        f"    const std::int64_t {temp} = xfn_{expr.name}({', '.join(arg_names)});"
    )
    return temp


def generate_cpp(program: Program) -> str:
    """从已检查 AST 发射 C++20；求值顺序与溢出语义由 XB2 前端固定。"""
    out = list(_RUNTIME_PRELUDE)
    for fn in program.functions:
        out.extend(
            [
                "template <typename... XRest>",
                f"std::int64_t xfn_{fn.name}(std::int64_t a, std::int64_t b, XRest... rest) {{",
                "    std::int64_t total = xb2_add(a, b);",
                "    ((total = xb2_add(total, static_cast<std::int64_t>(rest))), ...);",
                "    return total;",
                "}",
                "",
            ]
        )
    out.extend([" }  // namespace".lstrip(), "", "int main() {"])
    state = _EmissionState([])
    for stmt in program.statements:
        value = _emit_expr(stmt.value, state)
        state.lines.append(f"    xb2_printif({value});")
    out.extend(state.lines)
    out.extend(["    return 0;", "}", ""])
    return "\n".join(out)


def _inside_root(path: Path) -> bool:
    try:
        path.resolve().relative_to(ROOT)
        return True
    except ValueError:
        return False


def parse_source(text: str, source: str = "<memory>") -> Program:
    return Parser(text, source).parse()


def load_program(path: str | os.PathLike[str]) -> Program:
    p = Path(path)
    source = str(p)
    try:
        raw = p.read_bytes()
    except OSError as exc:
        raise Xb2Error("XB2000", f"无法读取源文件：{exc}", source=source) from exc
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise Xb2Error("XB2003", "源文件不是合法 UTF-8", source=source) from exc
    return Parser(text, source).parse()


def _compiler() -> Path:
    env = os.environ.get("X_GXX")
    candidate = Path(env) if env else DEFAULT_GXX
    if not candidate.is_file():
        raise BackendError(f"找不到 C++ 宿主后端 g++：{candidate}（可设 X_GXX）")
    return candidate.resolve()


def build_cpp(cpp_text: str, output_path: str | os.PathLike[str]) -> Path:
    """把发射的 C++ 交给本机 g++；临时文件只写 D:\\office\\X\\.tmp。"""
    output = Path(output_path).resolve()
    if not _inside_root(output):
        raise BackendError(f"输出必须留在 D:\\office\\X 内：{output}")
    gxx = _compiler()
    tmp_root = ROOT / ".tmp"
    tmp_root.mkdir(parents=True, exist_ok=True)
    tag = uuid.uuid4().hex[:12]
    cpp_path = tmp_root / f"xb2-build-{tag}.cpp"
    raw_exe = tmp_root / f"xb2-build-{tag}.exe"
    gcc_tmp = tmp_root / "xb2-gxx-tmp"
    gcc_tmp.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    path_key = next((k for k in env if k.upper() == "PATH"), "PATH")
    old_path = env.get(path_key, "")
    env[path_key] = str(gxx.parent) + (os.pathsep + old_path if old_path else "")
    env["TMP"] = str(gcc_tmp)
    env["TEMP"] = str(gcc_tmp)
    try:
        cpp_path.write_text(cpp_text, encoding="utf-8", newline="\n")
        proc = subprocess.run(
            [str(gxx), "-std=c++20", "-O2", "-Wall", "-Wextra", "-pedantic",
             str(cpp_path), "-o", str(raw_exe)],
            capture_output=True,
            env=env,
            timeout=120,
        )
        stderr = proc.stderr.decode("utf-8", errors="replace")
        if proc.returncode != 0:
            raise BackendError(f"借用的 g++ 后端失败（退出码 {proc.returncode}）：\n{stderr}")
        output.parent.mkdir(parents=True, exist_ok=True)
        os.replace(raw_exe, output)
        return output
    except subprocess.TimeoutExpired as exc:
        raise BackendError("借用的 g++ 后端超时（120 秒）") from exc
    finally:
        for artifact in (cpp_path, raw_exe):
            try:
                artifact.unlink(missing_ok=True)
            except OSError:
                pass


def build_source(source: str | os.PathLike[str], output: str | os.PathLike[str]) -> Path:
    program = load_program(source)
    return build_cpp(generate_cpp(program), output)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="xb2.py", description="XB2 实验：有界 int 的 X 前端 + 借宿主 g++ 后端"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    emit = sub.add_parser("emit-cpp", help="只发射 C++ 文本，不调用 g++")
    emit.add_argument("source")
    emit.add_argument("-o", "--output")
    build = sub.add_parser("build", help="发射 C++ 并由 g++ 生成原生 .exe")
    build.add_argument("source")
    build.add_argument("-o", "--output", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "emit-cpp":
            program = load_program(args.source)
            cpp = generate_cpp(program)
            if args.output:
                out = Path(args.output).resolve()
                if not _inside_root(out):
                    raise BackendError(f"输出必须留在 D:\\office\\X 内：{out}")
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(cpp, encoding="utf-8", newline="\n")
                print(f"WROTE {out}")
            else:
                sys.stdout.write(cpp)
            return 0
        out = build_source(args.source, args.output)
        print(f"BUILT {out}")
        return 0
    except Xb2Error as exc:
        print(exc.render(), file=sys.stderr)
        return 2
    except BackendError as exc:
        print(f"backend: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
