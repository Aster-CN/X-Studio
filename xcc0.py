#!/usr/bin/env python3
"""xcc0 — X 编程语言自有种子编译器（S0 / S1 / S2）。

这是自有前端/类型检查/IR/代码生成的连续纵切，不是完整 X 编译器：
  * 输入：``#x headed`` 开头的 .x；目前只实现 headed 的有符号 32 位 int 子集；
  * S0：int main、局部变量、printif、while、if/elif/else、return、算术与比较；
  * S1：多个 int 函数、最多四个参数、前向调用、递归/互递归、嵌套调用；
  * S2：C 式 for、break/continue、语句级复合赋值、i++/i--、/ 与 %；
  * 仍不支持 float/str 类型变量、数组、指针、无头模式或完整标准库；
  * 函数名/类型名采用 Aster 最终审定拼写；S2 的循环/算术细节是待冻结的
    DSH 工程假设，不代表 Aster 已批准 Q-01～Q-06。

流水线：自有 Lexer -> Parser -> TypeChecker/IR -> x86-64 汇编代码生成。
只有 GNU as / ld 是外部系统工具（过渡期 A-03 允许），不调用 g++、clang、
CPython 或第三方包来翻译/执行用户程序。生成物是真实 Windows x86-64 PE
可执行文件；printif 的种子运行时目前由编译器生成的汇编助手完成，以后
要用 X 写回自有标准库，不能把它冒充已完成的标准库。

本文件不修改 Aster 手写的定义 Word。语法与运行时边界是 DSH 的实现性
工作假设，未经 Aster 冻结；证据见 docs/evidence/ 的 Xcc0 系列。
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parent
DEFAULT_TOOL_DIR = Path(r"D:\Dev\C-MSYS\ucrt64\bin")
INT_MIN = -(2**31)
INT_MAX = 2**31 - 1
RESERVED = {
    "int", "float", "str", "while", "for", "if", "elif", "else",
    "return", "printif", "dif", "rootos", "break", "continue",
}


class XccError(Exception):
    """A source diagnostic or toolchain/environment error with a stable code."""

    def __init__(self, code: str, message: str, line: int | None = None,
                 col: int | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.line = line
        self.col = col

    def render(self, source_name: str = "<x>") -> str:
        if self.line is None:
            return f"xcc0: error {self.code}: {self.message}"
        return f"{source_name}:{self.line}:{self.col}: error {self.code}: {self.message}"


# ---------------------------------------------------------------------------
# Lexer
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Token:
    kind: str
    text: str
    line: int
    col: int
    value: Any = None


HEADER = "#x headed"


def mask_mode_header(source: str) -> str:
    """Validate the headed mode line and blank it without moving positions."""
    lines = source.splitlines(keepends=True)
    for idx, line in enumerate(lines):
        if line.strip():
            stripped = line.strip()
            if stripped == HEADER:
                masked = "".join("\n" if ch == "\n" else "\r" if ch == "\r" else " "
                                 for ch in line)
                lines[idx] = masked
                return "".join(lines)
            if stripped == "#x headless":
                raise XccError("XCC1002",
                               "headless mode is reserved but not implemented in xcc0 yet",
                               idx + 1, 1)
            raise XccError("XCC1001",
                           "xcc0 requires the first non-empty line to be exactly '#x headed'",
                           idx + 1, 1)
    raise XccError("XCC1001", "missing '#x headed' mode line", 1, 1)


class Lexer:
    TWO_CHAR = (
        "==", "!=", "<=", ">=", "&&", "||",
        "+=", "-=", "*=", "/=", "%=", "++", "--",
    )
    ONE_CHAR = set("(){};,+-*/%<>=!")

    def __init__(self, source: str) -> None:
        self.source = source
        self.i = 0
        self.line = 1
        self.col = 1

    def peek(self, n: int = 0) -> str | None:
        j = self.i + n
        return self.source[j] if j < len(self.source) else None

    def advance(self) -> str:
        ch = self.source[self.i]
        self.i += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def tokens(self) -> list[Token]:
        out: list[Token] = []
        while self.i < len(self.source):
            ch = self.peek()
            assert ch is not None
            if ch in " \t\r\n":
                self.advance()
                continue
            start_line, start_col = self.line, self.col
            if ch == "/" and self.peek(1) == "/":
                while self.peek() not in ("\n", None):
                    self.advance()
                continue
            if ch == "/" and self.peek(1) == "*":
                self.advance()
                self.advance()
                while True:
                    if self.peek() is None:
                        raise XccError("XCC1003", "unterminated block comment",
                                       start_line, start_col)
                    if self.peek() == "*" and self.peek(1) == "/":
                        self.advance()
                        self.advance()
                        break
                    self.advance()
                continue
            if ch.isascii() and ch.isdigit():
                text = ""
                while (c := self.peek()) is not None and c.isascii() and c.isdigit():
                    text += self.advance()
                out.append(Token("INT", text, start_line, start_col, int(text)))
                continue
            if (ch.isascii() and (ch.isalpha() or ch == "_")):
                text = ""
                while (c := self.peek()) is not None and c.isascii() and (c.isalnum() or c == "_"):
                    text += self.advance()
                out.append(Token("IDENT", text, start_line, start_col, text))
                continue
            if ch == '"':
                value = self._string(start_line, start_col)
                out.append(Token("STR", "<string>", start_line, start_col, value))
                continue
            two = ch + (self.peek(1) or "")
            if two in self.TWO_CHAR:
                self.advance()
                self.advance()
                out.append(Token("PUNCT", two, start_line, start_col, two))
                continue
            if ch in self.ONE_CHAR:
                self.advance()
                out.append(Token("PUNCT", ch, start_line, start_col, ch))
                continue
            raise XccError("XCC1004", f"unexpected character {ch!r} in xcc0",
                           start_line, start_col)
        out.append(Token("EOF", "<eof>", self.line, self.col))
        return out

    def _string(self, start_line: int, start_col: int) -> bytes:
        self.advance()  # opening quote
        data = bytearray()
        escapes = {"n": b"\n", "t": b"\t", "r": b"\r", "\\": b"\\",
                   '"': b'"', "'": b"'", "0": b"\x00"}
        while True:
            ch = self.peek()
            if ch is None or ch in "\r\n":
                raise XccError("XCC1005", "unterminated string literal",
                               start_line, start_col)
            if ch == '"':
                self.advance()
                return bytes(data)
            if ch == "\\":
                esc_line, esc_col = self.line, self.col
                self.advance()
                esc = self.peek()
                if esc is None:
                    raise XccError("XCC1005", "unterminated string literal",
                                   start_line, start_col)
                if esc in escapes:
                    self.advance()
                    data.extend(escapes[esc])
                    continue
                if esc == "x":
                    self.advance()
                    digits = ""
                    for _ in range(2):
                        d = self.peek()
                        if d is None or d not in "0123456789abcdefABCDEF":
                            raise XccError("XCC1006",
                                           "\\x escape needs two hexadecimal digits",
                                           esc_line, esc_col)
                        digits += self.advance()
                    data.append(int(digits, 16))
                    continue
                raise XccError("XCC1006", f"unsupported escape '\\{esc}'",
                               esc_line, esc_col)
            data.extend(self.advance().encode("utf-8"))


# ---------------------------------------------------------------------------
# Parser -> AST
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Program:
    functions: tuple["FunctionDecl", ...]


@dataclass(frozen=True)
class FunctionDecl:
    name: str
    name_tok: Token
    params: tuple["Param", ...]
    body: "Block"


@dataclass(frozen=True)
class Param:
    name: str
    tok: Token


@dataclass(frozen=True)
class Block:
    tok: Token
    stmts: tuple["Stmt", ...]


class Stmt:
    tok: Token


@dataclass(frozen=True)
class VarDecl(Stmt):
    tok: Token
    name: str
    init: "Expr"


@dataclass(frozen=True)
class Assign(Stmt):
    tok: Token
    name: str
    value: "Expr"


@dataclass(frozen=True)
class PrintStmt(Stmt):
    tok: Token
    value: "Expr"


@dataclass(frozen=True)
class WhileStmt(Stmt):
    tok: Token
    cond: "Expr"
    body: Stmt


@dataclass(frozen=True)
class IfStmt(Stmt):
    tok: Token
    arms: tuple[tuple["Expr", Stmt], ...]
    otherwise: Stmt | None


@dataclass(frozen=True)
class ReturnStmt(Stmt):
    tok: Token
    value: "Expr"


class Expr:
    tok: Token


@dataclass(frozen=True)
class IntLit(Expr):
    tok: Token
    value: int


@dataclass(frozen=True)
class StrLit(Expr):
    tok: Token
    value: bytes


@dataclass(frozen=True)
class VarRef(Expr):
    tok: Token
    name: str


@dataclass(frozen=True)
class Unary(Expr):
    tok: Token
    op: str
    operand: Expr


@dataclass(frozen=True)
class Binary(Expr):
    tok: Token
    op: str
    left: Expr
    right: Expr


@dataclass(frozen=True)
class CallExpr(Expr):
    tok: Token
    name: str
    args: tuple[Expr, ...]


@dataclass(frozen=True)
class ExprStmt(Stmt):
    tok: Token
    expr: Expr


@dataclass(frozen=True)
class ForStmt(Stmt):
    tok: Token
    init: Stmt | None
    cond: Expr | None
    post: Stmt | None
    body: Stmt


@dataclass(frozen=True)
class AugAssign(Stmt):
    """Statement-level compound assignment; op is +=, -=, *=, /= or %=."""

    tok: Token
    name: str
    op: str
    value: Expr


@dataclass(frozen=True)
class BreakStmt(Stmt):
    tok: Token


@dataclass(frozen=True)
class ContinueStmt(Stmt):
    tok: Token


class Parser:
    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.i = 0

    def peek(self, n: int = 0) -> Token:
        return self.tokens[min(self.i + n, len(self.tokens) - 1)]

    def advance(self) -> Token:
        tok = self.peek()
        self.i += 1
        return tok

    def at_punct(self, text: str) -> bool:
        tok = self.peek()
        return tok.kind == "PUNCT" and tok.text == text

    def at_word(self, text: str) -> bool:
        tok = self.peek()
        return tok.kind == "IDENT" and tok.text == text

    def match_punct(self, text: str) -> bool:
        if self.at_punct(text):
            self.advance()
            return True
        return False

    def expect_punct(self, text: str) -> Token:
        if not self.at_punct(text):
            self.fail(f"expected '{text}', got '{self.peek().text}'")
        return self.advance()

    def expect_name(self) -> Token:
        tok = self.peek()
        if tok.kind != "IDENT":
            self.fail(f"expected identifier, got '{tok.text}'")
        if tok.text in RESERVED:
            raise XccError("XCC2006", f"'{tok.text}' is reserved and cannot be an identifier here",
                           tok.line, tok.col)
        return self.advance()

    def fail(self, message: str, code: str = "XCC2000") -> None:
        tok = self.peek()
        raise XccError(code, message, tok.line, tok.col)

    def parse(self) -> Program:
        funcs: list[FunctionDecl] = []
        while self.peek().kind != "EOF":
            funcs.append(self.parse_function())
        if not funcs:
            self.fail("xcc0 needs one 'int main() { ... }' function", "XCC2001")
        return Program(tuple(funcs))

    def parse_type(self, what: str) -> Token:
        tok = self.peek()
        if tok.kind == "IDENT" and tok.text == "int":
            return self.advance()
        if tok.kind == "IDENT" and tok.text in ("float", "str"):
            raise XccError("XCC2005",
                           f"type '{tok.text}' is reserved for later xcc0 slices; xcc0 currently implements only int variables",
                           tok.line, tok.col)
        self.fail(f"expected int {what}, got '{tok.text}'")
        raise AssertionError("unreachable")

    def parse_function(self) -> FunctionDecl:
        self.parse_type("function return type")
        name_tok = self.expect_name()
        self.expect_punct("(")
        params: list[Param] = []
        if not self.at_punct(")"):
            while True:
                self.parse_type("parameter type")
                ptok = self.expect_name()
                params.append(Param(ptok.text, ptok))
                if not self.match_punct(","):
                    break
        self.expect_punct(")")
        body = self.parse_block()
        return FunctionDecl(name_tok.text, name_tok, tuple(params), body)

    def parse_block(self) -> Block:
        start = self.expect_punct("{")
        stmts: list[Stmt] = []
        while not self.at_punct("}"):
            if self.peek().kind == "EOF":
                raise XccError("XCC2002", "unterminated block; expected '}'",
                               start.line, start.col)
            stmts.append(self.parse_statement())
        self.advance()
        return Block(start, tuple(stmts))

    def parse_statement(self) -> Stmt:
        tok = self.peek()
        if self.at_punct("{"):
            return self.parse_block()
        if self.at_word("int"):
            self.advance()
            name_tok = self.expect_name()
            self.expect_punct("=")
            init = self.parse_expr()
            self.expect_punct(";")
            return VarDecl(name_tok, name_tok.text, init)
        if self.at_word("while"):
            self.advance()
            self.expect_punct("(")
            cond = self.parse_expr()
            self.expect_punct(")")
            return WhileStmt(tok, cond, self.parse_statement())
        if self.at_word("if"):
            return self.parse_if()
        if self.at_word("printif"):
            self.advance()
            self.expect_punct("(")
            value = self.parse_expr()
            self.expect_punct(")")
            self.expect_punct(";")
            return PrintStmt(tok, value)
        if self.at_word("return"):
            self.advance()
            value = self.parse_expr()
            self.expect_punct(";")
            return ReturnStmt(tok, value)
        if tok.kind == "IDENT":
            if tok.text in RESERVED:
                self.fail(f"'{tok.text}' is not supported as a statement in xcc0", "XCC2007")
            self.advance()
            self.expect_punct("=")
            value = self.parse_expr()
            self.expect_punct(";")
            return Assign(tok, tok.text, value)
        self.fail(f"unexpected token '{tok.text}' at start of statement", "XCC2003")
        raise AssertionError("unreachable")

    def parse_if(self) -> IfStmt:
        start = self.advance()  # if
        arms: list[tuple[Expr, Stmt]] = []
        self.expect_punct("(")
        cond = self.parse_expr()
        self.expect_punct(")")
        arms.append((cond, self.parse_statement()))
        while self.at_word("elif"):
            self.advance()
            self.expect_punct("(")
            cond = self.parse_expr()
            self.expect_punct(")")
            arms.append((cond, self.parse_statement()))
        otherwise = None
        if self.at_word("else"):
            self.advance()
            otherwise = self.parse_statement()
        return IfStmt(start, tuple(arms), otherwise)

    def parse_expr(self) -> Expr:
        return self.parse_or()

    def parse_or(self) -> Expr:
        left = self.parse_and()
        while self.at_punct("||"):
            op = self.advance()
            left = Binary(op, op.text, left, self.parse_and())
        return left

    def parse_and(self) -> Expr:
        left = self.parse_equality()
        while self.at_punct("&&"):
            op = self.advance()
            left = Binary(op, op.text, left, self.parse_equality())
        return left

    def parse_equality(self) -> Expr:
        left = self.parse_relational()
        while self.at_punct("==") or self.at_punct("!="):
            op = self.advance()
            left = Binary(op, op.text, left, self.parse_relational())
        return left

    def parse_relational(self) -> Expr:
        left = self.parse_add()
        while any(self.at_punct(x) for x in ("<", "<=", ">", ">=")):
            op = self.advance()
            left = Binary(op, op.text, left, self.parse_add())
        return left

    def parse_add(self) -> Expr:
        left = self.parse_mul()
        while self.at_punct("+") or self.at_punct("-"):
            op = self.advance()
            left = Binary(op, op.text, left, self.parse_mul())
        return left

    def parse_mul(self) -> Expr:
        left = self.parse_unary()
        while self.at_punct("*"):
            op = self.advance()
            left = Binary(op, op.text, left, self.parse_unary())
        return left

    def parse_unary(self) -> Expr:
        if any(self.at_punct(x) for x in ("+", "-", "!")):
            op = self.advance()
            operand = self.parse_unary()
            if op.text == "+":
                return operand
            return Unary(op, op.text, operand)
        return self.parse_primary()

    def parse_primary(self) -> Expr:
        tok = self.peek()
        if tok.kind == "INT":
            self.advance()
            return IntLit(tok, tok.value)
        if tok.kind == "STR":
            self.advance()
            return StrLit(tok, tok.value)
        if tok.kind == "IDENT":
            if tok.text in RESERVED:
                self.fail(f"'{tok.text}' cannot appear as an expression value here", "XCC2008")
            self.advance()
            return VarRef(tok, tok.text)
        if self.match_punct("("):
            inner = self.parse_expr()
            self.expect_punct(")")
            return inner
        self.fail(f"expected integer, string, variable or '('; got '{tok.text}'", "XCC2004")
        raise AssertionError("unreachable")


# ---------------------------------------------------------------------------
# Type checker -> linear IR
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Instr:
    op: str
    args: tuple[Any, ...] = ()

    def __str__(self) -> str:
        return f"{self.op} " + ", ".join(str(x) for x in self.args)


@dataclass(frozen=True)
class IRProgram:
    instructions: tuple[Instr, ...]
    variables: tuple[str, ...]
    strings: tuple[bytes, ...]
    temp_count: int


@dataclass(frozen=True)
class Value:
    kind: str
    tok: Token
    reg: int | None = None
    data: bytes | None = None


class TypeChecker:
    """Checks the S0 subset and lowers it to stack-register linear IR."""

    def __init__(self) -> None:
        self.instructions: list[Instr] = []
        self.variables: list[str] = []
        self.env: dict[str, str] = {}
        self.strings: list[bytes] = []
        self.next_reg = 0
        self.next_label = 0

    def emit(self, op: str, *args: Any) -> None:
        self.instructions.append(Instr(op, args))

    def reg(self) -> int:
        r = self.next_reg
        self.next_reg += 1
        return r

    def label(self, stem: str) -> str:
        label = f"{stem}_{self.next_label}"
        self.next_label += 1
        return label

    def check(self, program: Program) -> IRProgram:
        if len(program.functions) != 1:
            f = program.functions[1] if len(program.functions) > 1 else program.functions[0]
            raise XccError("XCC3005",
                           "xcc0 S0 supports exactly one function, 'int main()'",
                           f.name_tok.line, f.name_tok.col)
        func = program.functions[0]
        if func.name != "main":
            raise XccError("XCC3005", "xcc0 S0 entry function must be named 'main'",
                           func.name_tok.line, func.name_tok.col)
        if func.params:
            p = func.params[0]
            raise XccError("XCC3006", "xcc0 S0 main takes no parameters yet", p.tok.line, p.tok.col)
        self.stmt(func.body)
        zero = self.reg()
        self.emit("const", zero, 0)
        self.emit("return", zero)
        return IRProgram(tuple(self.instructions), tuple(self.variables),
                         tuple(self.strings), self.next_reg)

    def stmt(self, node: Stmt) -> None:
        if isinstance(node, Block):
            for st in node.stmts:
                self.stmt(st)
            return
        if isinstance(node, VarDecl):
            if node.name in self.env:
                raise XccError("XCC3002", f"variable '{node.name}' is already declared",
                               node.tok.line, node.tok.col)
            val = self.integer(node.init)
            self.env[node.name] = "int"
            self.variables.append(node.name)
            self.emit("store_var", node.name, val)
            return
        if isinstance(node, Assign):
            val = self.integer(node.value)
            if node.name not in self.env:
                raise XccError("XCC3001", f"assignment to undeclared variable '{node.name}'",
                               node.tok.line, node.tok.col)
            self.emit("store_var", node.name, val)
            return
        if isinstance(node, PrintStmt):
            val = self.expr(node.value)
            if val.kind == "str":
                sid = len(self.strings)
                assert val.data is not None
                self.strings.append(val.data)
                self.emit("print_str", sid)
            else:
                self.emit("print_int", val.reg)
            return
        if isinstance(node, WhileStmt):
            start = self.label("while_start")
            end = self.label("while_end")
            self.emit("label", start)
            cond = self.integer(node.cond)
            self.emit("jump_if_zero", cond, end)
            self.stmt(node.body)
            self.emit("jump", start)
            self.emit("label", end)
            return
        if isinstance(node, IfStmt):
            end = self.label("if_end")
            for idx, (cond, body) in enumerate(node.arms):
                last = idx == len(node.arms) - 1
                next_label = end if last and node.otherwise is None else self.label("if_next")
                c = self.integer(cond)
                self.emit("jump_if_zero", c, next_label)
                self.stmt(body)
                self.emit("jump", end)
                if next_label != end:
                    self.emit("label", next_label)
            if node.otherwise is not None:
                self.stmt(node.otherwise)
            self.emit("label", end)
            return
        if isinstance(node, ReturnStmt):
            self.emit("return", self.integer(node.value))
            return
        raise AssertionError(f"unhandled statement {type(node).__name__}")

    def integer(self, expr: Expr) -> int:
        value = self.expr(expr)
        if value.kind != "int" or value.reg is None:
            raise XccError("XCC3003", "this position requires an int expression; str is only printable directly with printif",
                           value.tok.line, value.tok.col)
        return value.reg

    def expr(self, node: Expr) -> Value:
        if isinstance(node, IntLit):
            if not 0 <= node.value <= INT_MAX:
                raise XccError("XCC3007",
                               f"integer literal {node.value} is outside xcc0 signed 32-bit range 0..{INT_MAX}",
                               node.tok.line, node.tok.col)
            dst = self.reg()
            self.emit("const", dst, node.value)
            return Value("int", node.tok, reg=dst)
        if isinstance(node, StrLit):
            return Value("str", node.tok, data=node.value)
        if isinstance(node, VarRef):
            if node.name not in self.env:
                raise XccError("XCC3001", f"use of undeclared variable '{node.name}'",
                               node.tok.line, node.tok.col)
            dst = self.reg()
            self.emit("load_var", dst, node.name)
            return Value("int", node.tok, reg=dst)
        if isinstance(node, Unary):
            src = self.integer(node.operand)
            dst = self.reg()
            self.emit("unary", dst, node.op, src)
            return Value("int", node.tok, reg=dst)
        if isinstance(node, Binary):
            left = self.integer(node.left)
            right = self.integer(node.right)
            dst = self.reg()
            self.emit("binary", dst, node.op, left, right)
            return Value("int", node.tok, reg=dst)
        raise AssertionError(f"unhandled expression {type(node).__name__}")


# ---------------------------------------------------------------------------
# x86-64 code generator (GNU assembly syntax, Windows x64 ABI)
# ---------------------------------------------------------------------------


RUNTIME_ASM = r"""
.text
# Seed-runtime helper: WriteFile(GetStdHandle(STD_OUTPUT_HANDLE), buf(rcx), n(edx)).
xcc_write:
    pushq %rbp
    movq %rsp, %rbp
    subq $48, %rsp
    movq %rcx, -8(%rbp)
    movl %edx, -12(%rbp)
    movl $-11, %ecx
    call *__imp_GetStdHandle(%rip)
    movq %rax, %rcx
    movq -8(%rbp), %rdx
    movl -12(%rbp), %r8d
    leaq -24(%rbp), %r9
    movq $0, 32(%rsp)
    call *__imp_WriteFile(%rip)
    leave
    ret

# Seed-runtime helper: signed int32 in ecx -> decimal bytes on stdout.
xcc_print_int:
    pushq %rbp
    movq %rsp, %rbp
    subq $64, %rsp
    movslq %ecx, %rax
    xorl %r9d, %r9d
    testq %rax, %rax
    jns .Lxpi_nonneg
    movl $1, %r9d
    negq %rax
.Lxpi_nonneg:
    leaq -16(%rbp), %r8
    movq $10, %r10
.Lxpi_loop:
    xorq %rdx, %rdx
    divq %r10
    addb $48, %dl
    subq $1, %r8
    movb %dl, (%r8)
    testq %rax, %rax
    jne .Lxpi_loop
    testl %r9d, %r9d
    je .Lxpi_sign_done
    subq $1, %r8
    movb $45, (%r8)
.Lxpi_sign_done:
    leaq -16(%rbp), %rdx
    subq %r8, %rdx
    movq %r8, %rcx
    call xcc_write
    leave
    ret
"""


class Codegen:
    SETCC = {"<": "setl", "<=": "setle", ">": "setg", ">=": "setge",
             "==": "sete", "!=": "setne"}

    def __init__(self, program: IRProgram) -> None:
        self.program = program
        self.var_slots = {name: 4 * (i + 1) for i, name in enumerate(program.variables)}
        self.reg_base = len(program.variables)
        slots = len(program.variables) + program.temp_count
        self.frame = ((32 + 4 * slots + 15) // 16) * 16
        self.lines: list[str] = []

    def slot(self, reg: int) -> str:
        return f"-{4 * (self.reg_base + reg + 1)}(%rbp)"

    def vslot(self, name: str) -> str:
        return f"-{self.var_slots[name]}(%rbp)"

    def label(self, name: str) -> str:
        return f".Lx_{name}"

    def generate(self) -> str:
        self.lines = [
            ".text",
            ".globl main",
            "main:",
            "    pushq %rbp",
            "    movq %rsp, %rbp",
            f"    subq ${self.frame}, %rsp",
        ]
        for ins in self.program.instructions:
            self.instr(ins)
        self.lines += ["    ud2", ""]
        if self.program.strings:
            self.lines.append('.section .rdata,"dr"')
            for sid, data in enumerate(self.program.strings):
                self.lines.append(f".Lx_str_{sid}:")
                payload = ", ".join(str(b) for b in data) if data else "0"
                self.lines.append(f"    .byte {payload}")
            self.lines.append("")
        self.lines.append(RUNTIME_ASM.strip())
        self.lines.append("")
        return "\n".join(self.lines)

    def instr(self, ins: Instr) -> None:
        op, a = ins.op, ins.args
        if op == "const":
            self.lines.append(f"    movl ${a[1]}, {self.slot(a[0])}")
        elif op == "store_var":
            self.lines += [f"    movl {self.slot(a[1])}, %eax",
                           f"    movl %eax, {self.vslot(a[0])}"]
        elif op == "load_var":
            self.lines += [f"    movl {self.vslot(a[1])}, %eax",
                           f"    movl %eax, {self.slot(a[0])}"]
        elif op == "unary":
            dst, uop, src = a
            self.lines.append(f"    movl {self.slot(src)}, %eax")
            if uop == "-":
                self.lines.append("    negl %eax")
            elif uop == "!":
                self.lines += ["    testl %eax, %eax", "    sete %al", "    movzbl %al, %eax"]
            else:
                raise AssertionError(f"unknown unary op {uop}")
            self.lines.append(f"    movl %eax, {self.slot(dst)}")
        elif op == "binary":
            dst, bop, left, right = a
            self.lines += [f"    movl {self.slot(left)}, %eax",
                           f"    movl {self.slot(right)}, %ecx"]
            if bop == "+":
                self.lines.append("    addl %ecx, %eax")
            elif bop == "-":
                self.lines.append("    subl %ecx, %eax")
            elif bop == "*":
                self.lines.append("    imull %ecx, %eax")
            elif bop in self.SETCC:
                self.lines += ["    cmpl %ecx, %eax", f"    {self.SETCC[bop]} %al",
                               "    movzbl %al, %eax"]
            elif bop in ("&&", "||"):
                self.lines += [
                    "    testl %eax, %eax", "    setne %al", "    movzbl %al, %eax",
                    "    testl %ecx, %ecx", "    setne %cl", "    movzbl %cl, %ecx",
                    ("    andl %ecx, %eax" if bop == "&&" else "    orl %ecx, %eax"),
                ]
            else:
                raise AssertionError(f"unknown binary op {bop}")
            self.lines.append(f"    movl %eax, {self.slot(dst)}")
        elif op == "label":
            self.lines.append(f"{self.label(a[0])}:")
        elif op == "jump":
            self.lines.append(f"    jmp {self.label(a[0])}")
        elif op == "jump_if_zero":
            self.lines += [f"    movl {self.slot(a[0])}, %eax",
                           "    testl %eax, %eax",
                           f"    je {self.label(a[1])}"]
        elif op == "print_int":
            self.lines += [f"    movl {self.slot(a[0])}, %ecx", "    call xcc_print_int"]
        elif op == "print_str":
            data = self.program.strings[a[0]]
            self.lines += [f"    leaq .Lx_str_{a[0]}(%rip), %rcx",
                           f"    movl ${len(data)}, %edx",
                           "    call xcc_write"]
        elif op == "return":
            self.lines += [f"    movl {self.slot(a[0])}, %ecx",
                           "    call *__imp_ExitProcess(%rip)"]
        else:
            raise AssertionError(f"unknown IR op {op}")


# ---------------------------------------------------------------------------
# S1: multiple int functions, up to four parameters, calls and recursion
# ---------------------------------------------------------------------------


class ParserS1(Parser):
    """S1 grammar extension: more than one function, call expressions/statements."""

    def parse(self) -> Program:
        funcs: list[FunctionDecl] = []
        while self.peek().kind != "EOF":
            funcs.append(self.parse_function())
        if not funcs:
            self.fail("xcc0 S1 needs an 'int main() { ... }' function", "XCC2001")
        return Program(tuple(funcs))

    def parse_statement(self) -> Stmt:
        tok = self.peek()
        nxt = self.peek(1)
        if (tok.kind == "IDENT" and tok.text not in RESERVED
                and nxt.kind == "PUNCT" and nxt.text == "("):
            expr = self.parse_expr()
            if not isinstance(expr, CallExpr):
                raise XccError("XCC2010",
                               "an expression statement in xcc0 S1 must be a function call",
                               tok.line, tok.col)
            self.expect_punct(";")
            return ExprStmt(tok, expr)
        return super().parse_statement()

    def parse_primary(self) -> Expr:
        tok = self.peek()
        nxt = self.peek(1)
        if (tok.kind == "IDENT" and tok.text not in RESERVED
                and nxt.kind == "PUNCT" and nxt.text == "("):
            self.advance()
            self.expect_punct("(")
            args: list[Expr] = []
            if not self.at_punct(")"):
                while True:
                    args.append(self.parse_expr())
                    if not self.match_punct(","):
                        break
            self.expect_punct(")")
            return CallExpr(tok, tok.text, tuple(args))
        return super().parse_primary()


# ---------------------------------------------------------------------------
# S2: for / break / continue / compound assignment / signed div and mod
# ---------------------------------------------------------------------------


class ParserS2(ParserS1):
    """S2 front end: C-style loops and richer statement/expression forms."""

    AUG_OPS = {"+=", "-=", "*=", "/=", "%="}

    def parse_statement(self) -> Stmt:
        tok = self.peek()
        nxt = self.peek(1)
        if self.at_word("for"):
            return self.parse_for()
        if self.at_word("break"):
            self.advance()
            self.expect_punct(";")
            return BreakStmt(tok)
        if self.at_word("continue"):
            self.advance()
            self.expect_punct(";")
            return ContinueStmt(tok)
        if (tok.kind == "IDENT" and tok.text not in RESERVED
                and nxt.kind == "PUNCT" and nxt.text in self.AUG_OPS):
            self.advance()
            op = self.advance()
            value = self.parse_expr()
            self.expect_punct(";")
            return AugAssign(tok, tok.text, op.text, value)
        if (tok.kind == "IDENT" and tok.text not in RESERVED
                and nxt.kind == "PUNCT" and nxt.text in ("++", "--")):
            self.advance()
            op = self.advance()
            self.expect_punct(";")
            one = Token("INT", "1", op.line, op.col, 1)
            return AugAssign(tok, tok.text, "+=" if op.text == "++" else "-=", IntLit(one, 1))
        return super().parse_statement()

    def parse_for(self) -> ForStmt:
        start = self.advance()
        self.expect_punct("(")
        init: Stmt | None = None
        if not self.at_punct(";"):
            init_tok = self.peek()
            init = self.parse_statement()  # consumes the first ';'
            if not isinstance(init, (VarDecl, Assign, AugAssign, ExprStmt)):
                raise XccError("XCC2011",
                               "for-init must be an int declaration, assignment, or call statement",
                               init_tok.line, init_tok.col)
        else:
            self.advance()
        cond: Expr | None = None
        if not self.at_punct(";"):
            cond = self.parse_expr()
        self.expect_punct(";")
        post: Stmt | None = None
        if not self.at_punct(")"):
            post = self.parse_for_post()
        self.expect_punct(")")
        body = self.parse_statement()
        return ForStmt(start, init, cond, post, body)

    def parse_for_post(self) -> Stmt:
        """Parse a for-post clause; unlike a statement it has no trailing ';'."""
        tok = self.peek()
        nxt = self.peek(1)
        if (tok.kind == "IDENT" and tok.text not in RESERVED
                and nxt.kind == "PUNCT" and nxt.text in self.AUG_OPS):
            self.advance()
            op = self.advance()
            return AugAssign(tok, tok.text, op.text, self.parse_expr())
        if (tok.kind == "IDENT" and tok.text not in RESERVED
                and nxt.kind == "PUNCT" and nxt.text in ("++", "--")):
            self.advance()
            op = self.advance()
            one = Token("INT", "1", op.line, op.col, 1)
            return AugAssign(tok, tok.text, "+=" if op.text == "++" else "-=", IntLit(one, 1))
        if tok.kind == "IDENT" and tok.text not in RESERVED and nxt.kind == "PUNCT" and nxt.text == "=":
            self.advance()
            self.advance()
            return Assign(tok, tok.text, self.parse_expr())
        if tok.kind == "IDENT" and tok.text not in RESERVED and nxt.kind == "PUNCT" and nxt.text == "(":
            expr = self.parse_expr()
            if isinstance(expr, CallExpr):
                return ExprStmt(tok, expr)
        raise XccError("XCC2011",
                       "for-post must be an assignment, compound assignment, i++/i--, or call statement",
                       tok.line, tok.col)

    def parse_mul(self) -> Expr:
        left = self.parse_unary()
        while any(self.at_punct(x) for x in ("*", "/", "%")):
            op = self.advance()
            left = Binary(op, op.text, left, self.parse_unary())
        return left


@dataclass(frozen=True)
class IRFunction:
    name: str
    params: tuple[str, ...]
    instructions: tuple[Instr, ...]
    variables: tuple[str, ...]
    temp_count: int


@dataclass(frozen=True)
class IRProgramS1:
    functions: tuple[IRFunction, ...]
    strings: tuple[bytes, ...]

    def _main(self) -> IRFunction:
        return next(f for f in self.functions if f.name == "main")

    @property
    def instructions(self) -> tuple[Instr, ...]:
        """Main's instruction stream; keeps S0 inspection helpers/tests working."""
        return self._main().instructions

    @property
    def variables(self) -> tuple[str, ...]:
        return self._main().variables

    @property
    def temp_count(self) -> int:
        return self._main().temp_count


class TypeCheckerS1(TypeChecker):
    """Type-checks an S1 program and emits one linear IR stream per function."""

    ARG_LIMIT = 4

    def __init__(self) -> None:
        super().__init__()
        self.signatures: dict[str, FunctionDecl] = {}

    def check(self, program: Program) -> IRProgramS1:  # type: ignore[override]
        # Collect all signatures first so forward calls and recursion type-check.
        self.signatures = {}
        for f in program.functions:
            if f.name in self.signatures:
                raise XccError("XCC3004", f"duplicate function '{f.name}'",
                               f.name_tok.line, f.name_tok.col)
            if f.name.startswith("xcc_"):
                raise XccError("XCC3011",
                               "the function-name prefix 'xcc_' is reserved for compiler runtime helpers",
                               f.name_tok.line, f.name_tok.col)
            if len(f.params) > self.ARG_LIMIT:
                p = f.params[self.ARG_LIMIT]
                raise XccError("XCC3008",
                               f"function '{f.name}' has {len(f.params)} parameters; S1 supports at most {self.ARG_LIMIT}",
                               p.tok.line, p.tok.col)
            self.signatures[f.name] = f
        if "main" not in self.signatures:
            f = program.functions[0]
            raise XccError("XCC3005", "program needs an entry function 'int main()'",
                           f.name_tok.line, f.name_tok.col)
        main = self.signatures["main"]
        if main.params:
            p = main.params[0]
            raise XccError("XCC3006", "xcc0 S1 main takes no parameters",
                           p.tok.line, p.tok.col)

        functions: list[IRFunction] = []
        for func in program.functions:
            self.env = {}
            self.variables = []
            self.instructions = []
            self.next_reg = 0
            for p in func.params:
                if p.name in self.env:
                    raise XccError("XCC3002", f"duplicate parameter '{p.name}'",
                                   p.tok.line, p.tok.col)
                self.env[p.name] = "int"
                self.variables.append(p.name)
            self.stmt(func.body)
            zero = self.reg()
            self.emit("const", zero, 0)
            self.emit("return", zero)
            functions.append(IRFunction(func.name, tuple(p.name for p in func.params),
                                        tuple(self.instructions), tuple(self.variables),
                                        self.next_reg))
        return IRProgramS1(tuple(functions), tuple(self.strings))

    def stmt(self, node: Stmt) -> None:
        if isinstance(node, ExprStmt):
            value = self.expr(node.expr)
            if value.kind != "int":
                raise XccError("XCC3003", "a call expression statement must have an int result",
                               node.tok.line, node.tok.col)
            return
        super().stmt(node)

    def expr(self, node: Expr) -> Value:
        if isinstance(node, CallExpr):
            sig = self.signatures.get(node.name)
            if sig is None:
                raise XccError("XCC3009", f"call to undefined function '{node.name}'",
                               node.tok.line, node.tok.col)
            if len(node.args) != len(sig.params):
                raise XccError("XCC3010",
                               f"function '{node.name}' expects {len(sig.params)} arguments, got {len(node.args)}",
                               node.tok.line, node.tok.col)
            arg_regs: list[int] = []
            for arg in node.args:
                arg_regs.append(self.integer(arg))
            dst = self.reg()
            self.emit("call", dst, node.name, tuple(arg_regs))
            return Value("int", node.tok, reg=dst)
        return super().expr(node)


class TypeCheckerS2(TypeCheckerS1):
    """S2 lowering: structured loops, loop jump targets, and compound assignment."""

    def __init__(self) -> None:
        super().__init__()
        self.loop_stack: list[tuple[str, str]] = []

    def check(self, program: Program) -> IRProgramS1:  # type: ignore[override]
        self.loop_stack = []
        return super().check(program)

    def stmt(self, node: Stmt) -> None:
        if isinstance(node, WhileStmt):
            start = self.label("while_start")
            end = self.label("while_end")
            self.emit("label", start)
            cond = self.integer(node.cond)
            self.emit("jump_if_zero", cond, end)
            self.loop_stack.append((end, start))
            try:
                self.stmt(node.body)
            finally:
                self.loop_stack.pop()
            self.emit("jump", start)
            self.emit("label", end)
            return
        if isinstance(node, ForStmt):
            # C-style order: init once; cond before each iteration; post after
            # every non-broken body execution (including continue's target).
            if node.init is not None:
                self.stmt(node.init)
            start = self.label("for_start")
            step = self.label("for_step")
            end = self.label("for_end")
            self.emit("label", start)
            if node.cond is not None:
                cond = self.integer(node.cond)
                self.emit("jump_if_zero", cond, end)
            self.loop_stack.append((end, step))
            try:
                self.stmt(node.body)
            finally:
                self.loop_stack.pop()
            self.emit("label", step)
            if node.post is not None:
                self.stmt(node.post)
            self.emit("jump", start)
            self.emit("label", end)
            return
        if isinstance(node, AugAssign):
            if node.name not in self.env:
                raise XccError("XCC3001", f"compound assignment to undeclared variable '{node.name}'",
                               node.tok.line, node.tok.col)
            rhs = self.integer(node.value)
            lhs = self.reg()
            self.emit("load_var", lhs, node.name)
            dst = self.reg()
            self.emit("binary", dst, node.op[:-1], lhs, rhs)
            self.emit("store_var", node.name, dst)
            return
        if isinstance(node, BreakStmt):
            if not self.loop_stack:
                raise XccError("XCC3012", "'break' is only valid inside a loop",
                               node.tok.line, node.tok.col)
            self.emit("jump", self.loop_stack[-1][0])
            return
        if isinstance(node, ContinueStmt):
            if not self.loop_stack:
                raise XccError("XCC3013", "'continue' is only valid inside a loop",
                               node.tok.line, node.tok.col)
            self.emit("jump", self.loop_stack[-1][1])
            return
        super().stmt(node)


class CodegenS1(Codegen):
    """Windows x64 codegen for S1; internal ABI is Windows x64 for up to four args.

    Every generated function uses a real prologue/epilogue and keeps all IR
    temporaries in its frame, so calls/recursion cannot clobber live values.
    User functions are emitted as ``xfn_<name>``; a tiny PE entry ``main`` calls
    ``xfn_main`` and then ExitProcess with its return value.
    """

    ARG_REGS = ("%ecx", "%edx", "%r8d", "%r9d")

    def __init__(self, program: IRProgramS1) -> None:
        self.program = program
        self.current: IRFunction | None = None
        self.var_slots: dict[str, int] = {}
        self.reg_base = 0
        self.frame = 0
        self.lines: list[str] = []

    def generate(self) -> str:
        self.current = None
        self.lines = [
            ".text",
            ".globl main",
            "main:",
            "    pushq %rbp",
            "    movq %rsp, %rbp",
            "    subq $32, %rsp",
            "    call xfn_main",
            "    movl %eax, %ecx",
            "    call *__imp_ExitProcess(%rip)",
            "    ud2",
            "",
        ]
        for func in self.program.functions:
            self.emit_function(func)
        if self.program.strings:
            self.lines.append('.section .rdata,"dr"')
            for sid, data in enumerate(self.program.strings):
                self.lines.append(f".Lx_str_{sid}:")
                payload = ", ".join(str(b) for b in data) if data else "0"
                self.lines.append(f"    .byte {payload}")
            self.lines.append("")
        self.lines.append(RUNTIME_ASM.strip())
        self.lines.append("")
        return "\n".join(self.lines)

    def emit_function(self, func: IRFunction) -> None:
        self.current = func
        self.var_slots = {name: 4 * (i + 1) for i, name in enumerate(func.variables)}
        self.reg_base = len(func.variables)
        slots = len(func.variables) + func.temp_count
        self.frame = ((32 + 4 * slots + 15) // 16) * 16
        self.lines += [
            f"xfn_{func.name}:",
            "    pushq %rbp",
            "    movq %rsp, %rbp",
            f"    subq ${self.frame}, %rsp",
        ]
        for idx, param in enumerate(func.params):
            self.lines.append(f"    movl {self.ARG_REGS[idx]}, {self.vslot(param)}")
        for ins in func.instructions:
            self.instr(ins)
        self.lines += [f"{self.ret_label(func)}:", "    leave", "    ret", ""]

    def ret_label(self, func: IRFunction) -> str:
        return f".Lx_ret_{func.name}"

    def instr(self, ins: Instr) -> None:
        op, a = ins.op, ins.args
        if op == "const":
            self.lines.append(f"    movl ${a[1]}, {self.slot(a[0])}")
        elif op == "store_var":
            self.lines += [f"    movl {self.slot(a[1])}, %eax",
                           f"    movl %eax, {self.vslot(a[0])}"]
        elif op == "load_var":
            self.lines += [f"    movl {self.vslot(a[1])}, %eax",
                           f"    movl %eax, {self.slot(a[0])}"]
        elif op == "unary":
            dst, uop, src = a
            self.lines.append(f"    movl {self.slot(src)}, %eax")
            if uop == "-":
                self.lines.append("    negl %eax")
            elif uop == "!":
                self.lines += ["    testl %eax, %eax", "    sete %al", "    movzbl %al, %eax"]
            else:
                raise AssertionError(f"unknown unary op {uop}")
            self.lines.append(f"    movl %eax, {self.slot(dst)}")
        elif op == "binary":
            dst, bop, left, right = a
            self.lines += [f"    movl {self.slot(left)}, %eax",
                           f"    movl {self.slot(right)}, %ecx"]
            if bop == "+":
                self.lines.append("    addl %ecx, %eax")
            elif bop == "-":
                self.lines.append("    subl %ecx, %eax")
            elif bop == "*":
                self.lines.append("    imull %ecx, %eax")
            elif bop in self.SETCC:
                self.lines += ["    cmpl %ecx, %eax", f"    {self.SETCC[bop]} %al",
                               "    movzbl %al, %eax"]
            elif bop in ("&&", "||"):
                self.lines += [
                    "    testl %eax, %eax", "    setne %al", "    movzbl %al, %eax",
                    "    testl %ecx, %ecx", "    setne %cl", "    movzbl %cl, %ecx",
                    ("    andl %ecx, %eax" if bop == "&&" else "    orl %ecx, %eax"),
                ]
            else:
                raise AssertionError(f"unknown binary op {bop}")
            self.lines.append(f"    movl %eax, {self.slot(dst)}")
        elif op == "call":
            dst, name, arg_regs = a
            for idx, reg in enumerate(arg_regs):
                self.lines.append(f"    movl {self.slot(reg)}, {self.ARG_REGS[idx]}")
            self.lines += [f"    call xfn_{name}", f"    movl %eax, {self.slot(dst)}"]
        elif op == "label":
            self.lines.append(f"{self.label(a[0])}:")
        elif op == "jump":
            self.lines.append(f"    jmp {self.label(a[0])}")
        elif op == "jump_if_zero":
            self.lines += [f"    movl {self.slot(a[0])}, %eax",
                           "    testl %eax, %eax",
                           f"    je {self.label(a[1])}"]
        elif op == "print_int":
            self.lines += [f"    movl {self.slot(a[0])}, %ecx", "    call xcc_print_int"]
        elif op == "print_str":
            data = self.program.strings[a[0]]
            self.lines += [f"    leaq .Lx_str_{a[0]}(%rip), %rcx",
                           f"    movl ${len(data)}, %edx",
                           "    call xcc_write"]
        elif op == "return":
            assert self.current is not None
            self.lines += [f"    movl {self.slot(a[0])}, %eax",
                           f"    jmp {self.ret_label(self.current)}"]
        else:
            raise AssertionError(f"unknown IR op {op}")


class CodegenS2(CodegenS1):
    """S2 codegen: adds checked signed int32 division and remainder."""

    def __init__(self, program: IRProgramS1) -> None:
        super().__init__(program)
        self.next_arith = 0

    def generate(self) -> str:
        self.next_arith = 0
        return super().generate()

    def instr(self, ins: Instr) -> None:
        op, a = ins.op, ins.args
        if op == "binary" and a[1] in ("/", "%"):
            dst, bop, left, right = a
            tag = self.next_arith
            self.next_arith += 1
            ok = f".Lx_arith_ok_{tag}"
            fail = f".Lx_arith_fail_{tag}"
            end = f".Lx_arith_end_{tag}"
            quotient = bop == "/"
            self.lines += [
                f"    movl {self.slot(left)}, %eax",
                f"    movl {self.slot(right)}, %ecx",
                "    testl %ecx, %ecx",
                f"    je {fail}",
                "    cmpl $-1, %ecx",
                f"    jne {ok}",
                "    cmpl $-2147483648, %eax",
                f"    je {fail}",
                f"{ok}:",
                "    cltd",
                "    idivl %ecx",
                f"    movl {'%eax' if quotient else '%edx'}, {self.slot(dst)}",
                f"    jmp {end}",
                f"{fail}:",
                "    movl $255, %ecx",
                "    call *__imp_ExitProcess(%rip)",
                "    ud2",
                f"{end}:",
            ]
            return
        super().instr(ins)


def compile_to_ir(source: str) -> IRProgramS1:
    masked = mask_mode_header(source)
    ast = ParserS2(Lexer(masked).tokens()).parse()
    return TypeCheckerS2().check(ast)


def compile_to_asm(source: str) -> str:
    return CodegenS2(compile_to_ir(source)).generate()


# ---------------------------------------------------------------------------
# Driver: write asm -> system as -> system ld -> real PE .exe
# ---------------------------------------------------------------------------


def _find_tool(name: str) -> Path:
    env = os.environ.get(f"X_{name.upper()}")
    candidates: list[Path] = []
    if env:
        candidates.append(Path(env))
    candidates.append(DEFAULT_TOOL_DIR / f"{name}.exe")
    which = shutil.which(name)
    if which:
        candidates.append(Path(which))
    for c in candidates:
        if c.is_file():
            return c
    raise XccError("XCC5002",
                   f"cannot find system {name}; set X_{name.upper()} to its absolute path")


def _inside_root(path: Path) -> bool:
    try:
        return path.resolve().is_relative_to(ROOT)
    except OSError:
        return False


@dataclass(frozen=True)
class BuildResult:
    output: Path
    asm: str
    sha256: str
    size: int
    ir: IRProgramS1


def build_file(source_path: Path | str, output_path: Path | str,
               emit_asm: Path | str | None = None) -> BuildResult:
    source_path = Path(source_path)
    output_path = Path(output_path)
    try:
        output_abs = output_path.resolve()
    except OSError as exc:
        raise XccError("XCC5003", f"bad output path: {exc}") from exc
    if not _inside_root(output_abs) or output_abs == ROOT.resolve():
        raise XccError("XCC5003", "xcc0 refuses to write build output outside D:\\office\\X")
    if output_abs == source_path.resolve():
        raise XccError("XCC5003", "output path must not overwrite the .x source")
    if emit_asm is not None:
        asm_abs = Path(emit_asm).resolve()
        if not _inside_root(asm_abs) or asm_abs == ROOT.resolve():
            raise XccError("XCC5003", "xcc0 refuses to write --emit-asm outside D:\\office\\X")
    try:
        raw = source_path.read_bytes()
    except OSError as exc:
        raise XccError("XCC5004", f"cannot read source '{source_path}': {exc}") from exc
    try:
        source = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise XccError("XCC5004", f"source is not valid UTF-8: {exc}") from exc
    ir = compile_to_ir(source)
    asm = CodegenS2(ir).generate()
    as_exe = _find_tool("as")
    ld_exe = _find_tool("ld")
    lib_dir = as_exe.parent.parent / "lib"
    kernel32 = lib_dir / "libkernel32.a"
    if not kernel32.is_file():
        raise XccError("XCC5002", f"cannot find system import library {kernel32}")
    output_abs.parent.mkdir(parents=True, exist_ok=True)
    try:
        output_abs.unlink(missing_ok=True)
    except OSError as exc:
        raise XccError("XCC5005", f"cannot replace output '{output_abs}': {exc}") from exc
    # Do not use tempfile.mkdtemp here: on this Windows host its private ACL left
    # the directory unreadable by the outer harness. AGENTS.md asks for our own
    # .tmp directory with os.makedirs, which behaves predictably on this drive.
    work = ROOT / ".tmp" / f"xcc0-build-{uuid.uuid4().hex}"
    try:
        work.mkdir(parents=True, exist_ok=False)
        asm_path = work / "program.s"
        obj_path = work / "program.o"
        asm_path.write_text(asm, encoding="utf-8", newline="\n")
        if emit_asm is not None:
            asm_abs.parent.mkdir(parents=True, exist_ok=True)
            asm_abs.write_text(asm, encoding="utf-8", newline="\n")
        a = subprocess.run([str(as_exe), "-o", str(obj_path), str(asm_path)],
                           cwd=str(ROOT), capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        if a.returncode != 0:
            raise XccError("XCC5001", "system assembler (as) rejected generated assembly: "
                           + (a.stderr.strip() or a.stdout.strip())[:1000])
        ld = subprocess.run([str(ld_exe), "-e", "main", "--subsystem", "console",
                             "-L", str(lib_dir), "-o", str(output_abs),
                             str(obj_path), "-lkernel32"],
                            cwd=str(ROOT), capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
        if ld.returncode != 0:
            output_abs.unlink(missing_ok=True)
            raise XccError("XCC5001", "system linker (ld) failed: "
                           + (ld.stderr.strip() or ld.stdout.strip())[:1000])
    except OSError as exc:
        raise XccError("XCC5002", f"toolchain I/O failure: {exc}") from exc
    finally:
        shutil.rmtree(work, ignore_errors=True)
    payload = output_abs.read_bytes()
    return BuildResult(output_abs, asm, hashlib.sha256(payload).hexdigest(),
                       len(payload), ir)


def main(argv: Iterable[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="xcc0",
        description="X seed compiler S2: own frontend/IR/codegen -> native Windows x86-64 .exe (system as/ld only).")
    sub = ap.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build", help="compile one headed .x prototype to a native .exe")
    b.add_argument("source")
    b.add_argument("-o", "--output", required=True)
    b.add_argument("--emit-asm", default=None)
    args = ap.parse_args(list(argv) if argv is not None else None)
    try:
        result = build_file(args.source, args.output, args.emit_asm)
    except XccError as exc:
        print(exc.render(args.source), file=sys.stderr)
        return 1
    print(f"xcc0: compiled {args.source} -> {result.output} ({result.size} B, sha256 {result.sha256[:16]})")
    print("xcc0: self lexer/parser/typechecker/IR/codegen; system tools: GNU as + GNU ld; seed runtime helper: xcc_write/xcc_print_int")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
