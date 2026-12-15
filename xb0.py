#!/usr/bin/env python3
"""XB0：X 的第一次“半原编译器”接线实验。

这是一项小实验，不是完整 X 编译器：
- 自有：词法、缩进语法树、极小语义检查、C++ 发射器；
- 借宿主（计划退出）：GNU g++ 16.2.0 负责 C++ 后端、优化、汇编与链接；
- 借宿主运行时（计划退出）：生成的 C++ 只用标准库 fwrite 实现本片的 printif。

XB0 的限定语言只接受 `dif` 零参数函数、函数调用和 `printif("字面量")`。
语法是为本实验选定的最小工作假设，不代表 X1 已冻结语法。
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

_IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_KEYWORDS = {
    "dif", "printif", "int", "if", "ifs", "elif", "else", "for", "while",
    "ste", "list", "scunif", "ifinput", "andifs", "loint", "fulaot",
    "fulaots", "dabou", "afts", "ifos", "rootos", "rtos", "return",
}


class XbError(Exception):
    """可定位的前端或语义错误（退出码 2）。"""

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
    """借来的宿主后端失败（退出码 3）；不是 XB0 自有前端的诊断码。"""


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    line: int
    col: int


@dataclass(frozen=True)
class PrintStmt:
    text: str
    line: int
    col: int


@dataclass(frozen=True)
class CallStmt:
    name: str
    line: int
    col: int


@dataclass(frozen=True)
class Function:
    name: str
    body: tuple[PrintStmt | CallStmt, ...]
    line: int
    col: int


@dataclass(frozen=True)
class Program:
    functions: tuple[Function, ...]
    source: str


def _lex_line(text: str, line_no: int, base_col: int, source: str) -> list[Token]:
    """把一个逻辑行变成记号；字符串字面量解码为 Unicode 文本。"""
    tokens: list[Token] = []
    i = 0
    n = len(text)
    punctuation = {"(": "LPAREN", ")": "RPAREN", ":": "COLON"}
    escapes = {"\\": "\\", '"': '"', "n": "\n", "r": "\r", "t": "\t", "0": "\0"}
    while i < n:
        ch = text[i]
        col = base_col + i
        if ch in " \t":
            if ch == "\t":
                raise XbError("XB1104", "本实验只接受空格缩进，不接受制表符",
                              source=source, line=line_no, col=col)
            i += 1
            continue
        if ch == "#":  # 行尾注释
            break
        if ch in punctuation:
            tokens.append(Token(punctuation[ch], ch, line_no, col))
            i += 1
            continue
        if ch == '"':
            start_col = col
            i += 1
            chars: list[str] = []
            while i < n and text[i] != '"':
                ch = text[i]
                if ch != "\\":
                    chars.append(ch)
                    i += 1
                    continue
                i += 1
                if i >= n:
                    break
                esc = text[i]
                if esc not in escapes:
                    raise XbError("XB1106", f"字符串里不支持的转义 \\{esc}",
                                  source=source, line=line_no, col=base_col + i)
                chars.append(escapes[esc])
                i += 1
            if i >= n or text[i] != '"':
                raise XbError("XB1106", "字符串没有闭合的双引号",
                              source=source, line=line_no, col=start_col)
            tokens.append(Token("STRING", "".join(chars), line_no, start_col))
            i += 1
            continue
        match = _IDENT_RE.match(text, i)
        if match:
            tokens.append(Token("IDENT", match.group(0), line_no, col))
            i = match.end()
            continue
        raise XbError("XB1101", f"本实验不认识的字符 {ch!r}",
                      source=source, line=line_no, col=col)
    eof_col = base_col + n
    tokens.append(Token("EOF", "", line_no, eof_col))
    return tokens


def _expect(
    tokens: list[Token], i: int, kind: str, code: str, message: str, source: str
) -> Token:
    token = tokens[i]
    if token.kind != kind:
        raise XbError(code, message, source=source, line=token.line, col=token.col)
    return token


def _indent_of(raw: str, line_no: int, source: str) -> int:
    leading = raw[: len(raw) - len(raw.lstrip())]
    if "\t" in leading:
        raise XbError("XB1104", "本实验只接受空格缩进，不接受制表符",
                      source=source, line=line_no, col=raw.index("\t") + 1)
    return len(leading)


class Parser:
    def __init__(self, text: str, source: str) -> None:
        self.source = source
        self.lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")

    def parse(self) -> Program:
        lines = self.lines
        i = 0
        # 模式头仍沿用 X0 的工作假设；XB0 只做 headed。
        while i < len(lines) and not lines[i].strip():
            i += 1
        if i >= len(lines) or not lines[i].strip().startswith("#x"):
            line_no = min(i + 1, len(lines))
            raise XbError("XB1001", "第一行非空行须是 #x headed", source=self.source,
                          line=line_no, col=1)
        header = lines[i].strip()
        if header != "#x headed":
            raise XbError("XB1002", "XB0 本实验只接受 #x headed 模式头",
                          source=self.source, line=i + 1, col=1)
        i += 1
        functions: list[Function] = []
        while i < len(lines):
            raw = lines[i]
            stripped = raw.strip()
            if not stripped or stripped.startswith("#"):
                i += 1
                continue
            indent = _indent_of(raw, i + 1, self.source)
            if indent != 0:
                raise XbError("XB1105", "顶层只允许 dif 函数定义，不能有意外缩进",
                              source=self.source, line=i + 1, col=1)
            tokens = _lex_line(raw, i + 1, 1, self.source)
            if tokens[0].kind != "IDENT" or tokens[0].value != "dif":
                raise XbError("XB1102", "顶层语句只支持 dif 函数定义",
                              source=self.source, line=i + 1, col=tokens[0].col)
            first = _expect(tokens, 1, "IDENT", "XB1102", "dif 后缺少函数名", self.source)
            name = first.value
            _expect(tokens, 2, "LPAREN", "XB1102", "函数名后须有 (", self.source)
            if tokens[3].kind != "RPAREN":
                raise XbError("XB1102", "XB0 只支持零参数 dif；带参函数尚未纳入本实验",
                              source=self.source, line=tokens[3].line, col=tokens[3].col)
            _expect(tokens, 4, "COLON", "XB1102", "dif 头部末尾须有 :", self.source)
            _expect(tokens, 5, "EOF", "XB1102", "dif 头部以 : 结束，函数体须另起缩进行",
                    self.source)
            fn_line, fn_col = first.line, first.col
            i += 1
            while i < len(lines) and (not lines[i].strip() or lines[i].lstrip().startswith("#")):
                i += 1
            if i >= len(lines):
                raise XbError("XB1105", f"dif {name} 缺少缩进函数体",
                              source=self.source, line=fn_line, col=fn_col)
            body_indent = _indent_of(lines[i], i + 1, self.source)
            if body_indent == 0:
                raise XbError("XB1105", f"dif {name} 的函数体须缩进",
                              source=self.source, line=i + 1, col=1)
            body: list[PrintStmt | CallStmt] = []
            while i < len(lines):
                raw = lines[i]
                stripped = raw.strip()
                if not stripped or stripped.startswith("#"):
                    i += 1
                    continue
                indent = _indent_of(raw, i + 1, self.source)
                if indent == 0:
                    break
                if indent != body_indent:
                    raise XbError("XB1105", "本实验的函数体只能有一层缩进，同一函数内缩进须一致",
                                  source=self.source, line=i + 1, col=1)
                toks = _lex_line(raw[indent:], i + 1, indent + 1, self.source)
                first = toks[0]
                if first.kind != "IDENT":
                    raise XbError("XB1103", "函数体只支持 printif(\"文本\") 或零参数函数调用",
                                  source=self.source, line=first.line, col=first.col)
                if first.value == "dif":
                    raise XbError("XB1103", "本实验不支持嵌套 dif；函数定义只能位于顶层",
                                  source=self.source, line=first.line, col=first.col)
                if first.value == "printif":
                    _expect(toks, 1, "LPAREN", "XB3001", "printif 后须有 (", self.source)
                    if toks[2].kind != "STRING":
                        raise XbError("XB3001", "本片 printif 只接受一个双引号字符串字面量",
                                      source=self.source, line=toks[2].line, col=toks[2].col)
                    _expect(toks, 3, "RPAREN", "XB3001", "printif 的字面量后须有 )",
                            self.source)
                    _expect(toks, 4, "EOF", "XB3001", "printif(...) 后不能再跟内容", self.source)
                    body.append(PrintStmt(toks[2].value, first.line, first.col))
                else:
                    _expect(toks, 1, "LPAREN", "XB3002", "调用须写成 name()", self.source)
                    if toks[2].kind != "RPAREN":
                        raise XbError("XB3002", "XB0 只支持零参数调用，实参语法尚未纳入本实验",
                                      source=self.source, line=toks[2].line, col=toks[2].col)
                    _expect(toks, 3, "EOF", "XB3002", "name() 后不能再跟内容", self.source)
                    body.append(CallStmt(first.value, first.line, first.col))
                i += 1
            functions.append(Function(name, tuple(body), fn_line, fn_col))
        program = Program(tuple(functions), self.source)
        check_program(program)
        return program


def check_program(program: Program) -> None:
    """极小语义闸：重名/保留名/入口/调用目标。"""
    source = program.source
    functions: dict[str, Function] = {}
    for fn in program.functions:
        if fn.name == "printif":
            raise XbError("XB2101", "printif 是编译器的输出原语，不能在 XB0 里重定义",
                          source=source, line=fn.line, col=fn.col)
        if fn.name in _KEYWORDS:
            raise XbError("XB2102", f"{fn.name} 是保留名，不能用作函数名",
                          source=source, line=fn.line, col=fn.col)
        if fn.name in functions:
            raise XbError("XB2103", f"函数 {fn.name} 定义了不止一次",
                          source=source, line=fn.line, col=fn.col)
        functions[fn.name] = fn
    if "main" not in functions:
        raise XbError("XB2104", "程序缺少入口函数 dif main():", source=source, line=1, col=1)
    for fn in program.functions:
        for stmt in fn.body:
            if isinstance(stmt, CallStmt) and stmt.name not in functions:
                raise XbError("XB2201", f"调用未知函数 {stmt.name}()",
                              source=source, line=stmt.line, col=stmt.col)


def generate_cpp(program: Program) -> str:
    """从已过语义闸的 AST 发射可读的 C++17；后端交给 g++。"""
    literals: list[bytes] = []
    bodies: list[str] = []
    for fn in program.functions:
        bodies.append(f"static void xfn_{fn.name}() {{")
        for stmt in fn.body:
            if isinstance(stmt, PrintStmt):
                idx = len(literals)
                literals.append(stmt.text.encode("utf-8"))
                bodies.append(f"    xb0_printif(xb0_lit_{idx}, sizeof(xb0_lit_{idx}) - 1u);")
            else:
                bodies.append(f"    xfn_{stmt.name}();")
        bodies.append("}")
        bodies.append("")
    out = [
        "// Generated by XB0 (experimental). Own front end; borrowed C++ backend/runtime.",
        "#include <cstddef>",
        "#include <cstdio>",
        "#if defined(_WIN32)",
        "#include <fcntl.h>",
        "#include <io.h>",
        "#endif",
        "",
        "namespace {",
        "",
        "void xb0_printif(const unsigned char* data, std::size_t size) {",
        "    if (size != 0u) {",
        "        const std::size_t written = std::fwrite(data, 1u, size, stdout);",
        "        (void)written;",
        "    }",
        "}",
        "",
    ]
    for idx, data in enumerate(literals):
        payload = list(data) + [0]
        out.append(f"static const unsigned char xb0_lit_{idx}[] = {{")
        for start in range(0, len(payload), 16):
            row = ", ".join(f"0x{b:02X}u" for b in payload[start:start + 16])
            out.append(f"    {row},")
        out.append("};")
        out.append("")
    for fn in program.functions:
        out.append(f"static void xfn_{fn.name}();")
    out.append("")
    out.extend(bodies)
    out.extend([
        "}  // namespace",
        "",
        "int main() {",
        "#if defined(_WIN32)",
        "    // printif 在 XB0 本片中按字节输出；借来的 CRT 也只借这一步临时开关。",
        "    (void)_setmode(_fileno(stdout), _O_BINARY);",
        "#endif",
        "    xfn_main();",
        "    return 0;",
        "}",
        "",
    ])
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
    """把发射的 C++ 交给本机 g++；所有临时文件留在 D:\\office\\X\\.tmp。"""
    output = Path(output_path).resolve()
    if not _inside_root(output):
        raise BackendError(f"输出必须留在 D:\\office\\X 内：{output}")
    gxx = _compiler()
    tmp_root = ROOT / ".tmp"
    tmp_root.mkdir(parents=True, exist_ok=True)
    tag = uuid.uuid4().hex[:12]
    cpp_path = tmp_root / f"xb0-build-{tag}.cpp"
    raw_exe = tmp_root / f"xb0-build-{tag}.exe"
    gcc_tmp = tmp_root / "xb0-gxx-tmp"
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
        prog="xb0.py", description="XB0 实验：自有极小前端 + 借宿主 g++ 后端"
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
