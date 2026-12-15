#!/usr/bin/env python3
"""XB1：X 的第一个可计算小切片（实验，不是完整 X）。

Aster 已确认下面这个最小程序合法，输出应为 6：

    dif sum（int/int……）：
        sum=a+b+……
    printif（sum（1，2，3））

本片自有的部分：词法、语法树、极小的函数/调用/实参个数检查、C++ 文本发射。
借宿主（计划退出）：GNU g++ 负责 C++ 后端与原生链接，CRT 的 stdout 承担输出。

边界（DSH 实验口径，未冻结为 X1 规范）：
- 只支持有头形状 `dif 名称（int/int……）：`，至少两个 int 实参，之后不限量；
- 函数体只有 `名称=a+b+……`，表示从左到右把全部实参相加；
- 顶层只有整型 `printif(...)`，输出无符号十进制、不自动换行；可调用已定义的函数；
- 数值暂为非负十进制字面量与 64 位无符号模加法；没有变量、控制流、str/list/float。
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
UINT64_MAX = (1 << 64) - 1
MIN_VARIADIC_ARGS = 2

_IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_DIGITS_RE = re.compile(r"[0-9]+")
_KEYWORDS = {
    "dif", "printif", "int", "if", "ifs", "elif", "else", "for", "while",
    "wlier", "ste", "str", "list", "scunif", "ifinput", "andifs", "loint",
    "fulaot", "fulaots", "dabou", "falot", "float", "afts", "ifos", "rootos",
    "rtos", "return",
}
_PUNCT = {
    "(": "LPAREN", "（": "LPAREN",
    ")": "RPAREN", "）": "RPAREN",
    ":": "COLON", "：": "COLON",
    ",": "COMMA", "，": "COMMA",
    "/": "SLASH",
    "+": "PLUS",
    "=": "ASSIGN",
}


class XbError(Exception):
    """XB1 可定位的前端/检查错误（退出码 2）。"""

    def __init__(
        self, code: str, message: str, *, source: str | None = None,
        line: int | None = None, col: int | None = None,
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
    """借来的宿主后端失败（退出码 3）；不属于 XB1 自有前端。"""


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
class VariadicSum:
    """`dif 名称（int/int……）：` 小切片的函数定义。"""

    name: str
    min_args: int
    line: int
    col: int


@dataclass(frozen=True)
class PrintStmt:
    value: Expr
    line: int
    col: int


@dataclass(frozen=True)
class Program:
    functions: tuple[VariadicSum, ...]
    statements: tuple[PrintStmt, ...]
    source: str


def _lex_line(text: str, line_no: int, base_col: int, source: str) -> list[Token]:
    """把一行做成记号；接受 Aster 示例里的全角括号/冒号与省略号。"""
    tokens: list[Token] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        col = base_col + i
        if ch in " \t":
            if ch == "\t":
                raise XbError("XB1104", "XB1 只接受空格缩进，不接受制表符",
                              source=source, line=line_no, col=col)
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
            tokens.append(Token("ELLIPSIS", "...", line_no, col))
            i += 3
            continue
        if ch in _PUNCT:
            tokens.append(Token(_PUNCT[ch], ch, line_no, col))
            i += 1
            continue
        if ch == '"' or ch == "'":
            raise XbError("XB1102", "XB1 计算小切片暂不接纳字符串字面量",
                          source=source, line=line_no, col=col)
        if "0" <= ch <= "9":
            match = _DIGITS_RE.match(text, i)
            assert match is not None
            raw = match.group(0)
            value = int(raw, 10)
            if value > UINT64_MAX:
                raise XbError("XB1103", "整数字面量超过本片 64 位无符号范围",
                              source=source, line=line_no, col=col)
            tokens.append(Token("INT", raw, line_no, col))
            i = match.end()
            continue
        match = _IDENT_RE.match(text, i)
        if match:
            tokens.append(Token("IDENT", match.group(0), line_no, col))
            i = match.end()
            continue
        raise XbError("XB1101", f"XB1 不认识的字符 {ch!r}",
                      source=source, line=line_no, col=col)
    tokens.append(Token("EOF", "", line_no, base_col + n))
    return tokens


def _indent_of(raw: str, line_no: int, source: str) -> int:
    leading = raw[: len(raw) - len(raw.lstrip())]
    if "\t" in leading:
        raise XbError("XB1104", "XB1 只接受空格缩进，不接受制表符",
                      source=source, line=line_no, col=raw.index("\t") + 1)
    return len(leading)


def _expect(
    tokens: list[Token], i: int, kind: str, code: str, message: str, source: str
) -> Token:
    if i >= len(tokens):
        last = tokens[-1]
        raise XbError(code, message, source=source, line=last.line, col=last.col)
    token = tokens[i]
    if token.kind != kind:
        hint = f"（遇到 {token.value!r}）" if token.kind != "EOF" else "（已到行尾）"
        raise XbError(code, message + hint, source=source, line=token.line, col=token.col)
    return token


def _parse_expr(tokens: list[Token], i: int, source: str) -> tuple[Expr, int]:
    token = tokens[i] if i < len(tokens) else tokens[-1]
    if token.kind == "INT":
        return IntLiteral(int(token.value, 10), token.line, token.col), i + 1
    if token.kind != "IDENT":
        raise XbError("XB1203", "这里需要非负整数字面量或函数调用",
                      source=source, line=token.line, col=token.col)
    name = token.value
    _expect(tokens, i + 1, "LPAREN", "XB1204", f"{name} 后须有 ( 开始实参表", source)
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
        _expect(tokens, j, "RPAREN", "XB1204", f"{name}(...) 缺少右括号", source)
        j += 1
    return CallExpr(name, tuple(args), token.line, token.col), j


class Parser:
    def __init__(self, text: str, source: str) -> None:
        self.source = source
        self.lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")

    def _skip_blank_comments(self, i: int) -> int:
        while i < len(self.lines):
            stripped = self.lines[i].strip()
            if stripped and not stripped.startswith("#"):
                break
            i += 1
        return i

    def parse(self) -> Program:
        lines = self.lines
        i = 0
        while i < len(lines) and not lines[i].strip():
            i += 1
        # 示例本身没有模式头。为了与 XB0 源码兼容，可选接受 #x headed；
        # 明确写出 headless 仍拒绝，免得把无头误说成这一片已支持。
        if i < len(lines) and lines[i].strip().startswith("#x"):
            header = lines[i].strip()
            if header != "#x headed":
                raise XbError("XB1002", "XB1 本片只接受有头程序；#x headed 可省略，其他模式头不支持",
                              source=self.source, line=i + 1, col=1)
            i += 1
        functions: list[VariadicSum] = []
        statements: list[PrintStmt] = []
        while True:
            i = self._skip_blank_comments(i)
            if i >= len(lines):
                break
            raw = lines[i]
            indent = _indent_of(raw, i + 1, self.source)
            if indent != 0:
                raise XbError("XB1205", "顶层只允许 dif 定义或 printif，不能有意外缩进",
                              source=self.source, line=i + 1, col=1)
            tokens = _lex_line(raw, i + 1, 1, self.source)
            first = tokens[0]
            if first.kind != "IDENT":
                raise XbError("XB1201", "顶层只支持 dif 函数定义与 printif 语句",
                              source=self.source, line=first.line, col=first.col)
            if first.value == "dif":
                fn, i = self._parse_function(tokens, i)
                functions.append(fn)
            elif first.value == "printif":
                stmt = self._parse_printif(tokens)
                statements.append(stmt)
                i += 1
            else:
                raise XbError("XB1201", "XB1 顶层只支持 dif 函数定义与 printif 语句",
                              source=self.source, line=first.line, col=first.col)
        if not functions and not statements:
            raise XbError("XB1001", "XB1 源程序为空：至少需要一条顶层语句或函数定义",
                          source=self.source, line=1, col=1)
        program = Program(tuple(functions), tuple(statements), self.source)
        check_program(program)
        return program

    def _parse_printif(self, tokens: list[Token]) -> PrintStmt:
        first = tokens[0]
        _expect(tokens, 1, "LPAREN", "XB1211", "printif 后须有 (", self.source)
        expr, j = _parse_expr(tokens, 2, self.source)
        _expect(tokens, j, "RPAREN", "XB1211", "printif(...) 缺少右括号", self.source)
        _expect(tokens, j + 1, "EOF", "XB1211", "printif(...) 后不能再跟内容", self.source)
        return PrintStmt(expr, first.line, first.col)

    def _parse_function(self, tokens: list[Token], i: int) -> tuple[VariadicSum, int]:
        source = self.source
        first = tokens[0]
        name_tok = _expect(tokens, 1, "IDENT", "XB1220", "dif 后缺少函数名", source)
        _expect(tokens, 2, "LPAREN", "XB1220", "函数名后须有 ( 开始参数类型", source)
        j = 3
        types: list[str] = []
        type_tok = _expect(tokens, j, "IDENT", "XB1220", "括号里须先写参数类型 int", source)
        if type_tok.value != "int":
            raise XbError("XB1221", "XB1 本片只支持 int 参数；暂不支持 float/falot",
                          source=source, line=type_tok.line, col=type_tok.col)
        types.append(type_tok.value)
        j += 1
        while j < len(tokens) and tokens[j].kind == "SLASH":
            j += 1
            type_tok = _expect(tokens, j, "IDENT", "XB1220", "/ 后缺少参数类型 int", source)
            if type_tok.value != "int":
                raise XbError("XB1221", "XB1 本片只支持 int 参数；暂不支持 float/falot",
                              source=source, line=type_tok.line, col=type_tok.col)
            types.append(type_tok.value)
            j += 1
        has_ellipsis = j < len(tokens) and tokens[j].kind == "ELLIPSIS"
        if has_ellipsis:
            j += 1
        _expect(tokens, j, "RPAREN", "XB1220", "dif 参数类型列表缺少右括号", source)
        _expect(tokens, j + 1, "COLON", "XB1220", "dif 头部末尾须有 :", source)
        _expect(tokens, j + 2, "EOF", "XB1220", "dif 头部以 : 结束，函数体须另起缩进行", source)
        if len(types) != MIN_VARIADIC_ARGS or not has_ellipsis:
            raise XbError("XB1220", "XB1 本片只接受已确认的 dif 名称（int/int……）： 形状",
                          source=source, line=first.line, col=first.col)
        name = name_tok.value
        i += 1
        i = self._skip_blank_comments(i)
        if i >= len(self.lines):
            raise XbError("XB1206", f"dif {name} 缺少缩进函数体",
                          source=source, line=first.line, col=first.col)
        body_indent = _indent_of(self.lines[i], i + 1, source)
        if body_indent == 0:
            raise XbError("XB1206", f"dif {name} 的函数体须缩进",
                          source=source, line=i + 1, col=1)
        body_tokens = _lex_line(self.lines[i][body_indent:], i + 1, body_indent + 1, source)
        expected = ["IDENT", "ASSIGN", "IDENT", "PLUS", "IDENT", "PLUS", "ELLIPSIS", "EOF"]
        if [t.kind for t in body_tokens] != expected:
            tok = body_tokens[0]
            raise XbError("XB1222", f"XB1 本片函数体只支持 {name}=a+b+…… 这一种求和返回形式",
                          source=source, line=tok.line, col=tok.col)
        if body_tokens[0].value != name or body_tokens[2].value != "a" or body_tokens[4].value != "b":
            raise XbError("XB1222", f"XB1 本片函数体须写成 {name}=a+b+……（结果赋给函数名）",
                          source=source, line=body_tokens[0].line, col=body_tokens[0].col)
        i += 1
        # 函数体只接纳这一行。后续同一缩进的块内容拒绝；回顶层空行/注释跳过。
        while i < len(self.lines):
            stripped = self.lines[i].strip()
            if not stripped or stripped.startswith("#"):
                i += 1
                continue
            next_indent = _indent_of(self.lines[i], i + 1, source)
            if next_indent > 0:
                raise XbError("XB1223", "XB1 本片每个 dif 只支持一行求和函数体，不接纳额外语句",
                              source=source, line=i + 1, col=1)
            break
        return VariadicSum(name, MIN_VARIADIC_ARGS, first.line, first.col), i


def _check_expr(expr: Expr, functions: dict[str, VariadicSum], source: str) -> None:
    if isinstance(expr, IntLiteral):
        return
    if isinstance(expr, CallExpr):
        fn = functions.get(expr.name)
        if fn is None:
            raise XbError("XB1301", f"调用未知函数 {expr.name}(...)",
                          source=source, line=expr.line, col=expr.col)
        if len(expr.args) < fn.min_args:
            raise XbError("XB1302", f"{expr.name} 至少需要 {fn.min_args} 个 int 实参，实际 {len(expr.args)} 个",
                          source=source, line=expr.line, col=expr.col)
        for arg in expr.args:
            _check_expr(arg, functions, source)


def check_program(program: Program) -> None:
    """极小语义闸：函数名、重复定义、调用目标与实参个数。"""
    source = program.source
    functions: dict[str, VariadicSum] = {}
    for fn in program.functions:
        if fn.name == "printif":
            raise XbError("XB2101", "printif 是输出原语，不能重定义",
                          source=source, line=fn.line, col=fn.col)
        if fn.name in _KEYWORDS:
            raise XbError("XB2102", f"{fn.name} 是保留名，不能用作函数名",
                          source=source, line=fn.line, col=fn.col)
        if fn.name in functions:
            raise XbError("XB2103", f"函数 {fn.name} 定义了不止一次",
                          source=source, line=fn.line, col=fn.col)
        functions[fn.name] = fn
    for stmt in program.statements:
        _check_expr(stmt.value, functions, source)


def _emit_expr(expr: Expr) -> str:
    if isinstance(expr, IntLiteral):
        return f"std::uint64_t{{{expr.value}ULL}}"
    args = ", ".join(_emit_expr(arg) for arg in expr.args)
    return f"xfn_{expr.name}({args})"


def generate_cpp(program: Program) -> str:
    """从已检查的 AST 发射 C++20；函数模板的余下实参对应 X 的省略号。"""
    out = [
        "// Generated by XB1 (experimental X int variadic-sum slice).",
        "// Own front end; borrowed C++20/g++ backend and stdout CRT.",
        "#include <charconv>",
        "#include <cstddef>",
        "#include <cstdint>",
        "#include <cstdio>",
        "",
        "namespace {",
        "",
        "void xb1_printif(std::uint64_t value) {",
        "    char buf[32];",
        "    const auto result = std::to_chars(buf, buf + sizeof(buf), value);",
        "    if (result.ec == std::errc{}) {",
        "        (void)std::fwrite(buf, 1u, static_cast<std::size_t>(result.ptr - buf), stdout);",
        "    }",
        "}",
        "",
    ]
    for fn in program.functions:
        out.extend([
            "template <typename... XRest>",
            f"static std::uint64_t xfn_{fn.name}(std::uint64_t a, std::uint64_t b, XRest... rest) {{",
            "    std::uint64_t total = a + b;",
            "    ((total = total + static_cast<std::uint64_t>(rest)), ...);",
            "    return total;",
            "}",
            "",
        ])
    out.extend([
        "}  // namespace",
        "",
        "int main() {",
    ])
    for stmt in program.statements:
        out.append(f"    xb1_printif({_emit_expr(stmt.value)});")
    out.extend(["    return 0;", "}", ""])
    return "\n".join(out)


def _inside_root(path: Path) -> bool:
    try:
        path.resolve().relative_to(ROOT)
        return True
    except ValueError:
        return False


def load_program(path: str | os.PathLike[str]) -> Program:
    p = Path(path)
    source = str(p)
    try:
        raw = p.read_bytes()
    except OSError as exc:
        raise XbError("XB1000", f"无法读取源文件：{exc}", source=source) from exc
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise XbError("XB1003", "源文件不是合法 UTF-8", source=source) from exc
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
    cpp_path = tmp_root / f"xb1-build-{tag}.cpp"
    raw_exe = tmp_root / f"xb1-build-{tag}.exe"
    gcc_tmp = tmp_root / "xb1-gxx-tmp"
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
            capture_output=True, env=env, timeout=120,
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
        prog="xb1.py", description="XB1 实验：自有 X 前端 + 借宿主 g++ 后端"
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
    except XbError as exc:
        print(exc.render(), file=sys.stderr)
        return 2
    except BackendError as exc:
        print(f"backend: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
